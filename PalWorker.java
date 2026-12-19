import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.atomic.*;

/**
 * High-speed Up-Down Time-Reversal Palindrome worker for ANY n (odd or even!).
 *
 * Works directly in half-board G_mid space (only H = (n+1)/2 rows = H*n cells!):
 *   - For odd n:  middle row ax = n/2 has (ax, c_mid) = EMPTY (0); forward half starts at (ax+1, c_mid) going Down.
 *   - For even n: symmetry line is between row n/2-1 and row n/2; forward half starts at (n/2, c_mid) going Down.
 *   - Every row r pairs with row (n-1-r) with the SAME mirror type in G_mid!
 *   - Total bounces of the full palindromic board = 2 * halfHits!
 *   - Reconstructs the exact full initial n x n board by tracing the backward half, and verifies with LaserSearch.refSim!
 *
 * Modes:
 *   seed  <n> <count> <sa_steps> <threads> <out_tsv>
 *   boost <n> <in_tsv> <out_tsv> <sa_steps> <threads>
 */
public class PalWorker {

    static final byte EMPTY = 0, WALL = 1, BACK = 2, FWD = 3;
    static final byte[] VALS = {EMPTY, BACK, FWD};

    // Expand half-board (H*n bytes in {0,2,3}) into full padded (n+2)x(n+2) G_mid
    static void expandHalfToMid(byte[] half, byte[] fullMid, int n, int cMid) {
        int S = n + 2;
        int H = (n + 1) / 2;
        Arrays.fill(fullMid, WALL);
        for (int r = 0; r < H; r++) {
            int r2 = n - 1 - r;
            for (int c = 0; c < n; c++) {
                byte v = half[r * n + c];
                fullMid[(r + 1) * S + (c + 1)] = v;
                fullMid[(r2 + 1) * S + (c + 1)] = v;
            }
        }
        if ((n & 1) == 1) {
            int ax = n / 2;
            fullMid[(ax + 1) * S + (cMid + 1)] = EMPTY;
        }
    }

    // Fast half-path simulation from the UD symmetry axis going Down (dir=0)
    static int simHalf(byte[] half, byte[] fullMid, int n, int cMid, int[] step) {
        expandHalfToMid(half, fullMid, n, cMid);
        int S = n + 2;
        int startR = ((n & 1) == 1) ? (n / 2 + 1) : (n / 2);
        int pos = (startR + 1) * S + (cMid + 1);
        int dir = 0; // Down
        int hits = 0;
        while (true) {
            int v = fullMid[pos];
            if (v >= 2) {
                dir ^= v;
                fullMid[pos] = (byte) (v ^ 1);
                hits++;
            } else if (v == WALL) {
                return hits;
            }
            pos += step[dir];
        }
    }

    // Reconstruct the exact initial full n x n board from G_mid by tracing the backward half (going Up from axis)
    static LaserSearch.Solution reconstructFull(byte[] half, int n, int cMid, int[] step) {
        int S = n + 2;
        byte[] g = new byte[S * S];
        expandHalfToMid(half, g, n, cMid);
        int startR = ((n & 1) == 1) ? (n / 2 - 1) : (n / 2 - 1);
        int pos = (startR + 1) * S + (cMid + 1);
        int dir = 1; // Up (-S)
        while (true) {
            int v = g[pos];
            if (v == WALL) break;
            if (v >= 2) {
                // Backward step: un-flip FIRST (v -> v^1), then reflect with un-flipped mirror
                int prevV = v ^ 1;
                g[pos] = (byte) prevV;
                dir ^= prevV;
            }
            pos += step[dir];
        }
        // Canonicalize to standard top-entry OEIS orientation & verify!
        LaserSearch.Solution canon = LaserSearch.bestOrientation(g, n, step, 0, 0.0, "PalUD");
        int ref = LaserSearch.refSim(LaserSearch.toStrings(canon.board, n), canon.col);
        if (ref != canon.hits) {
            throw new AssertionError("PalWorker ref mismatch: fast=" + canon.hits + " ref=" + ref);
        }
        return canon;
    }

    // Exact 1-opt + 2-opt polish in half-board G_mid space!
    static int polishHalf12(byte[] half, byte[] fullMid, int n, int cMid, int[] step, AtomicLong evals) {
        int H = (n + 1) / 2;
        int M = H * n;
        int ax = n / 2;
        int fixedIdx = ((n & 1) == 1) ? (ax * n + cMid) : -1;
        if (fixedIdx >= 0) half[fixedIdx] = EMPTY;

        int best = simHalf(half, fullMid, n, cMid, step);
        evals.incrementAndGet();

        boolean improved = true;
        while (improved) {
            improved = false;
            int bestI = -1;
            byte bestV = 0;
            for (int i = 0; i < M; i++) {
                if (i == fixedIdx) continue;
                byte orig = half[i];
                for (byte nv : VALS) {
                    if (nv == orig) continue;
                    half[i] = nv;
                    int h = simHalf(half, fullMid, n, cMid, step);
                    evals.incrementAndGet();
                    if (h > best) { best = h; bestI = i; bestV = nv; }
                }
                half[i] = orig;
            }
            if (bestI >= 0) {
                half[bestI] = bestV;
                improved = true;
                continue;
            }
            int bestA = -1, bestB = -1;
            byte bestVa = 0, bestVb = 0;
            for (int a = 0; a < M; a++) {
                if (a == fixedIdx) continue;
                byte oa = half[a];
                for (byte va : VALS) {
                    if (va == oa) continue;
                    half[a] = va;
                    for (int b = a + 1; b < M; b++) {
                        if (b == fixedIdx) continue;
                        byte ob = half[b];
                        for (byte vb : VALS) {
                            if (vb == ob) continue;
                            half[b] = vb;
                            int h = simHalf(half, fullMid, n, cMid, step);
                            evals.incrementAndGet();
                            if (h > best) {
                                best = h; bestA = a; bestB = b; bestVa = va; bestVb = vb;
                            }
                        }
                        half[b] = ob;
                    }
                }
                half[a] = oa;
            }
            if (bestA >= 0) {
                half[bestA] = bestVa;
                half[bestB] = bestVb;
                improved = true;
            }
        }
        return best;
    }

    static int boostHalf(byte[] half, int n, int cMid, int saSteps, LaserSearch.FastRng rng, int[] step, AtomicLong evals) {
        int S = n + 2;
        int H = (n + 1) / 2;
        int M = H * n;
        int fixedIdx = ((n & 1) == 1) ? ((n / 2) * n + cMid) : -1;
        if (fixedIdx >= 0) half[fixedIdx] = EMPTY;

        byte[] fullMid = new byte[S * S];
        int best = polishHalf12(half, fullMid, n, cMid, step, evals);
        byte[] bestHalf = half.clone();

        if (saSteps > 0) {
            int cur = best;
            double T0 = 0.16, T1 = 0.008;
            double decay = Math.pow(T1 / T0, 1.0 / saSteps);
            double T = T0;
            int[] undoI = new int[3];
            byte[] undoV = new byte[3];
            long locEv = 0;

            for (int s = 0; s < saSteps; s++) {
                T *= decay;
                int k = (rng.nextDouble() < 0.72) ? 1 : 2;
                int nu = 0;
                for (int j = 0; j < k; j++) {
                    int idx = rng.nextInt(M);
                    if (idx == fixedIdx) continue;
                    byte orig = half[idx];
                    byte nv = VALS[rng.nextInt(3)];
                    if (nv == orig) nv = VALS[(orig == 0 ? 1 : (orig == 2 ? 2 : 0))];
                    undoI[nu] = idx;
                    undoV[nu] = orig;
                    nu++;
                    half[idx] = nv;
                }
                if (nu == 0) continue;
                int h = simHalf(half, fullMid, n, cMid, step);
                locEv++;
                if (h >= cur || rng.nextDouble() < Math.exp((Math.log(h + 1.0) - Math.log(cur + 1.0)) / T)) {
                    cur = h;
                    if (h > best) {
                        best = h;
                        System.arraycopy(half, 0, bestHalf, 0, M);
                    }
                } else {
                    for (int j = nu - 1; j >= 0; j--) half[undoI[j]] = undoV[j];
                }
            }
            evals.addAndGet(locEv);
            System.arraycopy(bestHalf, 0, half, 0, M);
            int p = polishHalf12(half, fullMid, n, cMid, step, evals);
            if (p > best) best = p;
        }
        return best;
    }

    static String halfToStr(byte[] half) {
        StringBuilder sb = new StringBuilder(half.length);
        for (byte b : half) sb.append(b == BACK ? '\\' : (b == FWD ? '/' : '.'));
        return sb.toString();
    }

    static byte[] strToHalf(String s) {
        byte[] half = new byte[s.length()];
        for (int i = 0; i < s.length(); i++) {
            char ch = s.charAt(i);
            half[i] = (ch == '\\') ? BACK : (ch == '/' ? FWD : EMPTY);
        }
        return half;
    }

    public static void main(String[] args) throws Exception {
        String mode = args[0];
        int n = Integer.parseInt(args[1]);
        int S = n + 2, H = (n + 1) / 2, M = H * n;
        int[] step = {S, -S, 1, -1};

        if (mode.equals("seed")) {
            int count = Integer.parseInt(args[2]);
            int saSteps = Integer.parseInt(args[3]);
            int threads = Integer.parseInt(args[4]);
            Path outPath = Paths.get(args[5]);
            String[] out = new String[count];
            AtomicInteger next = new AtomicInteger(0);
            AtomicLong totalEv = new AtomicLong(0);
            long t0 = System.nanoTime();

            List<Thread> workers = new ArrayList<>();
            for (int t = 0; t < threads; t++) {
                final int tid = t;
                Thread th = new Thread(() -> {
                    LaserSearch.FastRng rng = new LaserSearch.FastRng(System.nanoTime() ^ (tid * 0x9e3779b97f4a7c15L));
                    while (true) {
                        int i = next.getAndIncrement();
                        if (i >= count) break;
                        int cMid = rng.nextInt((n + 1) / 2);
                        byte[] half = new byte[M];
                        double emptyP = rng.nextDouble() * 0.55;
                        for (int j = 0; j < M; j++) {
                            double u = rng.nextDouble();
                            half[j] = (u < emptyP) ? EMPTY : (u < emptyP + (1 - emptyP) * 0.5 ? BACK : FWD);
                        }
                        AtomicLong ev = new AtomicLong(0);
                        int halfHits = boostHalf(half, n, cMid, saSteps, rng, step, ev);
                        LaserSearch.Solution full = reconstructFull(half, n, cMid, step);
                        totalEv.addAndGet(ev.get());
                        // Format: fullHits \t cMid \t halfStr \t fullCol \t fullStr \t evals
                        out[i] = full.hits + "\t" + cMid + "\t" + halfToStr(half) + "\t" + full.col + "\t" + LaserPoolWorker.toFlat(full.board, n) + "\t" + ev.get();
                    }
                });
                th.setPriority(Thread.MIN_PRIORITY);
                th.start();
                workers.add(th);
            }
            for (Thread th : workers) th.join();
            if (outPath.getParent() != null) Files.createDirectories(outPath.getParent());
            Files.write(outPath, Arrays.asList(out), StandardCharsets.UTF_8);
            double sec = (System.nanoTime() - t0) / 1e9;
            System.out.printf("[PAL-SEED n=%d] %d half-boards in %.2fs | evals=%,d%n", n, count, sec, totalEv.get());

        } else if (mode.equals("boost")) {
            Path inPath = Paths.get(args[2]);
            Path outPath = Paths.get(args[3]);
            int saSteps = Integer.parseInt(args[4]);
            int threads = Integer.parseInt(args[5]);
            List<String> lines = Files.readAllLines(inPath, StandardCharsets.UTF_8);
            List<int[]> cMids = new ArrayList<>();
            List<String> halfStrs = new ArrayList<>();
            for (String ln : lines) {
                String[] p = ln.trim().split("\t");
                if (p.length >= 2 && p[1].length() == M) {
                    cMids.add(new int[]{Integer.parseInt(p[0])});
                    halfStrs.add(p[1]);
                }
            }
            int count = halfStrs.size();
            String[] out = new String[count];
            AtomicInteger next = new AtomicInteger(0);
            AtomicLong totalEv = new AtomicLong(0);
            long t0 = System.nanoTime();

            List<Thread> workers = new ArrayList<>();
            for (int t = 0; t < threads; t++) {
                final int tid = t;
                Thread th = new Thread(() -> {
                    LaserSearch.FastRng rng = new LaserSearch.FastRng(System.nanoTime() ^ (tid * 0xbf58476d1ce4e5b9L));
                    byte[] scratch = new byte[S * S];
                    while (true) {
                        int i = next.getAndIncrement();
                        if (i >= count) break;
                        int cMid = cMids.get(i)[0];
                        byte[] half = strToHalf(halfStrs.get(i));
                        int rawFull = 2 * simHalf(half, scratch, n, cMid, step);
                        AtomicLong ev = new AtomicLong(1);
                        boostHalf(half, n, cMid, saSteps, rng, step, ev);
                        LaserSearch.Solution full = reconstructFull(half, n, cMid, step);
                        totalEv.addAndGet(ev.get());
                        out[i] = rawFull + "\t" + full.hits + "\t" + cMid + "\t" + halfToStr(half) + "\t" + full.col + "\t" + LaserPoolWorker.toFlat(full.board, n) + "\t" + ev.get();
                    }
                });
                th.setPriority(Thread.MIN_PRIORITY);
                th.start();
                workers.add(th);
            }
            for (Thread th : workers) th.join();
            if (outPath.getParent() != null) Files.createDirectories(outPath.getParent());
            Files.write(outPath, Arrays.asList(out), StandardCharsets.UTF_8);
            double sec = (System.nanoTime() - t0) / 1e9;
            System.out.printf("[PAL-BOOST n=%d] %d half-boards in %.2fs | evals=%,d%n", n, count, sec, totalEv.get());
        }
    }
}
