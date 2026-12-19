import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;

/**
 * Exhaustive Diagonal-Symmetry Time-Reversal Palindrome search for OEIS A350155.
 *
 * Symmetry D(r, c) = (c, r) combined with time-reversal tau:
 *   - Spatial D preserves '\' (1) and '/' (2); time-reversal tau swaps 1 <-> 2.
 *   - Therefore at the halfway moment G_mid (right after the midpoint bounce at (k, k)):
 *       * Off-diagonal pairs satisfy G_mid[c, r] = opp(G_mid[r, c])  (0->0, 1->2, 2->1).
 *       * All other diagonal cells (j, j) (j != k) are empty (0).
 *       * Midpoint cell (k, k) just bounced Right->Up on '/' (2 -> becomes '\' = 1),
 *         so forward half starts at (k-1, k) going Up (-1, 0) with G_mid[k, k] = 1,
 *         giving total bounces = 2*h + 1 (ODD total bounces!).
 *   - Every candidate board is independently verified with LaserSearch.refSim!
 */
public class PalDiag {
    static final int[] DR = {1, 0, -1, 0}; // 0=Down, 1=Right, 2=Up, 3=Left
    static final int[] DC = {0, 1, 0, -1};
    static final int[][] RF = new int[4][3];

    static int refl(int d, int m) {
        int dr = DR[d], dc = DC[d];
        int nr = (m == 1) ? dc : -dc;
        int nc = (m == 1) ? dr : -dr;
        for (int k = 0; k < 4; k++) if (DR[k] == nr && DC[k] == nc) return k;
        return -1;
    }

    static int opp(int s) {
        return s == 0 ? 0 : (3 - s);
    }

    // Reconstruct the full initial board from G_mid + midpoint (k, k) by simulating backward half
    static String[] reconstructAndVerify(int n, int[] gMid, int k, int[] outCol, int[] outHits) {
        // Before midpoint bounce, (k, k) had '/' (2) and beam was entering from Left (moving Right, d=1)
        // So running backward from (k, k-1) going Left (d=3) with (k, k) set to 2 traces back to the entrance!
        int[] g = new int[n * n];
        for (int i = 0; i < n * n; i++) g[i] = Math.max(0, gMid[i]);
        g[k * n + k] = 2; // state before midpoint bounce

        int r = k, c = k - 1, d = 3; // moving Left (backward from entering (k,k) moving Right)
        int lastR = k, lastC = k, lastD = 3;
        while (r >= 0 && r < n && c >= 0 && c < n) {
            lastR = r; lastC = c; lastD = d;
            int p = r * n + c;
            int v = g[p];
            if (v > 0) {
                // Backward step: un-flip mirror FIRST (v -> 3-v), then reflect with un-flipped mirror
                int prevV = 3 - v;
                g[p] = prevV;
                d = RF[d][prevV];
            }
            r += DR[d];
            c += DC[d];
        }
        // Now g is the exact initial board! Entry is at (lastR, lastC) moving in direction (lastD ^ 2)
        int S = n + 2;
        byte[] padded = LaserSearch.makePaddedBoard(n);
        for (int i = 0; i < n; i++) {
            for (int j = 0; j < n; j++) {
                int v = g[i * n + j];
                padded[(i + 1) * S + (j + 1)] = (byte) (v == 1 ? 2 : (v == 2 ? 3 : 0));
            }
        }
        int[] step = {S, -S, 1, -1};
        LaserSearch.Solution canon = LaserSearch.bestOrientation(padded, n, step, 0, 0.0, "PalDiag");
        String[] rows = LaserSearch.toStrings(canon.board, n);
        int ref = LaserSearch.refSim(rows, canon.col);
        if (ref != canon.hits) throw new AssertionError("Mismatch!");
        outCol[0] = canon.col;
        outHits[0] = ref;
        return rows;
    }

    static final class Worker {
        final int n, k;
        final long deadline;
        long leaves = 0;
        int bestHalf = -1;
        int[] bestMid = null;
        boolean timedOut = false;

        Worker(int n, int k, long deadline) {
            this.n = n;
            this.k = k;
            this.deadline = deadline;
        }

        void dfs(int[] g, int[] mid, int r, int c, int d, int h) {
            while (true) {
                if (r < 0 || r >= n || c < 0 || c >= n) {
                    leaves++;
                    if (h > bestHalf) {
                        bestHalf = h;
                        bestMid = mid.clone();
                    }
                    return;
                }
                int p = r * n + c;
                int v = g[p];
                if (v < 0) {
                    if ((leaves & 0xFFFFFL) == 0 && System.currentTimeMillis() > deadline) {
                        timedOut = true;
                        return;
                    }
                    int q = c * n + r; // diagonal partner (c, r)
                    for (int s = 0; s < 3; s++) {
                        int[] g2 = g.clone();
                        int[] m2 = mid.clone();
                        g2[p] = s;
                        g2[q] = opp(s);
                        m2[p] = s;
                        m2[q] = opp(s);
                        dfs(g2, m2, r, c, d, h);
                        if (timedOut) return;
                    }
                    return;
                }
                if (v > 0) {
                    d = RF[d][v];
                    g[p] = 3 - v;
                    h++;
                }
                r += DR[d];
                c += DC[d];
            }
        }
    }

    public static void main(String[] args) throws Exception {
        for (int d = 0; d < 4; d++) {
            RF[d][1] = refl(d, 1);
            RF[d][2] = refl(d, 2);
        }
        int n = (args.length > 0) ? Integer.parseInt(args[0]) : 7;
        long secs = (args.length > 1) ? Long.parseLong(args[1]) : 120;
        int threads = (args.length > 2) ? Integer.parseInt(args[2]) : 7;

        long t0 = System.currentTimeMillis();
        long deadline = t0 + secs * 1000L;
        ExecutorService ex = Executors.newFixedThreadPool(threads);
        List<Future<Worker>> futs = new ArrayList<>();

        // Test every midpoint (k, k) on the main diagonal (k = 0..n-1)
        for (int k = 0; k < n; k++) {
            final int kk = k;
            futs.add(ex.submit(() -> {
                Worker w = new Worker(n, kk, deadline);
                int[] g = new int[n * n];
                Arrays.fill(g, -1);
                for (int j = 0; j < n; j++) g[j * n + j] = 0; // diagonal cells empty except midpoint
                g[kk * n + kk] = 1; // midpoint mirror just flipped '/' -> '\'
                // Forward half starts moving Up (-1, 0) from (kk, kk)
                w.dfs(g, g.clone(), kk - 1, kk, 2, 0);
                return w;
            }));
        }

        long totalLeaves = 0;
        boolean anyTimeout = false;
        int globalBest = 0;
        int bestCol = 0;
        String[] bestRows = null;

        for (Future<Worker> f : futs) {
            Worker w = f.get();
            totalLeaves += w.leaves;
            anyTimeout |= w.timedOut;
            if (w.bestMid != null) {
                int[] colOut = new int[1], hitsOut = new int[1];
                String[] rows = reconstructAndVerify(n, w.bestMid, w.k, colOut, hitsOut);
                System.out.printf("  k=%d: half=%d -> verified total=%d hits (leaves=%,d, timeout=%s)%n",
                        w.k, w.bestHalf, hitsOut[0], w.leaves, w.timedOut);
                if (hitsOut[0] > globalBest) {
                    globalBest = hitsOut[0];
                    bestCol = colOut[0];
                    bestRows = rows;
                }
            }
        }
        ex.shutdown();
        double elapsed = (System.currentTimeMillis() - t0) / 1000.0;
        System.out.printf("[DONE PalDiag n=%d] best=%d hits | leaves=%,d | elapsed=%.2fs | timedOut=%s%n",
                n, globalBest, totalLeaves, elapsed, anyTimeout);
        if (bestRows != null) {
            System.out.println(" ".repeat(bestCol) + "V");
            for (String row : bestRows) System.out.println(row);
        }
    }
}
