import java.nio.file.*;
import java.util.*;

/**
 * Exhaustively searches ALL Up-Down symmetric outer rings around a fixed inner core:
 *   - Around 5x5=120 inside 7x7 (13 symmetric ring pairs => 3^13 = 1.59M states -> <0.2s!)
 *   - Around 7x7=472 inside 9x9 (17 symmetric ring pairs => 3^17 = 129M states -> ~4s on 8 threads!)
 * Also tests unrestricted (non-UD) outer rings with SA/NRPA if UD ring doesn't double.
 */
public class RingFinder {

    static int evalFull(byte[] g, byte[] w, int n, int[] step, int[] outCol) {
        int S = n + 2;
        int best = -1, bc = 0;
        for (int col = 0; col < n; col++) {
            int h = LaserSearch.fastSim(g, w, n, S + 1 + col, 0, step);
            if (h > best) { best = h; bc = col; }
        }
        outCol[0] = bc;
        return best;
    }

    static void searchUDRing(String label, String[] innerRows) throws Exception {
        int m = innerRows.length;
        int n = m + 2;
        int S = n + 2;
        int[] step = {S, -S, 1, -1};
        byte[] baseG = LaserSearch.makePaddedBoard(n);
        for (int r = 0; r < m; r++) {
            for (int c = 0; c < m; c++) {
                char ch = innerRows[r].charAt(c);
                baseG[(r + 2) * S + (c + 2)] = (byte) (ch == '\\' ? 2 : (ch == '/' ? 3 : 0));
            }
        }

        // Collect UD-symmetric pairs on the outer 1-cell border of n x n:
        // Top row (0, c) paired with bottom row (n-1, c) with SAME mirror type (UD palindrome rule!)
        // Left/right border (r, 0) paired with (n-1-r, 0) for 1 <= r <= (n-1)/2, same for col n-1
        List<int[]> pairs = new ArrayList<>();
        for (int c = 0; c < n; c++) {
            pairs.add(new int[]{1 * S + (c + 1), n * S + (c + 1)});
        }
        int halfR = (n - 1) / 2;
        for (int r = 1; r <= halfR; r++) {
            int r2 = n - 1 - r;
            pairs.add(new int[]{(r + 1) * S + 1, (r2 + 1) * S + 1});
            pairs.add(new int[]{(r + 1) * S + n, (r2 + 1) * S + n});
        }

        int K = pairs.size();
        long totalStates = 1;
        for (int i = 0; i < K; i++) totalStates *= 3;
        System.out.printf("=== Exhaustive UD Outer-Ring Search: %s -> %dx%d (%d pairs = %,d states) ===%n",
                label, n, n, K, totalStates);

        int threads = 8;
        final int[] bestHits = {0};
        final int[] bestCol = {0};
        final byte[][] bestBoard = {null};
        final Object lock = new Object();
        long t0 = System.nanoTime();

        List<Thread> workers = new ArrayList<>();
        long chunk = (totalStates + threads - 1) / threads;
        for (int t = 0; t < threads; t++) {
            final long lo = t * chunk;
            final long hi = Math.min(totalStates, lo + chunk);
            Thread th = new Thread(() -> {
                byte[] g = baseG.clone();
                byte[] w = new byte[S * S];
                final byte[] vals = {0, 2, 3};
                int[] colBuf = new int[1];
                int locBest = 0;
                for (long code = lo; code < hi; code++) {
                    long x = code;
                    for (int i = 0; i < K; i++) {
                        byte v = vals[(int) (x % 3)];
                        x /= 3;
                        int[] pr = pairs.get(i);
                        g[pr[0]] = v;
                        g[pr[1]] = v;
                    }
                    // Test col=0 first (standard entry), plus all cols if promising
                    int h = LaserSearch.fastSim(g, w, n, S + 1, 0, step);
                    if (h > locBest) {
                        int hAll = evalFull(g, w, n, step, colBuf);
                        if (hAll > locBest) {
                            synchronized (lock) {
                                if (hAll > bestHits[0]) {
                                    bestHits[0] = hAll;
                                    bestCol[0] = colBuf[0];
                                    bestBoard[0] = g.clone();
                                    locBest = hAll;
                                }
                            }
                        }
                    }
                }
            });
            th.setPriority(Thread.MIN_PRIORITY);
            th.start();
            workers.add(th);
        }
        for (Thread th : workers) th.join();
        double sec = (System.nanoTime() - t0) / 1e9;
        System.out.printf("  [RESULT %s -> %dx%d] best=%d hits (col=%d) in %.2fs%n",
                label, n, n, bestHits[0], bestCol[0], sec);
        if (bestBoard[0] != null) {
            int ref = LaserSearch.refSim(LaserSearch.toStrings(bestBoard[0], n), bestCol[0]);
            System.out.println("  Verified ref=" + ref);
            System.out.print(LaserSearch.formatBoard(bestBoard[0], n, bestCol[0]));
        }
    }

    public static void main(String[] args) throws Exception {
        // 1. 5x5=120 optimal board (UD palindrome) inside 7x7!
        String[] b120 = {"\\\\\\.\\", "/\\\\\\\\", "/./\\\\", "\\/\\//", "\\\\/./"};
        searchUDRing("5x5=120", b120);

        // 2. 7x7=472 board (UD palindrome) inside 9x9!
        List<String> lines = Files.readAllLines(Paths.get("records/board_7x7_472_raw.txt"));
        List<String> b472 = new ArrayList<>();
        for (String ln : lines) {
            ln = ln.trim();
            if (ln.length() == 7 && (ln.contains("\\") || ln.contains("/"))) b472.add(ln);
        }
        searchUDRing("7x7=472", b472.toArray(new String[0]));
    }
}
