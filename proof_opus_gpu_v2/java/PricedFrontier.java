import java.io.IOException;
import java.nio.ByteOrder;
import java.nio.IntBuffer;
import java.nio.channels.FileChannel;
import java.nio.file.*;
import java.util.*;

/**
 * Astra's Frontier estimator (proof_astra/Frontier.java, "hollow" mode, same seed and sampling loop)
 * run on DUMPED tables from a directory written by TableDump2, so the estimate refers to exactly the
 * tables the GPU uses (any seam-price vector).
 *
 * Gale.Table has no "load" constructor, so default tables are built and their free/any/bonus/direct
 * contents are overwritten with the dumped ones.  At every Frontier bound call the pending digit is
 * unknown, so Gale.Table.exact() returns any[slot] directly; bonus is overwritten anyway.
 *
 * Extensions: geo.txt "ccor c" (center correction, PricedTable2 center split) replaces the +1 of
 * Gale.total; an optional second table directory is used for the reflected tiling (r = 1), the
 * bound being min(tiling 0 with TABLEDIR, tiling 1 with TABLEDIR1) exactly as on the GPU.
 *
 * usage: java -Xmx5g -cp "build/astra;build/dump" PricedFrontier N TABLEDIR CUTOFF K REPS [TABLEDIR1]
 */
class PricedFrontier extends WindEstimate {
    final Gale g0, g1;

    PricedFrontier(int n, int k, long seed, Gale a, Gale b) {
        super(n, k, 0, 1, seed);
        g0 = a; g1 = b;
    }

    int cap(int[] g, int p, int d) {
        int u = g0.bound(g, p, d, 0, false, -1);
        return n % 2 == 0 ? u : Math.min(u, g1.bound(g, p, d, 1, false, -1));
    }

    /** Hollow with the center correction as a parameter (Gale.total with +ccor instead of +1). */
    static final class PHollow extends Hollow {
        final int ccor;
        PHollow(int n, Gale.Table base, Gale.Table hol, int ccor) { super(n, base, hol); this.ccor = ccor; }
        @Override int total(int p, int exitTile) {
            int best = p == center ? -1 : tab.direct;
            for (int a = 0; a < 4; a++) {
                if (exitTile >= 0 && a != exitTile) continue;
                int x = v[a] >>> 16, y = v[(a + 1) & 3] & 65535, b = v[(a + 2) & 3] & 65535, c = v[(a + 3) & 3] & 65535;
                if (x == 0 || y == 0 || b == 0 || c == 0) continue;
                best = Math.max(best, (x + y + b + c - 4 * BASE + (p == center ? ccor : 0)) / tab.scale);
            }
            return best;
        }
    }

    double sample() {  // verbatim copy of Frontier.sample()
        int count = (n + 1) / 2;
        double nodes = count, weight = 1;
        for (int i = 0; i < count; i++) {
            State s = live[i];
            Arrays.fill(s.g, -1); for (int q : f.cells) s.g[q] = 0;
            s.p = f.cells[i]; s.d = s.h = 0;
        }
        while (count > 0) {
            int next = 0, alive = 0;
            for (int i = 0; i < count; i++) {
                State s = live[i];
                int cap = cap(s.g, s.p, s.d);
                if (s.h + cap <= f.witness[n]) continue;
                alive++;
                for (int v = 1; v <= 3; v++) {
                    State t = pool[next]; copy(t, s);
                    if (advance(t, v)) next++;
                }
            }
            nodes += 3.0 * weight * alive;
            count = Math.min(next, K);
            if (next > K) weight *= (double) next / K;
            for (int i = 0; i < count; i++) {
                int j = next > K ? rng.nextInt(i, next) : i;
                State temp = pool[j]; pool[j] = pool[i]; pool[i] = temp;
                copy(live[i], pool[i]);
            }
        }
        return nodes;
    }

    static void load(int[] dst, Path file) throws IOException {
        try (FileChannel ch = FileChannel.open(file, StandardOpenOption.READ)) {
            if (ch.size() != 4L * dst.length) throw new IOException(file + ": size " + ch.size() + " != " + 4L * dst.length);
            IntBuffer ib = ch.map(FileChannel.MapMode.READ_ONLY, 0, ch.size()).order(ByteOrder.LITTLE_ENDIAN).asIntBuffer();
            ib.get(dst);
        }
    }

    static Map<String, String> geo(Path dir) throws IOException {
        Map<String, String> m = new HashMap<>();
        for (String line : Files.readAllLines(dir.resolve("geo.txt"))) {
            int sp = line.indexOf(' ');
            if (sp > 0 && !line.startsWith("cell")) m.put(line.substring(0, sp), line.substring(sp + 1).trim());
        }
        return m;
    }

    // bonus[] is NOT updated: Frontier only bounds states whose pending digit is unknown, where
    // Gale.Table.exact() returns any[slot] and never re-walks segments (which would use bonus[]).
    static void inject(Gale.Table t, Path dir, String tag, int direct) throws IOException {
        load(t.free, dir.resolve("free_" + tag + ".bin"));
        load(t.any, dir.resolve("any_" + tag + ".bin"));
        t.direct = direct;
    }

    static Gale hollowFrom(int n, Path dir) throws IOException {
        Map<String, String> g = geo(dir);
        Gale.Table base = new Gale.Table(n), hol = new Gale.Table(n, 0, true);
        inject(base, dir, "P", Integer.parseInt(g.get("directP")));
        inject(hol, dir, "H", Integer.parseInt(g.get("directH")));
        return new PHollow(n, base, hol, Integer.parseInt(g.getOrDefault("ccor", "1")));
    }

    public static void main(String[] args) throws IOException {
        Thread.currentThread().setPriority(Thread.MIN_PRIORITY);
        int n = Integer.parseInt(args[0]);
        Path dir = Paths.get(args[1]);
        int cutoff = Integer.parseInt(args[2]), k = Integer.parseInt(args[3]), rep = Integer.parseInt(args[4]);
        if (n % 2 == 0) throw new IllegalArgumentException("odd n only (Hollow mode)");
        long t0 = System.nanoTime();
        Path dir1 = args.length > 5 ? Paths.get(args[5]) : dir;
        Gale ga = hollowFrom(n, dir), gb = dir1.equals(dir) ? ga : hollowFrom(n, dir1);
        long seed = 356400 + n;
        PricedFrontier e = new PricedFrontier(n, k, seed, ga, gb);
        e.f.witness[n] = cutoff;
        System.out.printf(Locale.ROOT, "PricedFrontier n=%d tables=%s tables1=%s cutoff=%d K=%d reps=%d seed=%d setup=%.1fs%n",
                n, dir, dir1, cutoff, k, rep, seed, (System.nanoTime() - t0) * 1e-9);
        double sum = 0, sq = 0; long t = System.nanoTime();
        for (int i = 1; i <= rep; i++) {
            double a = e.sample(); sum += a; sq += a * a;
            System.out.printf(Locale.ROOT, "rep=%d nodes=%.7g sec=%.1f%n", i, a, (System.nanoTime() - t) * 1e-9);
        }
        double mean = sum / rep, se = Math.sqrt(Math.max(0, sq / rep - mean * mean) / (rep - 1));
        System.out.printf(Locale.ROOT, "mean=%.7g SE=%.4g%n", mean, se);
    }
}
