import java.nio.file.*;
import java.util.*;

/**
 * Soundness audits for dumped Round-3 tables (any price spec), using Astra's own bound code
 * (Gale/Hollow, min over both tilings = what the GPU computes) on the injected tables.
 *
 *   java -Xmx3g -cp "build/astra;build/dump" Audit witness TABLEDIR
 *       Walks the known 7x7 472-hit board (enters top of column 0, moving down) along its lazy-DFS
 *       path and checks  h + bound >= 472  at EVERY decision node, i.e. the board is never pruned.
 *
 *   java -Xmx3g -cp "build/astra;build/dump" Audit random TABLEDIR TRIALS SEED [MAXNODES]
 *       Random deep states (few unknown cells left); the subtree below each is enumerated exhaustively
 *       (no pruning) and at EVERY node of it the bound is compared with the true maximum of further hits.
 *       Any node with bound < true max is a soundness violation.
 */
class Audit {
    static final String[] BOARD472 = {
        "\\.\\/\\.\\",
        "//\\\\\\\\\\",
        ".//\\\\\\.",
        "/\\./.\\/",
        ".//\\//.",
        "\\\\\\////",
        "\\.\\//./"};

    static Gale gale; static Flow f; static int n;
    static long checks, viol, nodes, limit;
    static int minSlack = Integer.MAX_VALUE;
    static final class Budget extends RuntimeException { Budget() { super(null, null, false, false); } }

    // Walk from decision cell p (entered from side d) after setting it to v. Returns {p, d, hits};
    // g is modified in place; the beam stops at the next unknown cell (g==0) or outside (g<0).
    static int[] walk(int[] g, int p, int d, int v) {
        g[p] = v; int hits = 0;
        while (g[p] > 0) {
            int a = g[p]; d ^= f.shifts[a];
            if (a != 1) { g[p] ^= 1; hits++; }
            p += f.step[d]; d ^= 2;
        }
        return new int[]{p, d, hits};
    }

    /** Exhaustive max of further hits from decision state (g,p,d); checks the bound at every node. */
    static int brute(int[] g, int p, int d) {
        if (++nodes > limit) throw new Budget();
        int cap = gale.bound(g, p, d);
        int best = 0;
        for (int v = 1; v <= 3; v++) {
            int[] c = g.clone();
            int[] r = walk(c, p, d, v);
            int fut = r[2] + (c[r[0]] == 0 ? brute(c, r[0], r[1]) : 0);
            best = Math.max(best, fut);
        }
        checks++;
        if (cap < best) viol++;
        minSlack = Math.min(minSlack, cap - best);
        return best;
    }

    static int[] fresh() {
        int[] g = new int[f.grid.length];
        Arrays.fill(g, -1); for (int q : f.cells) g[q] = 0;
        return g;
    }

    public static void main(String[] args) throws Exception {
        String mode = args[0];
        n = 7;
        gale = PricedFrontier.hollowFrom(n, Paths.get(args[1]));
        f = gale.f;
        if (mode.equals("witness")) {
            int[] g = fresh(), cellOf = new int[g.length];
            Arrays.fill(cellOf, -1); for (int i = 0; i < n * n; i++) cellOf[f.cells[i]] = i;
            int p = f.cells[0], d = 0, h = 0, dec = 0, worst = Integer.MAX_VALUE, worstAt = -1, worstH = -1;
            while (g[p] == 0) {
                int cap = gale.bound(g, p, d);
                dec++;
                if (h + cap - 472 < worst) { worst = h + cap - 472; worstAt = dec; worstH = h; }
                int i = cellOf[p]; char ch = BOARD472[i / n].charAt(i % n);
                int[] r = walk(g, p, d, ch == '.' ? 1 : ch == '\\' ? 2 : 3);
                p = r[0]; d = r[1]; h += r[2];
            }
            System.out.printf(Locale.ROOT, "witness tables=%s final_hits=%d decisions=%d min(h+bound-472)=%d at decision %d (h=%d) %s%n",
                    args[1], h, dec, worst, worstAt, worstH, (h == 472 && worst >= 0) ? "OK: never pruned" : "FAIL");
            if (h != 472 || worst < 0) System.exit(1);
            return;
        }
        int trials = Integer.parseInt(args[2]);
        SplittableRandom rng = new SplittableRandom(Long.parseLong(args[3]));
        limit = args.length > 4 ? Long.parseLong(args[4]) : 2_000_000L;
        int done = 0, skipped = 0; long t0 = System.nanoTime();
        int[] cells = f.cells;
        for (int t = 0; t < trials; t++) {
            int[] g = fresh();
            int p = cells[rng.nextInt((n + 1) / 2)], d = 0;
            int target = 4 + rng.nextInt(12);        // stop when at most this many cells are still unknown
            boolean ok = true;
            for (;;) {
                int unknown = 0; for (int q : cells) if (g[q] == 0) unknown++;
                if (unknown <= target) break;
                int[] order = {1, 2, 3};
                for (int i = 2; i > 0; i--) { int j = rng.nextInt(i + 1); int x = order[i]; order[i] = order[j]; order[j] = x; }
                int[] next = null, ng = null;
                for (int v : order) {                // prefer a choice that keeps the beam on the board
                    int[] c = g.clone(); int[] r = walk(c, p, d, v);
                    if (c[r[0]] == 0) { next = r; ng = c; break; }
                }
                if (next == null) { ok = false; break; }
                g = ng; p = next[0]; d = next[1];
            }
            if (!ok) { skipped++; continue; }
            nodes = 0;
            try { brute(g, p, d); done++; } catch (Budget b) { skipped++; }
        }
        System.out.printf(Locale.ROOT, "random tables=%s trials=%d audited=%d skipped=%d nodes_checked=%d violations=%d min(bound-truemax)=%d sec=%.1f %s%n",
                args[1], trials, done, skipped, checks, viol, minSlack, (System.nanoTime() - t0) * 1e-9, viol == 0 ? "OK" : "FAIL");
        if (viol != 0) System.exit(1);
    }
}
