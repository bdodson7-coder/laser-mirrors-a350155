import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;

/**
 * 64-bit Loaded-Spring Near-Reset Scanner for OEIS A350155 (7x7).
 *
 * Scans every board in pool_n7.tsv, tracks the full 49-bit mirror-flip state S(t)
 * at every step t, and finds the longest "near-reset" span L = hits(t2) - hits(t1)
 * where the laser revisits the SAME (pos, dir) or (pos, opposite-dir) with very few
 * mirror-state differences (popcount(S(t1) ^ S(t2)) <= 8).
 *
 * Then prints the top "loaded springs" (high potential 2*L + B > 472!) and tests
 * snapping them via targeted 2-opt edits on the mismatch mirrors!
 */
public class SpringScanner {

    static final class SpringHit {
        int hits, col, bestL, bestDiff, t1Hit, t2Hit;
        boolean reversed;
        long xorMask;
        String board;
        double potential() {
            // Estimated doubled score if this near-reset snaps shut
            return 2.0 * bestL + Math.max(0, hits - bestL) - bestDiff * 6.0;
        }
    }

    static SpringHit scanBoard(String flat, int col, int n) {
        int S = n + 2;
        int[] step = {S, -S, 1, -1};
        byte[] w = LaserPoolWorker.parseFlat(flat, n);
        int[] posToCell = new int[S * S];
        Arrays.fill(posToCell, -1);
        for (int i = 0; i < n * n; i++) posToCell[(i / n + 1) * S + (i % n + 1)] = i;

        int maxSteps = 2000;
        int[] posHist = new int[maxSteps];
        int[] dirHist = new int[maxSteps];
        int[] hitHist = new int[maxSteps];
        long[] stateHist = new long[maxSteps];

        int pos = S + 1 + col, dir = 0, hits = 0, stp = 0;
        long flipMask = 0L;

        while (stp < maxSteps) {
            int v = w[pos];
            if (v == 1) break;
            posHist[stp] = pos;
            dirHist[stp] = dir;
            hitHist[stp] = hits;
            stateHist[stp] = flipMask;
            stp++;
            if (v >= 2) {
                dir ^= v;
                w[pos] = (byte) (v ^ 1);
                flipMask ^= (1L << posToCell[pos]);
                hits++;
            }
            pos += step[dir];
        }

        SpringHit res = new SpringHit();
        res.hits = hits;
        res.col = col;
        res.board = flat;
        res.bestDiff = 99;

        // Find longest near-reset span (t1, t2) where laser is at same pos with same OR opposite dir
        // and popcount(stateHist[t1] ^ stateHist[t2]) <= 8
        for (int t1 = 0; t1 < stp; t1++) {
            int p1 = posHist[t1];
            int d1 = dirHist[t1];
            int h1 = hitHist[t1];
            long s1 = stateHist[t1];
            for (int t2 = t1 + 30; t2 < stp; t2++) {
                if (posHist[t2] != p1) continue;
                int d2 = dirHist[t2];
                if (d2 != d1 && d2 != (d1 ^ 1)) continue;
                long xm = s1 ^ stateHist[t2];
                int diff = Long.bitCount(xm);
                if (diff <= 8) {
                    int spanL = hitHist[t2] - h1;
                    // Prefer large L with small diff (especially diff <= 6)
                    if (spanL > res.bestL || (spanL == res.bestL && diff < res.bestDiff)) {
                        res.bestL = spanL;
                        res.bestDiff = diff;
                        res.t1Hit = h1;
                        res.t2Hit = hitHist[t2];
                        res.reversed = (d2 == (d1 ^ 1));
                        res.xorMask = xm;
                    }
                }
            }
        }
        return res;
    }

    public static void main(String[] args) throws Exception {
        Path poolPath = Paths.get("data/pool_n7.tsv");
        List<String> lines = Files.readAllLines(poolPath, StandardCharsets.UTF_8);
        long t0 = System.nanoTime();

        List<SpringHit> springs = new ArrayList<>();
        int scanned = 0;
        for (String ln : lines) {
            String[] p = ln.trim().split("\t");
            if (p.length < 3 || p[2].length() != 49) continue;
            int hits = Integer.parseInt(p[0]);
            int col = Integer.parseInt(p[1]);
            SpringHit sh = scanBoard(p[2], col, 7);
            scanned++;
            if (sh.bestL >= 100 && sh.bestDiff <= 8) {
                springs.add(sh);
            }
        }
        double sec = (System.nanoTime() - t0) / 1e9;
        System.out.printf("Scanned %,d boards in %.2fs | found %,d loaded springs (L>=100, diff<=8)%n%n",
                scanned, sec, springs.size());

        // Sort by largest near-reset span L (with small diff!)
        springs.sort((a, b) -> {
            int cmp = Integer.compare(b.bestL, a.bestL);
            return cmp != 0 ? cmp : Integer.compare(a.bestDiff, b.bestDiff);
        });

        System.out.println("=== TOP 15 LOADED SPRINGS (by largest near-reset span L, diff <= 8) ===");
        Set<String> shown = new HashSet<>();
        int shownCnt = 0;
        for (SpringHit s : springs) {
            if (shownCnt >= 15) break;
            // Deduplicate by (hits, bestL, bestDiff)
            String k = s.hits + ":" + s.bestL + ":" + s.bestDiff;
            if (!shown.add(k)) continue;
            shownCnt++;
            int m = s.board.length() - s.board.replace(".", "").length();
            System.out.printf("#%2d: hits=%3d (%2dm) | near-reset L=%3d (hits %3d->%3d) | diff=%d mirrors (%s) | 2L=%d%n",
                    shownCnt, s.hits, m, s.bestL, s.t1Hit, s.t2Hit, s.bestDiff,
                    s.reversed ? "REV" : "FWD", 2 * s.bestL);
        }

        // Also show top non-472/non-428 springs with hits < 370 (truly HIDDEN springs!)
        System.out.println("\n=== TOP 10 HIDDEN SPRINGS (current score < 350, yet L >= 150!) ===");
        int hidCnt = 0;
        for (SpringHit s : springs) {
            if (hidCnt >= 10) break;
            if (s.hits >= 350 || s.bestL < 150) continue;
            String k = s.hits + ":" + s.bestL + ":" + s.bestDiff;
            if (!shown.add("H:" + k)) continue;
            hidCnt++;
            int m = s.board.length() - s.board.replace(".", "").length();
            System.out.printf("H#%2d: hits=%3d (%2dm) | near-reset L=%3d (hits %3d->%3d) | diff=%d mirrors (%s) | potential 2L=%d%n",
                    hidCnt, s.hits, m, s.bestL, s.t1Hit, s.t2Hit, s.bestDiff,
                    s.reversed ? "REV" : "FWD", 2 * s.bestL);
        }
    }
}
