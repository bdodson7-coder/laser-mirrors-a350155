import java.io.IOException;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.*;

/**
 * Run from laser-mirrors: java RectResetSearch [seconds=60] [threads=2] [seed=472]
 * Use --merge to re-append missing verified discoveries after a trainer pool rewrite.
 * Use --trace file.tsv to inspect pool-format rows without writing anything.
 */
public final class RectResetSearch {
    static final int N = 7, S = N + 2, MIN_HITS = 360;
    static final int[] STEP = {S, -S, 1, -1};
    static final int[] CELL = new int[S*S], POS = new int[N*N];
    static final Path POOL = Path.of("data/pool_n7.tsv");
    static final Path BEST = Path.of("results/rect_reset_best_7x7.txt");
    static final Path FOUND = Path.of("results/rect_reset_discoveries_7x7.tsv");
    static {
        for (int i = 0; i < N*N; i++) {
            POS[i] = (1 + i/N)*S + 1 + i%N;
            CELL[POS[i]] = i;
        }
    }

    // Exactly two bits in the top occupied row and the same bits in one lower row.
    static boolean rectangle(long mask) {
        if (Long.bitCount(mask) != 4) return false;
        long rows = mask >>> (Long.numberOfTrailingZeros(mask)/N*N);
        long top = rows & ((1 << N) - 1);
        if (Long.bitCount(top) != 2) return false;
        rows ^= top;
        return rows >>> (Long.numberOfTrailingZeros(rows)/N*N) == top;
    }

    // One reusable scratch area per worker. Histories are indexed by bounce, not grid step.
    static final class Trace {
        final int[] head = new int[N*N*4];
        int[] reverse = new int[512], link = new int[512], cell = new int[512];
        long[] before = new long[512];
        int hits, first, second, length, score;
        long corners, visited;

        void scan(byte[] board, int col) {
            Arrays.fill(head, -1);
            hits = first = second = length = score = 0;
            corners = visited = 0;
            long parity = 0;
            int dir = 0;
            for (int p = S + 1 + col; board[p] != 1; p += STEP[dir]) {
                int c = CELL[p];
                long bit = 1L << c;
                visited |= bit;
                if (board[p] == 0) continue;
                if (hits == cell.length) {
                    cell = Arrays.copyOf(cell, hits*2);
                    link = Arrays.copyOf(link, hits*2);
                    reverse = Arrays.copyOf(reverse, hits*2);
                    before = Arrays.copyOf(before, hits*2);
                }
                int key = 4*c + dir;
                // Record the most recent earlier *opposite* arrival separately.
                cell[hits] = c;
                before[hits] = parity;
                link[hits] = head[key];
                reverse[hits] = head[key ^ 1];
                head[key] = hits++;
                dir ^= board[p] ^ (int)((parity & bit) >>> c);
                parity ^= bit;
            }
            for (int j = 1; j < hits; j++) {
                for (int i = reverse[j]; i >= 0; i = link[i]) {
                    if (hits - i < score) continue;
                    long xor = before[i] ^ before[j];
                    // Opposite input cancels the changed first mirror. A plain
                    // four-bit difference elsewhere is insufficient.
                    if ((xor & (1L << cell[i])) == 0 || !rectangle(xor)) continue;
                    int limit = Math.min(j - i, hits - j);
                    int l = 1;
                    while (l < limit && cell[i+l] == cell[j+l]) l++;
                    int span = j - i + l;  // B = j-i-L, so 2L+B = j-i+L
                    if (l >= 2 && (span > score || (span == score && l > length))) {
                        first = i;
                        second = j;
                        length = l;
                        score = span;
                        corners = xor;
                    }
                }
            }
        }

        int bridge() { return second - first - length; }

        boolean udPalindrome() {
            for (int i = 0; i < hits; i++) {
                int c = cell[i];
                if (cell[hits-1-i] != (N-1-c/N)*N + c%N) return false;
            }
            return true;
        }

        String summary() {
            return "hits=" + hits + " L=" + length + " B=" + bridge() + " 2L+B=" + score
                + " starts=" + (length == 0 ? "-" : (first+1) + "," + (second+1))
                + " mask=0x" + Long.toHexString(corners) + " udPalindrome=" + udPalindrome();
        }
    }

    record Board(int col, String flat) {
        Board {
            if (col < 0 || col >= N || flat.length() != N*N ||
                !flat.chars().allMatch(c -> c == '.' || c == '/' || c == '\\'))
                throw new IllegalArgumentException("Invalid 7x7 board");
        }
        byte[] padded() {
            String[] rows = new String[N];
            for (int i = 0; i < N; i++) rows[i] = flat.substring(i*N, (i+1)*N);
            return LaserSearch.parseBoard(rows);
        }
        String line(int hits) { return hits + "\t" + col + "\t" + flat + "\n"; }
    }

    static Map<Board, Integer> read(Path path) throws IOException {
        Map<Board, Integer> rows = new LinkedHashMap<>();
        if (Files.exists(path)) {
            for (String line : Files.readAllLines(path)) {
                if (line.isBlank()) continue;
                String[] fields = line.split("\t");
                if (fields.length != 3) throw new IOException("Incomplete TSV in " + path);
                Board b = new Board(Integer.parseInt(fields[1]), fields[2]);
                rows.merge(b, Integer.parseInt(fields[0]), Math::max);
            }
        }
        return rows;
    }

    static void verify(byte[] board, int col, int hits) {
        int ref = LaserSearch.refSim(LaserSearch.toStrings(board, N), col);
        if (hits != ref) throw new AssertionError("hits=" + hits + " refSim=" + ref);
    }

    // Append only. Keep a local journal because ResetNet periodically truncates and
    // rebuilds the shared pool from its own in-memory snapshot.
    static void merge() throws IOException {
        Map<Board, Integer> discoveries = read(FOUND);
        Map<Board, Integer> current = read(POOL);
        StringBuilder lines = new StringBuilder();
        int count = 0;
        for (var row : discoveries.entrySet()) {
            Board b = row.getKey();
            int h = row.getValue();
            if (h < MIN_HITS || h <= current.getOrDefault(b, -1)) continue;
            verify(b.padded(), b.col, h);
            lines.append(b.line(h));
            count++;
        }
        if (count > 0) {
            Files.writeString(POOL, lines, StandardOpenOption.CREATE, StandardOpenOption.APPEND);
            Map<Board, Integer> check = read(POOL);
            for (var row : discoveries.entrySet())
                if (row.getValue() >= MIN_HITS && check.getOrDefault(row.getKey(), -1) < row.getValue())
                    throw new IOException("Pool changed during append. Run --merge again.");
        }
        System.out.println("verified pool additions=" + count);
    }

    record Seed(byte[] g, int col, int hits, int score, int length) {}

    final List<Seed> seeds = new ArrayList<>();
    final Map<Board, Integer> known = new LinkedHashMap<>();
    final Map<Board, Integer> fresh = new LinkedHashMap<>();
    volatile int bestHits = -1;
    int bestScore, bestL;

    synchronized void consider(byte[] g, int col, Trace t, boolean candidate) throws IOException {
        boolean record = t.hits > bestHits || (t.hits == bestHits &&
            (t.score > bestScore || (t.score == bestScore && t.length > bestL)));
        if (record) {
            verify(g, col, t.hits);
            String result = "n=7\nhits=" + t.hits + "\ncol=" + col + "\nL=" + t.length +
                "\nB=" + t.bridge() + "\n2L+B=" + t.score + "\nfirstHit=" + (t.length == 0 ? 0 : t.first+1) +
                "\nsecondHit=" + (t.length == 0 ? 0 : t.second+1) + "\nmask=0x" + Long.toHexString(t.corners) +
                "\n\n" + LaserSearch.formatBoard(g, N, col);
            Path tmp = Files.createTempFile(BEST.getParent(), "rect_reset_", ".tmp");
            Files.writeString(tmp, result);
            Files.move(tmp, BEST, StandardCopyOption.REPLACE_EXISTING);
            bestHits = t.hits;
            bestScore = t.score;
            bestL = t.length;
            System.out.println((candidate ? "record " : "seed ") + t.summary() + " refSim=OK");
        }
        if (!candidate || t.hits < MIN_HITS) return;
        Board b = new Board(col, String.join("", LaserSearch.toStrings(g, N)));
        if (known.getOrDefault(b, -1) >= t.hits) return;
        if (!record) verify(g, col, t.hits);
        known.put(b, t.hits);
        fresh.put(b, t.hits);
    }

    void initialize() throws IOException {
        Files.createDirectories(BEST.getParent());
        // Restore the incumbent first so a restart cannot replace it with a weaker seed.
        if (Files.exists(BEST)) {
            List<String> lines = Files.readAllLines(BEST);
            int col = Integer.parseInt(lines.get(2).substring(4));
            Board b = new Board(col, String.join("", lines.subList(lines.size()-N, lines.size())));
            known.put(b, LaserSearch.refSim(LaserSearch.toStrings(b.padded(), N), col));
        }
        read(POOL).forEach((k,v) -> known.merge(k,v,Math::max));
        read(FOUND).forEach((k,v) -> known.merge(k,v,Math::max));
        Trace t = new Trace();
        for (Board b : known.keySet()) {
            byte[] g = b.padded();
            t.scan(g, b.col);
            seeds.add(new Seed(g, b.col, t.hits, t.score, t.length));
            if (t.hits >= bestHits) consider(g, b.col, t, false);
        }
        if (seeds.isEmpty()) throw new IOException("Missing seeds in " + POOL);
        // Keep both high-hit and high-reset seeds. No symmetry restrictions.
        seeds.sort(Comparator.comparingInt(Seed::score).thenComparingInt(Seed::length).reversed());
        List<Seed> top = new ArrayList<>(seeds.subList(0, Math.min(256, seeds.size())));
        seeds.sort(Comparator.comparingInt(Seed::hits).reversed());
        seeds.subList(Math.min(256, seeds.size()), seeds.size()).clear();
        seeds.addAll(top);
    }

    static int pick(long mask, SplittableRandom rng) {
        for (int skip = rng.nextInt(Long.bitCount(mask)); skip > 0; skip--) mask &= mask-1;
        return Long.numberOfTrailingZeros(mask);
    }

    long search(long until, long seed) throws IOException {
        Thread.currentThread().setPriority(Thread.MIN_PRIORITY);
        SplittableRandom rng = new SplittableRandom(seed);
        byte[] current = new byte[S*S], trial = new byte[S*S];
        Trace parent = new Trace(), child = new Trace();
        long evaluations = 0;
        while (System.nanoTime() < until) {
            Seed start = seeds.get(rng.nextInt(seeds.size()));
            int col = start.col;
            System.arraycopy(start.g, 0, current, 0, current.length);
            parent.scan(current, col);
            // Short annealing restarts. 2L+B is primary, then repeat length,
            // then total hits (also useful before any reset is found).
            for (int k = 0; k < 1024; k++) {
                if ((k & 63) == 0 && System.nanoTime() >= until) break;
                System.arraycopy(current, 0, trial, 0, current.length);
                int entry = rng.nextInt(80) == 0 ? rng.nextInt(N) : col;
                int edits = rng.nextInt(4) == 0 ? 2 + rng.nextInt(3) : 1;
                long available = parent.visited;
                for (int m = 0; m < edits && available != 0; m++) {
                    long corners = available & parent.corners;
                    int c = pick(corners != 0 && rng.nextInt(5) == 0 ? corners : available, rng);
                    available &= ~(1L << c);
                    int p = POS[c];
                    byte old = trial[p];
                    trial[p] = (byte)(old == 0 ? 2 + rng.nextInt(2) : rng.nextBoolean() ? 0 : old ^ 1);
                }
                child.scan(trial, entry);
                evaluations++;
                if (child.hits >= MIN_HITS || child.hits >= bestHits)
                    consider(trial, entry, child, true);
                double gain = child.score - parent.score;
                if (gain == 0) gain = child.length - parent.length;
                if (gain == 0) gain = child.hits - parent.hits;
                double temperature = 0.2 + 23 * (1 - k/1024.0);
                if (gain >= 0 || rng.nextDouble() < Math.exp(gain / temperature)) {
                    byte[] tmp = current; current = trial; trial = tmp;
                    Trace swap = parent; parent = child; child = swap;
                    col = entry;
                }
            }
        }
        return evaluations;
    }

    void run(int seconds, int workers, long seed) throws Exception {
        if (seconds < 1 || workers < 1 || workers > 4)
            throw new IllegalArgumentException("Expected positive seconds and 1..4 threads");
        initialize();
        ExecutorService executor = Executors.newFixedThreadPool(workers);
        List<Future<Long>> tasks = new ArrayList<>();
        long start = System.nanoTime(), until = start + seconds * 1_000_000_000L;
        for (int i = 0; i < workers; i++) {
            long workerSeed = seed + i;
            tasks.add(executor.submit(() -> search(until, workerSeed)));
        }
        executor.shutdown();
        long total = 0;
        for (Future<Long> task : tasks) total += task.get();
        System.out.printf(Locale.ROOT, "seconds=%.3f workers=%d evaluations=%d novel=%d%n",
            (System.nanoTime()-start)/1e9, workers, total, fresh.size());
        if (!fresh.isEmpty()) {
            StringBuilder lines = new StringBuilder();
            fresh.entrySet().stream().sorted(Map.Entry.<Board, Integer>comparingByValue().reversed())
                .forEach(e -> lines.append(e.getKey().line(e.getValue())));
            Files.writeString(FOUND, lines, StandardOpenOption.CREATE, StandardOpenOption.APPEND);
        }
        merge();
    }

    public static void main(String[] args) throws Exception {
        if (args.length == 1 && args[0].equals("--merge")) {
            merge();
        } else if (args.length == 2 && args[0].equals("--trace")) {
            Trace t = new Trace();
            for (var row : read(Path.of(args[1])).entrySet()) {
                Board b = row.getKey();
                byte[] g = b.padded();
                t.scan(g, b.col);
                verify(g, b.col, t.hits);
                if (row.getValue() != t.hits) throw new AssertionError("Wrong TSV score");
                System.out.println(t.summary() + " refSim=OK");
            }
        } else {
            new RectResetSearch().run(args.length > 0 ? Integer.parseInt(args[0]) : 60,
                args.length > 1 ? Integer.parseInt(args[1]) : 2,
                args.length > 2 ? Long.parseLong(args[2]) : 472);
        }
    }
}
