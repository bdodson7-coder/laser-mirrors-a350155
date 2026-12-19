import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;

/**
 * High-speed multi-threaded plain (non-AI) search for OEIS A350155:
 * Laser and flipping mirrors on an n x n grid.
 *
 * Grid encoding (padded (n+2) x (n+2), stride S = n + 2):
 *   0 = '.' (empty)
 *   1 = wall (border sentinel)
 *   2 = '\' (mirror)
 *   3 = '/' (mirror)
 *
 * Directions:
 *   0 = Down  (+S)
 *   1 = Up    (-S)
 *   2 = Right (+1)
 *   3 = Left  (-1)
 *
 * Reflection identity:
 *   hitting '\' (2): dir ^= 2; cell ^= 1 (becomes 3 '/')
 *   hitting '/' (3): dir ^= 3; cell ^= 1 (becomes 2 '\')
 */
public class LaserSearch {

    // Fast xoshiro256** PRNG (thread-local, zero contention)
    static final class FastRng {
        private long s0, s1, s2, s3;

        FastRng(long seed) {
            s0 = splitMix64(seed);
            s1 = splitMix64(seed + 0x9e3779b97f4a7c15L);
            s2 = splitMix64(seed + 0x3c6ef372fe94f82aL);
            s3 = splitMix64(seed + 0xda3e39cb94b95bdbL);
        }

        private static long splitMix64(long x) {
            x += 0x9e3779b97f4a7c15L;
            x = (x ^ (x >>> 30)) * 0xbf58476d1ce4e5b9L;
            x = (x ^ (x >>> 27)) * 0x94d049bb133111ebL;
            return x ^ (x >>> 31);
        }

        long nextLong() {
            final long result = Long.rotateLeft(s1 * 5, 7) * 9;
            final long t = s1 << 17;
            s2 ^= s0;
            s3 ^= s1;
            s1 ^= s2;
            s0 ^= s3;
            s2 ^= t;
            s3 = Long.rotateLeft(s3, 45);
            return result;
        }

        int nextInt(int bound) {
            return (int) (Long.remainderUnsigned(nextLong(), bound));
        }

        double nextDouble() {
            return (nextLong() >>> 11) * 0x1.0p-53;
        }
    }

    // Independent reference simulator (matches OEIS A350155 & laser_check.py literally)
    static int refSim(String[] rows, int col) {
        int n = rows.length;
        int[][] g = new int[n][n];
        for (int r = 0; r < n; r++) {
            for (int c = 0; c < n; c++) {
                char ch = rows[r].charAt(c);
                g[r][c] = (ch == '\\') ? 1 : (ch == '/' ? 2 : 0);
            }
        }
        int r = 0, c = col, dr = 1, dc = 0, hits = 0;
        while (r >= 0 && r < n && c >= 0 && c < n) {
            int v = g[r][c];
            if (v == 1) {
                int tmp = dr; dr = dc; dc = tmp;
                g[r][c] = 2;
                hits++;
            } else if (v == 2) {
                int tmp = dr; dr = -dc; dc = -tmp;
                g[r][c] = 1;
                hits++;
            }
            r += dr;
            c += dc;
        }
        return hits;
    }

    static byte[] makePaddedBoard(int n) {
        int S = n + 2;
        byte[] g = new byte[S * S];
        Arrays.fill(g, (byte) 1);
        for (int r = 0; r < n; r++) {
            for (int c = 0; c < n; c++) {
                g[(r + 1) * S + (c + 1)] = 0;
            }
        }
        return g;
    }

    static byte[] parseBoard(String[] rows) {
        int n = rows.length;
        int S = n + 2;
        byte[] g = makePaddedBoard(n);
        for (int r = 0; r < n; r++) {
            for (int c = 0; c < n; c++) {
                char ch = rows[r].charAt(c);
                g[(r + 1) * S + (c + 1)] = (byte) (ch == '\\' ? 2 : (ch == '/' ? 3 : 0));
            }
        }
        return g;
    }

    static String[] toStrings(byte[] g, int n) {
        int S = n + 2;
        String[] rows = new String[n];
        StringBuilder sb = new StringBuilder(n);
        for (int r = 0; r < n; r++) {
            sb.setLength(0);
            for (int c = 0; c < n; c++) {
                byte v = g[(r + 1) * S + (c + 1)];
                sb.append(v == 2 ? '\\' : (v == 3 ? '/' : '.'));
            }
            rows[r] = sb.toString();
        }
        return rows;
    }

    static String formatBoard(byte[] g, int n, int col) {
        StringBuilder sb = new StringBuilder();
        for (int c = 0; c < col; c++) sb.append(' ');
        sb.append("V\n");
        for (String row : toStrings(g, n)) {
            sb.append(row).append('\n');
        }
        return sb.toString();
    }

    // Ultra-fast padded simulator (zero allocations)
    static int fastSim(byte[] g, byte[] w, int n, int startPos, int startDir, int[] step) {
        System.arraycopy(g, 0, w, 0, g.length);
        int pos = startPos;
        int dir = startDir;
        int hits = 0;
        while (true) {
            int v = w[pos];
            if (v >= 2) {
                dir ^= v;
                w[pos] = (byte) (v ^ 1);
                hits++;
            } else if (v == 1) {
                return hits;
            }
            pos += step[dir];
        }
    }

    // Simulator that also records which interior cells (0..n*n-1) were visited (for n <= 8)
    static int simWithMask(byte[] g, byte[] w, int n, int col, int[] step, int[] posToCell, long[] outMask) {
        System.arraycopy(g, 0, w, 0, g.length);
        int S = n + 2;
        int pos = S + 1 + col;
        int dir = 0;
        int hits = 0;
        long mask = 0L;
        while (true) {
            int v = w[pos];
            if (v == 1) {
                outMask[0] = mask;
                return hits;
            }
            mask |= (1L << posToCell[pos]);
            if (v >= 2) {
                dir ^= v;
                w[pos] = (byte) (v ^ 1);
                hits++;
            }
            pos += step[dir];
        }
    }

    // Rotate 90 degrees clockwise: (r, c) -> (c, n-1-r); mirrors '\' <-> '/'
    static byte[] rotateCW(byte[] g, int n) {
        int S = n + 2;
        byte[] out = makePaddedBoard(n);
        for (int r = 0; r < n; r++) {
            for (int c = 0; c < n; c++) {
                byte v = g[(r + 1) * S + (c + 1)];
                byte nv = (v >= 2) ? (byte) (v ^ 1) : 0;
                out[(c + 1) * S + (n - r)] = nv;
            }
        }
        return out;
    }

    // Mirror horizontally: (r, c) -> (r, n-1-c); mirrors '\' <-> '/'
    static byte[] flipH(byte[] g, int n) {
        int S = n + 2;
        byte[] out = makePaddedBoard(n);
        for (int r = 0; r < n; r++) {
            for (int c = 0; c < n; c++) {
                byte v = g[(r + 1) * S + (c + 1)];
                byte nv = (v >= 2) ? (byte) (v ^ 1) : 0;
                out[(r + 1) * S + (n - c)] = nv;
            }
        }
        return out;
    }

    // Check all 4*n perimeter entries and return canonicalized (top entry, col <= (n-1)/2) best board
    static final class Solution {
        final int hits;
        final byte[] board;
        final int col;
        final long evalFound;
        final double secFound;
        final String method;

        Solution(int hits, byte[] board, int col, long evalFound, double secFound, String method) {
            this.hits = hits;
            this.board = board.clone();
            this.col = col;
            this.evalFound = evalFound;
            this.secFound = secFound;
            this.method = method;
        }
    }

    static Solution bestOrientation(byte[] g, int n, int[] step, long evals, double secs, String method) {
        int S = n + 2;
        byte[] w = new byte[S * S];
        byte[] cur = g.clone();
        int bestHits = -1;
        byte[] bestBoard = null;
        int bestCol = 0;
        for (int rot = 0; rot < 4; rot++) {
            for (int col = 0; col < n; col++) {
                int h = fastSim(cur, w, n, S + 1 + col, 0, step);
                if (h > bestHits) {
                    bestHits = h;
                    bestBoard = cur.clone();
                    bestCol = col;
                }
            }
            cur = rotateCW(cur, n);
        }
        if (bestCol > (n - 1) / 2) {
            bestBoard = flipH(bestBoard, n);
            bestCol = n - 1 - bestCol;
        }
        return new Solution(bestHits, bestBoard, bestCol, evals, secs, method);
    }

    // Exact 1-opt + 2-opt steepest ascent polish (on interior cells)
    static int polish12(byte[] g, byte[] w, int n, int col, int[] step, int[] cellToPos, AtomicLong evalCounter) {
        int S = n + 2;
        int startPos = S + 1 + col;
        int N = n * n;
        int best = fastSim(g, w, n, startPos, 0, step);
        evalCounter.incrementAndGet();
        final byte[] vals = {0, 2, 3};

        boolean improved = true;
        while (improved) {
            improved = false;
            // 1-opt pass
            int bestI = -1;
            byte bestV = 0;
            for (int i = 0; i < N; i++) {
                int p = cellToPos[i];
                byte orig = g[p];
                for (byte nv : vals) {
                    if (nv == orig) continue;
                    g[p] = nv;
                    int h = fastSim(g, w, n, startPos, 0, step);
                    evalCounter.incrementAndGet();
                    if (h > best) {
                        best = h;
                        bestI = i;
                        bestV = nv;
                    }
                }
                g[p] = orig;
            }
            if (bestI >= 0) {
                g[cellToPos[bestI]] = bestV;
                improved = true;
                continue;
            }

            // 2-opt pass (first-improvement or steepest; steepest is only ~4700 evals for n=7!)
            int bestA = -1, bestB = -1;
            byte bestVa = 0, bestVb = 0;
            for (int a = 0; a < N; a++) {
                int pa = cellToPos[a];
                byte oa = g[pa];
                for (byte va : vals) {
                    if (va == oa) continue;
                    g[pa] = va;
                    for (int b = a + 1; b < N; b++) {
                        int pb = cellToPos[b];
                        byte ob = g[pb];
                        for (byte vb : vals) {
                            if (vb == ob) continue;
                            g[pb] = vb;
                            int h = fastSim(g, w, n, startPos, 0, step);
                            evalCounter.incrementAndGet();
                            if (h > best) {
                                best = h;
                                bestA = a;
                                bestB = b;
                                bestVa = va;
                                bestVb = vb;
                            }
                        }
                        g[pb] = ob;
                    }
                }
                g[pa] = oa;
            }
            if (bestA >= 0) {
                g[cellToPos[bestA]] = bestVa;
                g[cellToPos[bestB]] = bestVb;
                improved = true;
            }
        }
        return best;
    }

    // Verify all OEIS A350155 published boards
    static void verifyKnownBoards() {
        Object[][] known = {
            {1, 0, 1, new String[]{"\\"}},
            {2, 0, 6, new String[]{"\\\\", "\\/"}},
            {3, 0, 18, new String[]{"\\\\\\", "/\\/", "\\./"}},
            {4, 0, 49, new String[]{"\\\\\\\\", "\\\\/.", "\\///", "\\\\//"}},
            {5, 0, 120, new String[]{"\\\\\\.\\", "/\\\\\\\\", "/./\\\\", "\\/\\//", "\\\\/./"}},
            {6, 0, 233, new String[]{"\\\\\\/\\\\", "\\\\..\\\\", "/\\//\\/", ".//\\\\.", "\\\\\\\\//", "\\.\\/./"}},
            {7, 0, 428, new String[]{"\\\\...\\\\", ".\\\\.\\\\.", "..\\\\\\..", "../.\\..", "..\\\\/..", ".\\\\.//.", "\\\\...//"}},
            {8, 0, 810, new String[]{"\\\\....\\\\", ".\\\\..\\\\.", "..\\\\\\\\..", "...\\\\...", "../..\\..", "..\\\\//..", ".\\\\..//.", "\\\\....//"}}
        };
        for (Object[] k : known) {
            int n = (int) k[0];
            int col = (int) k[1];
            int expected = (int) k[2];
            String[] rows = (String[]) k[3];
            int ref = refSim(rows, col);
            byte[] g = parseBoard(rows);
            int S = n + 2;
            int[] step = {S, -S, 1, -1};
            byte[] w = new byte[S * S];
            int fast = fastSim(g, w, n, S + 1 + col, 0, step);
            if (ref != expected || fast != expected) {
                throw new AssertionError("Verification failed for n=" + n + ": expected=" + expected + " ref=" + ref + " fast=" + fast);
            }
        }
        System.out.println("[OK] Verified all 8 OEIS A350155 boards (n=1..8: 1, 6, 18, 49, 120, 233, 428, 810).");
    }

    // Check 1-opt, 2-opt, and 3-opt neighborhood around the published 7x7 (428) board
    static void checkPublished428Neighborhood() {
        String[] p7 = {"\\\\...\\\\", ".\\\\.\\\\.", "..\\\\\\..", "../.\\..", "..\\\\/..", ".\\\\.//.", "\\\\...//"};
        int n = 7, S = n + 2, N = n * n;
        int[] step = {S, -S, 1, -1};
        int[] cellToPos = new int[N];
        for (int i = 0; i < N; i++) cellToPos[i] = (i / n + 1) * S + (i % n + 1);
        byte[] g = parseBoard(p7);
        byte[] w = new byte[S * S];
        final byte[] vals = {0, 2, 3};

        int best1 = 428, best2 = 428, best3 = 428;
        byte[] best3Board = g.clone();
        long t0 = System.nanoTime();
        long evals = 0;

        // 1-opt & 2-opt & 3-opt (3-opt is C(49,3)*8 = 18424 * 8 = 147,392 evals -> <0.1s!)
        for (int a = 0; a < N; a++) {
            int pa = cellToPos[a];
            byte oa = g[pa];
            for (byte va : vals) {
                if (va == oa) continue;
                g[pa] = va;
                int h1 = fastSim(g, w, n, S + 1, 0, step);
                evals++;
                if (h1 > best1) best1 = h1;
                for (int b = a + 1; b < N; b++) {
                    int pb = cellToPos[b];
                    byte ob = g[pb];
                    for (byte vb : vals) {
                        if (vb == ob) continue;
                        g[pb] = vb;
                        int h2 = fastSim(g, w, n, S + 1, 0, step);
                        evals++;
                        if (h2 > best2) best2 = h2;
                        for (int c = b + 1; c < N; c++) {
                            int pc = cellToPos[c];
                            byte oc = g[pc];
                            for (byte vc : vals) {
                                if (vc == oc) continue;
                                g[pc] = vc;
                                int h3 = fastSim(g, w, n, S + 1, 0, step);
                                evals++;
                                if (h3 > best3) {
                                    best3 = h3;
                                    best3Board = g.clone();
                                }
                            }
                            g[pc] = oc;
                        }
                    }
                    g[pb] = ob;
                }
            }
            g[pa] = oa;
        }
        double sec = (System.nanoTime() - t0) / 1e9;
        System.out.printf("[Neighborhood of published 7x7=428] 1-flip max=%d, 2-flip max=%d, 3-flip max=%d (%d evals in %.3fs)%n",
                best1, best2, best3, evals, sec);
        if (best3 > 428) {
            System.out.println("  IMPROVEMENT FOUND within 3 flips of 428! Ref check = " + refSim(toStrings(best3Board, 7), 0));
            System.out.print(formatBoard(best3Board, 7, 0));
        }
    }

    // Shared search state across threads
    static final class SharedState {
        final int n;
        final int S;
        final int N;
        final int[] step;
        final int[] cellToPos;
        final int[] posToCell;
        final long startNanos;
        final long deadlineNanos;
        final int targetStop; // optional early stop threshold (<=0 means run full duration)
        final Path outDir;

        final AtomicInteger globalBestHits = new AtomicInteger(0);
        final AtomicLong totalEvals = new AtomicLong(0);
        final AtomicBoolean stopFlag = new AtomicBoolean(false);
        final Object lock = new Object();
        Solution globalBest = null;

        // Diverse elite pool (up to 32 distinct boards)
        final List<Solution> elites = new ArrayList<>();
        final Set<String> eliteKeys = new HashSet<>();
        final ConcurrentLinkedQueue<Solution> polishQueue = new ConcurrentLinkedQueue<>();

        SharedState(int n, double seconds, int targetStop, Path outDir) {
            this.n = n;
            this.S = n + 2;
            this.N = n * n;
            this.step = new int[]{S, -S, 1, -1};
            this.cellToPos = new int[N];
            this.posToCell = new int[S * S];
            Arrays.fill(posToCell, -1);
            for (int i = 0; i < N; i++) {
                int p = (i / n + 1) * S + (i % n + 1);
                cellToPos[i] = p;
                posToCell[p] = i;
            }
            this.startNanos = System.nanoTime();
            this.deadlineNanos = startNanos + (long) (seconds * 1e9);
            this.targetStop = targetStop;
            this.outDir = outDir;
        }

        double elapsedSec() {
            return (System.nanoTime() - startNanos) / 1e9;
        }

        boolean shouldStop() {
            return stopFlag.get() || System.nanoTime() >= deadlineNanos;
        }

        // Check Hamming distance on interior cells to keep elite pool genuinely diverse
        int hamming(byte[] a, byte[] b) {
            int d = 0;
            for (int p : cellToPos) if (a[p] != b[p]) d++;
            return d;
        }

        void submitCandidate(byte[] board, int col, int hits, String method) {
            // Quick filter before locking
            int curBest = globalBestHits.get();
            if (hits < curBest - 20 && elites.size() >= 24) return;

            Solution canon = bestOrientation(board, n, step, totalEvals.get(), elapsedSec(), method);
            int ref = refSim(toStrings(canon.board, n), canon.col);
            if (ref != canon.hits) {
                throw new AssertionError("MISMATCH between fastSim=" + canon.hits + " and refSim=" + ref);
            }

            synchronized (lock) {
                // Keep elite pool diverse: replace an existing elite if within Hamming distance <= 4
                int nearIdx = -1;
                for (int i = 0; i < elites.size(); i++) {
                    Solution e = elites.get(i);
                    if (e.col == canon.col && hamming(e.board, canon.board) <= 4) {
                        nearIdx = i;
                        break;
                    }
                }
                boolean added = false;
                if (nearIdx >= 0) {
                    if (canon.hits > elites.get(nearIdx).hits) {
                        elites.set(nearIdx, canon);
                        added = true;
                    }
                } else if (elites.size() < 32 || canon.hits > elites.get(elites.size() - 1).hits) {
                    elites.add(canon);
                    added = true;
                }
                if (added) {
                    elites.sort((a, b) -> Integer.compare(b.hits, a.hits));
                    while (elites.size() > 32) {
                        elites.remove(elites.size() - 1);
                    }
                    if (polishQueue.size() < 64 && canon.hits >= Math.max(20, globalBestHits.get() - 25)) {
                        polishQueue.offer(canon);
                    }
                }
                if (canon.hits > globalBestHits.get()) {
                    globalBestHits.set(canon.hits);
                    globalBest = canon;
                    System.out.printf("[NEW BEST n=%d] %d hits | t=%.1fs | evals=%,d | method=%s | col=%d%n",
                            n, canon.hits, canon.secFound, canon.evalFound, method, canon.col);
                    System.out.print(formatBoard(canon.board, n, canon.col));
                    System.out.flush();
                    saveBest(canon);
                    if (targetStop > 0 && canon.hits >= targetStop) {
                        stopFlag.set(true);
                    }
                }
            }
        }

        Solution pickRandomElite(FastRng rng) {
            synchronized (lock) {
                if (elites.isEmpty()) return null;
                // Bias toward higher-ranked elites
                int k = elites.size();
                int idx = (int) (Math.pow(rng.nextDouble(), 2.0) * k);
                if (idx >= k) idx = k - 1;
                return elites.get(idx);
            }
        }

        void saveBest(Solution sol) {
            if (outDir == null) return;
            try {
                Files.createDirectories(outDir);
                String text = String.format(
                        "n=%d%nhits=%d%ncol=%d%nelapsed_sec=%.2f%nevals=%d%nmethod=%s%n%n%s",
                        n, sol.hits, sol.col, sol.secFound, sol.evalFound, sol.method,
                        formatBoard(sol.board, n, sol.col));
                Files.writeString(outDir.resolve("best_" + n + "x" + n + ".txt"), text, StandardCharsets.UTF_8);
                // Also append to milestones log
                String line = String.format("%.2f,%d,%d,%s,%d%n",
                        sol.secFound, sol.evalFound, sol.hits, sol.method, sol.col);
                Files.writeString(outDir.resolve("milestones_" + n + "x" + n + ".csv"),
                        line, StandardCharsets.UTF_8, StandardOpenOption.CREATE, StandardOpenOption.APPEND);
            } catch (IOException e) {
                System.err.println("Failed saving best: " + e.getMessage());
            }
        }
    }

    static byte randomCell(FastRng rng, double emptyProb) {
        double u = rng.nextDouble();
        if (u < emptyProb) return 0;
        return (u < emptyProb + (1.0 - emptyProb) * 0.5) ? (byte) 2 : (byte) 3;
    }

    static byte[] randomBoard(FastRng rng, int n, int[] cellToPos) {
        byte[] g = makePaddedBoard(n);
        double emptyProb = rng.nextDouble() * 0.60; // vary mirror density from 40% to 100%
        for (int p : cellToPos) {
            g[p] = randomCell(rng, emptyProb);
        }
        return g;
    }

    // Apply 1..k mutations to board (recording undo info for fast rollback without full copy)
    static int pickMutCell(FastRng rng, int N, long visitedMask, boolean preferVisited) {
        if (preferVisited && visitedMask != 0L) {
            int count = Long.bitCount(visitedMask);
            int target = rng.nextInt(count);
            long m = visitedMask;
            for (int k = 0; k < target; k++) {
                m &= (m - 1);
            }
            return Long.numberOfTrailingZeros(m);
        }
        return rng.nextInt(N);
    }

    // Worker type A: Simulated Annealing + Iterated Local Search (log or linear temperature)
    static void runSaWorker(SharedState st, int workerId, boolean logScale) {
        FastRng rng = new FastRng(0x517cc1b727220a95L ^ (workerId * 0x9e3779b97f4a7c15L) ^ System.nanoTime());
        int n = st.n, S = st.S, N = st.N;
        int[] step = st.step;
        int[] c2p = st.cellToPos;
        int[] p2c = st.posToCell;
        byte[] w = new byte[S * S];
        long[] maskBuf = new long[1];
        int[] undoPos = new int[6];
        byte[] undoVal = new byte[6];
        final byte[] vals = {0, 2, 3};

        String methodName = (logScale ? "SA-log-" : "SA-lin-") + workerId;
        long localEvals = 0;
        int runNum = 0;

        while (!st.shouldStop()) {
            runNum++;
            byte[] g;
            int col;
            // 70% fresh random restart, 30% ruin-and-recreate from an elite board
            Solution elite = (runNum > 2 && rng.nextDouble() < 0.30) ? st.pickRandomElite(rng) : null;
            if (elite != null) {
                g = elite.board.clone();
                col = elite.col;
                int ruinCount = 3 + rng.nextInt(Math.max(4, N / 4));
                for (int r = 0; r < ruinCount; r++) {
                    int p = c2p[rng.nextInt(N)];
                    g[p] = vals[rng.nextInt(3)];
                }
                if (rng.nextDouble() < 0.15) col = rng.nextInt(n);
            } else {
                g = randomBoard(rng, n, c2p);
                col = rng.nextInt((n + 1) / 2);
            }

            int cur = simWithMask(g, w, n, col, step, p2c, maskBuf);
            long visitedMask = maskBuf[0];
            int runBest = cur;
            byte[] runBestBoard = g.clone();
            int runBestCol = col;
            localEvals++;

            int steps = 250_000 + rng.nextInt(350_000);
            double T0 = logScale ? (0.25 + rng.nextDouble() * 0.35) : (25.0 + rng.nextDouble() * 45.0);
            double T1 = logScale ? (0.005 + rng.nextDouble() * 0.015) : (0.25 + rng.nextDouble() * 0.75);
            double decay = Math.pow(T1 / T0, 1.0 / steps);
            double T = T0;

            for (int s = 0; s < steps; s++) {
                if ((s & 4095) == 0) {
                    st.totalEvals.addAndGet(localEvals);
                    localEvals = 0;
                    if (st.shouldStop()) break;
                }
                T *= decay;

                int nUndo = 0;
                int newCol = col;
                double op = rng.nextDouble();
                if (op < 0.015) {
                    newCol = rng.nextInt(n);
                } else if (op < 0.09) {
                    // Swap two cells (one on path, one random)
                    int i1 = pickMutCell(rng, N, visitedMask, rng.nextDouble() < 0.7);
                    int i2 = rng.nextInt(N);
                    if (i1 != i2) {
                        int p1 = c2p[i1], p2 = c2p[i2];
                        byte v1 = g[p1], v2 = g[p2];
                        if (v1 != v2) {
                            undoPos[0] = p1; undoVal[0] = v1;
                            undoPos[1] = p2; undoVal[1] = v2;
                            g[p1] = v2; g[p2] = v1;
                            nUndo = 2;
                        }
                    }
                } else {
                    // Mutate 1, 2, or 3 cells (heavily biased to 1-2 cells, 65% path-focused)
                    double m = rng.nextDouble();
                    int k = (m < 0.62) ? 1 : (m < 0.90 ? 2 : 3);
                    boolean preferPath = rng.nextDouble() < 0.68;
                    for (int j = 0; j < k; j++) {
                        int idx = pickMutCell(rng, N, visitedMask, preferPath && j == 0);
                        int p = c2p[idx];
                        byte orig = g[p];
                        byte nv = vals[rng.nextInt(3)];
                        if (nv == orig) nv = vals[(orig == 0 ? 1 : (orig == 2 ? 2 : 0))];
                        undoPos[nUndo] = p;
                        undoVal[nUndo] = orig;
                        nUndo++;
                        g[p] = nv;
                    }
                }

                int v = fastSim(g, w, n, S + 1 + newCol, 0, step);
                localEvals++;

                boolean accept;
                if (v >= cur) {
                    accept = true;
                } else {
                    double delta = logScale
                            ? (Math.log(v + 1.0) - Math.log(cur + 1.0))
                            : (v - cur);
                    accept = (rng.nextDouble() < Math.exp(delta / T));
                }

                if (accept) {
                    cur = v;
                    col = newCol;
                    // Refresh visited mask occasionally or on improvement
                    if (v >= runBest || (s & 7) == 0) {
                        simWithMask(g, w, n, col, step, p2c, maskBuf);
                        visitedMask = maskBuf[0];
                        localEvals++;
                    }
                    if (v > runBest) {
                        runBest = v;
                        System.arraycopy(g, 0, runBestBoard, 0, g.length);
                        runBestCol = col;
                        if (v >= Math.max(15, st.globalBestHits.get() - 12)) {
                            st.submitCandidate(runBestBoard, runBestCol, runBest, methodName);
                        }
                    }
                } else {
                    for (int j = nUndo - 1; j >= 0; j--) {
                        g[undoPos[j]] = undoVal[j];
                    }
                }
            }

            // End-of-run 1-opt+2-opt polish on good runs
            if (!st.shouldStop() && runBest >= Math.max(15, st.globalBestHits.get() - 40)) {
                int polished = polish12(runBestBoard, w, n, runBestCol, step, c2p, st.totalEvals);
                if (polished > runBest) runBest = polished;
                st.submitCandidate(runBestBoard, runBestCol, runBest, methodName + "+polish");
            }
        }
        st.totalEvals.addAndGet(localEvals);
    }

    // Worker type B: Parallel Tempering (Replica Exchange across 8 temperatures)
    static void runPtWorker(SharedState st, int workerId) {
        FastRng rng = new FastRng(0xa0761d6478bd642fL ^ (workerId * 0xe7037ed1a0b428dbL) ^ System.nanoTime());
        int n = st.n, S = st.S, N = st.N;
        int[] step = st.step;
        int[] c2p = st.cellToPos;
        int[] p2c = st.posToCell;
        byte[] w = new byte[S * S];
        long[] maskBuf = new long[1];
        final byte[] vals = {0, 2, 3};
        String methodName = "PT-" + workerId;

        final int R = 8;
        final double[] temps = {0.010, 0.025, 0.060, 0.14, 0.30, 0.65, 1.30, 2.50};
        byte[][] boards = new byte[R][];
        int[] cols = new int[R];
        int[] scores = new int[R];
        long[] masks = new long[R];

        long localEvals = 0;
        int cycle = 0;
        int[] undoPos = new int[4];
        byte[] undoVal = new byte[4];

        // Initialize ladder
        for (int r = 0; r < R; r++) {
            boards[r] = randomBoard(rng, n, c2p);
            cols[r] = rng.nextInt((n + 1) / 2);
            scores[r] = simWithMask(boards[r], w, n, cols[r], step, p2c, maskBuf);
            masks[r] = maskBuf[0];
            localEvals++;
        }

        int bestSinceRestart = 0;
        int staleCycles = 0;

        while (!st.shouldStop()) {
            cycle++;
            if ((cycle & 15) == 0) {
                st.totalEvals.addAndGet(localEvals);
                localEvals = 0;
            }

            // Re-seed hot replica or full restart if ladder stalls
            if (staleCycles > 1200) {
                staleCycles = 0;
                bestSinceRestart = 0;
                for (int r = 0; r < R; r++) {
                    Solution elite = (r < 2 && rng.nextDouble() < 0.5) ? st.pickRandomElite(rng) : null;
                    if (elite != null) {
                        boards[r] = elite.board.clone();
                        cols[r] = elite.col;
                        int ruin = 5 + rng.nextInt(Math.max(5, N / 3));
                        for (int q = 0; q < ruin; q++) boards[r][c2p[rng.nextInt(N)]] = vals[rng.nextInt(3)];
                    } else {
                        boards[r] = randomBoard(rng, n, c2p);
                        cols[r] = rng.nextInt((n + 1) / 2);
                    }
                    scores[r] = simWithMask(boards[r], w, n, cols[r], step, p2c, maskBuf);
                    masks[r] = maskBuf[0];
                    localEvals++;
                }
            }

            // Run 250 MC steps per replica
            for (int r = 0; r < R; r++) {
                byte[] g = boards[r];
                int col = cols[r];
                int cur = scores[r];
                long mask = masks[r];
                double T = temps[r];

                for (int s = 0; s < 250; s++) {
                    int nUndo = 0;
                    int newCol = col;
                    if (rng.nextDouble() < 0.015) {
                        newCol = rng.nextInt(n);
                    } else {
                        int k = (rng.nextDouble() < 0.68) ? 1 : 2;
                        boolean pref = rng.nextDouble() < 0.70;
                        for (int j = 0; j < k; j++) {
                            int idx = pickMutCell(rng, N, mask, pref && j == 0);
                            int p = c2p[idx];
                            byte orig = g[p];
                            byte nv = vals[rng.nextInt(3)];
                            if (nv == orig) nv = vals[(orig == 0 ? 1 : (orig == 2 ? 2 : 0))];
                            undoPos[nUndo] = p;
                            undoVal[nUndo] = orig;
                            nUndo++;
                            g[p] = nv;
                        }
                    }
                    int v = fastSim(g, w, n, S + 1 + newCol, 0, step);
                    localEvals++;
                    boolean acc = (v >= cur) || (rng.nextDouble() < Math.exp((Math.log(v + 1.0) - Math.log(cur + 1.0)) / T));
                    if (acc) {
                        cur = v;
                        col = newCol;
                        if (v > bestSinceRestart) {
                            bestSinceRestart = v;
                            staleCycles = 0;
                            simWithMask(g, w, n, col, step, p2c, maskBuf);
                            mask = maskBuf[0];
                            localEvals++;
                            if (v >= Math.max(15, st.globalBestHits.get() - 12)) {
                                st.submitCandidate(g, col, v, methodName);
                            }
                        } else if ((s & 15) == 0) {
                            simWithMask(g, w, n, col, step, p2c, maskBuf);
                            mask = maskBuf[0];
                            localEvals++;
                        }
                    } else {
                        for (int j = nUndo - 1; j >= 0; j--) g[undoPos[j]] = undoVal[j];
                    }
                }
                cols[r] = col;
                scores[r] = cur;
                masks[r] = mask;
            }
            staleCycles++;

            // Replica exchange swaps (alternating even/odd pairs)
            int startPair = cycle & 1;
            for (int r = startPair; r < R - 1; r += 2) {
                double e1 = Math.log(scores[r] + 1.0);
                double e2 = Math.log(scores[r + 1] + 1.0);
                double dBeta = (1.0 / temps[r]) - (1.0 / temps[r + 1]);
                double logAcc = (e2 - e1) * dBeta; // maximize energy
                if (logAcc >= 0.0 || rng.nextDouble() < Math.exp(logAcc)) {
                    byte[] tb = boards[r]; boards[r] = boards[r + 1]; boards[r + 1] = tb;
                    int tc = cols[r]; cols[r] = cols[r + 1]; cols[r + 1] = tc;
                    int ts = scores[r]; scores[r] = scores[r + 1]; scores[r + 1] = ts;
                    long tm = masks[r]; masks[r] = masks[r + 1]; masks[r + 1] = tm;
                }
            }

            // Periodically polish the coldest replica if it's strong
            if ((cycle & 63) == 0 && scores[0] >= Math.max(15, st.globalBestHits.get() - 35)) {
                byte[] copy = boards[0].clone();
                int pCol = cols[0];
                int polished = polish12(copy, w, n, pCol, step, c2p, st.totalEvals);
                if (polished > scores[0]) {
                    boards[0] = copy;
                    scores[0] = polished;
                    simWithMask(copy, w, n, pCol, step, p2c, maskBuf);
                    masks[0] = maskBuf[0];
                    st.submitCandidate(copy, pCol, polished, methodName + "+polish");
                }
            }
        }
        st.totalEvals.addAndGet(localEvals);
    }

    // Worker type C: Dedicated 1-opt/2-opt Polisher + Late Acceptance Hill Climbing (LAHC) + Crossover
    static void runPolishLahcWorker(SharedState st, int workerId) {
        FastRng rng = new FastRng(0xd1b54a32d192ed03L ^ (workerId * 0x94d049bb133111ebL) ^ System.nanoTime());
        int n = st.n, S = st.S, N = st.N;
        int[] step = st.step;
        int[] c2p = st.cellToPos;
        int[] p2c = st.posToCell;
        byte[] w = new byte[S * S];
        long[] maskBuf = new long[1];
        final byte[] vals = {0, 2, 3};
        String methodName = "LAHC-Polish-" + workerId;
        long localEvals = 0;

        while (!st.shouldStop()) {
            // Drain polish queue first
            Solution qSol = st.polishQueue.poll();
            if (qSol != null) {
                byte[] g = qSol.board.clone();
                int polished = polish12(g, w, n, qSol.col, step, c2p, st.totalEvals);
                if (polished > qSol.hits) {
                    st.submitCandidate(g, qSol.col, polished, "Polish2Opt");
                }
                continue;
            }

            // Otherwise run LAHC (Late Acceptance Hill Climbing), optionally crossing over two elites
            byte[] g;
            int col;
            Solution e1 = st.pickRandomElite(rng);
            Solution e2 = st.pickRandomElite(rng);
            if (e1 != null && e2 != null && rng.nextDouble() < 0.55) {
                g = makePaddedBoard(n);
                col = (rng.nextDouble() < 0.5) ? e1.col : e2.col;
                // Row-band or quadrant crossover
                boolean horiz = rng.nextDouble() < 0.5;
                int cut = 1 + rng.nextInt(n - 1);
                for (int r = 0; r < n; r++) {
                    for (int c = 0; c < n; c++) {
                        int p = (r + 1) * S + (c + 1);
                        boolean fromFirst = horiz ? (r < cut) : (c < cut);
                        g[p] = fromFirst ? e1.board[p] : e2.board[p];
                    }
                }
                // Light mutation
                int muts = 2 + rng.nextInt(5);
                for (int m = 0; m < muts; m++) g[c2p[rng.nextInt(N)]] = vals[rng.nextInt(3)];
            } else {
                g = randomBoard(rng, n, c2p);
                col = rng.nextInt((n + 1) / 2);
            }

            int L = 2000;
            int[] hist = new int[L];
            int cur = simWithMask(g, w, n, col, step, p2c, maskBuf);
            long mask = maskBuf[0];
            Arrays.fill(hist, cur);
            int runBest = cur;
            byte[] runBestBoard = g.clone();
            int runBestCol = col;
            localEvals++;

            int[] undoPos = new int[3];
            byte[] undoVal = new byte[3];

            for (int s = 0; s < 120_000; s++) {
                if ((s & 4095) == 0) {
                    st.totalEvals.addAndGet(localEvals);
                    localEvals = 0;
                    if (st.shouldStop() || !st.polishQueue.isEmpty()) break;
                }
                int nUndo = 0;
                int newCol = col;
                if (rng.nextDouble() < 0.015) {
                    newCol = rng.nextInt(n);
                } else {
                    int k = (rng.nextDouble() < 0.65) ? 1 : 2;
                    boolean pref = rng.nextDouble() < 0.7;
                    for (int j = 0; j < k; j++) {
                        int idx = pickMutCell(rng, N, mask, pref && j == 0);
                        int p = c2p[idx];
                        byte orig = g[p];
                        byte nv = vals[rng.nextInt(3)];
                        if (nv == orig) nv = vals[(orig == 0 ? 1 : (orig == 2 ? 2 : 0))];
                        undoPos[nUndo] = p;
                        undoVal[nUndo] = orig;
                        nUndo++;
                        g[p] = nv;
                    }
                }
                int v = fastSim(g, w, n, S + 1 + newCol, 0, step);
                localEvals++;
                int hIdx = s % L;
                if (v >= cur || v >= hist[hIdx]) {
                    cur = v;
                    col = newCol;
                    if (v > runBest) {
                        runBest = v;
                        System.arraycopy(g, 0, runBestBoard, 0, g.length);
                        runBestCol = col;
                        simWithMask(g, w, n, col, step, p2c, maskBuf);
                        mask = maskBuf[0];
                        localEvals++;
                        if (v >= Math.max(15, st.globalBestHits.get() - 12)) {
                            st.submitCandidate(runBestBoard, runBestCol, runBest, methodName);
                        }
                    } else if ((s & 15) == 0) {
                        simWithMask(g, w, n, col, step, p2c, maskBuf);
                        mask = maskBuf[0];
                        localEvals++;
                    }
                } else {
                    for (int j = nUndo - 1; j >= 0; j--) g[undoPos[j]] = undoVal[j];
                }
                if (cur > hist[hIdx]) hist[hIdx] = cur;
            }
            if (!st.shouldStop() && runBest >= Math.max(15, st.globalBestHits.get() - 35)) {
                int polished = polish12(runBestBoard, w, n, runBestCol, step, c2p, st.totalEvals);
                if (polished > runBest) runBest = polished;
                st.submitCandidate(runBestBoard, runBestCol, runBest, methodName + "+polish");
            }
        }
        st.totalEvals.addAndGet(localEvals);
    }

    static Solution runSearch(int n, double seconds, int threads, int targetStop, Path outDir, double reportIntervalSec) throws Exception {
        SharedState st = new SharedState(n, seconds, targetStop, outDir);
        List<Thread> workers = new ArrayList<>();
        for (int i = 0; i < threads; i++) {
            final int id = i;
            Runnable task;
            if (threads == 1) {
                task = () -> runSaWorker(st, id, true);
            } else if (id == threads - 1) {
                task = () -> runPolishLahcWorker(st, id);
            } else if (id >= threads - 3 && threads >= 4) {
                task = () -> runPtWorker(st, id);
            } else if (id % 2 == 0) {
                task = () -> runSaWorker(st, id, true);
            } else {
                task = () -> runSaWorker(st, id, false);
            }
            Thread t = new Thread(task, "worker-" + id);
            t.setPriority(Thread.MIN_PRIORITY);
            t.start();
            workers.add(t);
        }

        double nextReport = reportIntervalSec;
        while (!st.shouldStop()) {
            Thread.sleep(250);
            double el = st.elapsedSec();
            if (reportIntervalSec > 0 && el >= nextReport) {
                long ev = st.totalEvals.get();
                double rate = ev / Math.max(el, 1e-6);
                int top3_0 = 0, top3_1 = 0, top3_2 = 0;
                synchronized (st.lock) {
                    if (st.elites.size() > 0) top3_0 = st.elites.get(0).hits;
                    if (st.elites.size() > 1) top3_1 = st.elites.get(1).hits;
                    if (st.elites.size() > 2) top3_2 = st.elites.get(2).hits;
                }
                System.out.printf("[STATUS n=%d] t=%.0fs/%.0fs | best=%d (top3: %d,%d,%d) | evals=%,d (%.2fM/s)%n",
                        n, el, seconds, st.globalBestHits.get(), top3_0, top3_1, top3_2, ev, rate / 1e6);
                System.out.flush();
                nextReport += reportIntervalSec;
            }
        }

        st.stopFlag.set(true);
        for (Thread t : workers) t.join();

        double el = st.elapsedSec();
        long ev = st.totalEvals.get();
        System.out.printf("[DONE n=%d] best=%d | elapsed=%.2fs | total_evals=%,d (%.2fM evals/s)%n",
                n, st.globalBestHits.get(), el, ev, (ev / Math.max(el, 1e-6)) / 1e6);
        if (st.globalBest != null) {
            System.out.printf("  Best board (col=%d, method=%s, found at %.1fs):%n%s",
                    st.globalBest.col, st.globalBest.method, st.globalBest.secFound,
                    formatBoard(st.globalBest.board, n, st.globalBest.col));
            if (outDir != null) {
                StringBuilder sb = new StringBuilder();
                sb.append(String.format("Summary: n=%d, elapsed=%.2fs, total_evals=%d, rate=%.2fM/s%n%n",
                        n, el, ev, (ev / Math.max(el, 1e-6)) / 1e6));
                int k = Math.min(10, st.elites.size());
                for (int i = 0; i < k; i++) {
                    Solution s = st.elites.get(i);
                    sb.append(String.format("#%d: hits=%d col=%d t=%.1fs evals=%d method=%s%n%s%n",
                            i + 1, s.hits, s.col, s.secFound, s.evalFound, s.method,
                            formatBoard(s.board, n, s.col)));
                }
                Files.writeString(outDir.resolve("top_elites_" + n + "x" + n + ".txt"), sb.toString(), StandardCharsets.UTF_8);
            }
        }
        System.out.flush();
        return st.globalBest;
    }

    public static void main(String[] args) throws Exception {
        verifyKnownBoards();

        String mode = (args.length > 0) ? args[0] : "bench";
        if (mode.equals("bench")) {
            checkPublished428Neighborhood();
            System.out.println("\n=== Quick benchmark on n=4, 5, 6 (8 threads, low priority) ===");
            runSearch(4, 5.0, 8, 49, null, 0);
            runSearch(5, 10.0, 8, 120, null, 0);
            runSearch(6, 30.0, 8, 233, null, 10.0);
        } else if (mode.equals("search")) {
            int n = Integer.parseInt(args[1]);
            double seconds = Double.parseDouble(args[2]);
            int threads = (args.length > 3) ? Integer.parseInt(args[3]) : 8;
            Path outDir = (args.length > 4) ? Paths.get(args[4]) : Paths.get("results");
            int targetStop = (args.length > 5) ? Integer.parseInt(args[5]) : 0;
            System.out.printf("=== Starting from-scratch plain search: n=%d, duration=%.0fs, threads=%d, out=%s ===%n",
                    n, seconds, threads, outDir.toAbsolutePath());
            runSearch(n, seconds, threads, targetStop, outDir, 60.0);
        } else {
            System.err.println("Usage: LaserSearch bench | LaserSearch search <n> <seconds> [threads] [outDir] [targetStop]");
        }
    }
}
