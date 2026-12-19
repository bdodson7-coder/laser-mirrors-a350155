import java.io.*;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;

/**
 * OpusBnB - exact Branch-and-Bound for OEIS A350155 (laser + flipping mirrors), lazy beam-order tree.
 *
 * Bound U(state) = max over exits E of B(E), where B(E) = sum over non-empty cells of
 * min(capU+capD, capL+capR) after fixpoint propagation of per-cell traffic inequalities
 * (see README.md for the proof). Pre-filter: same propagation with every boundary edge capped at 1.
 *
 * Modes:
 *   plain    n                          no bound, count tree
 *   prove    n inc [threads] [maxSec]   B&B: prune iff h+U <= inc. Finds any board > inc or proves none exists.
 *   audit    n                          (n<=4) exact per-exit suffix max vs B(E) at EVERY decision node
 *   traj     boardFile                  bound >= remaining at every step of a witness (unknown-future and all-known)
 *   estimate n inc seconds [threads]    Knuth random-probe estimate of plain and pruned tree sizes + throughput
 */
public class OpusBnB {
    static final byte WALL = 1, UNK = -1;
    static final int BIG = 1 << 27;

    final int n, S, HN, NE;
    final int[] step;
    final int[] cellOf, posOf, pU, pD, pL, pR;
    final boolean[] boundary;
    final int[] boundaryEdges;
    byte[] g, init;
    int[] cap, stack;
    int top;
    long nodes, leaves, cuts, tests, pre;
    final AtomicInteger best;
    byte[] bestBoard; int bestCol = -1;
    boolean useBound = true;
    static boolean usePrefilter = false;   // measured: 0 cuts on n=3..5, so off by default
    volatile boolean stop = false;
    long deadline = Long.MAX_VALUE;
    int curCol;

    OpusBnB(int n, AtomicInteger best) {
        this.n = n; S = n + 2; HN = n * (n + 1); NE = HN + (n + 1) * n;
        step = new int[]{S, -S, 1, -1};
        cellOf = new int[S * S]; Arrays.fill(cellOf, -1);
        posOf = new int[n * n]; pU = new int[n * n]; pD = new int[n * n]; pL = new int[n * n]; pR = new int[n * n];
        for (int r = 0; r < n; r++) for (int c = 0; c < n; c++) {
            int k = r * n + c, pos = (r + 1) * S + c + 1;
            cellOf[pos] = k; posOf[k] = pos;
            pL[k] = h(r, c); pR[k] = h(r, c + 1); pU[k] = v(r, c); pD[k] = v(r + 1, c);
        }
        boundary = new boolean[NE];
        List<Integer> be = new ArrayList<>();
        for (int r = 0; r < n; r++) { boundary[h(r, 0)] = true; boundary[h(r, n)] = true; be.add(h(r, 0)); be.add(h(r, n)); }
        for (int c = 0; c < n; c++) { boundary[v(0, c)] = true; boundary[v(n, c)] = true; be.add(v(0, c)); be.add(v(n, c)); }
        boundaryEdges = be.stream().mapToInt(Integer::intValue).toArray();
        cap = new int[NE]; stack = new int[1 << 16];
        this.best = best;
        reset();
    }
    int h(int r, int c) { return r * (n + 1) + c; }          // edge left of cell (r,c)
    int v(int r, int c) { return HN + r * n + c; }           // edge above cell (r,c)
    boolean isVerticalEdge(int e) { return e >= HN; }

    void reset() {
        g = new byte[S * S]; Arrays.fill(g, WALL);
        init = new byte[S * S];
        for (int k = 0; k < n * n; k++) g[posOf[k]] = UNK;
        top = 0;
    }

    // ---------------------------------------------------------------- the bound
    /** stub side of the current cell: 0=U,1=D,2=L,3=R  (beam moving D enters via U, etc.) */
    static int stubSide(int dir) { return dir; } // dir 0=D->U port, 1=U->D port, 2=R->L port, 3=L->R port

    /**
     * Propagate caps. exitEdge = -1 : every boundary edge capped at 1 (pre-filter); else exit-conditioned.
     * Returns sum of per-cell hit caps (parity-rounded when exit-conditioned), or -1 if infeasible.
     */
    int propagate(int exitEdge, int P, int dir) {
        final int[] cap = this.cap;
        for (int e = 0; e < NE; e++) cap[e] = boundary[e] ? (exitEdge < 0 ? 1 : (e == exitEdge ? 1 : 0)) : BIG;
        final int ss = stubSide(dir);
        for (int pass = 0; pass < 64; pass++) {
            boolean changed = false;
            int o = pass & 3;
            for (int i = 0; i < n; i++) {
                int r = (o & 1) == 0 ? i : n - 1 - i;
                for (int j = 0; j < n; j++) {
                    int c = (o & 2) == 0 ? j : n - 1 - j;
                    int k = r * n + c;
                    int t = g[posOf[k]];
                    int eu = pU[k], ed = pD[k], el = pL[k], er = pR[k];
                    int u = cap[eu], d = cap[ed], l = cap[el], rr = cap[er];
                    boolean isP = (k == P);
                    if (isP) { if (ss == 0) u++; else if (ss == 1) d++; else if (ss == 2) l++; else rr++; }
                    int nu, nd, nl, nr;
                    if (t == 0) {
                        nu = Math.min(u, d); nd = nu; nl = Math.min(l, rr); nr = nl;
                    } else {
                        int kmax, kmin;
                        if (t == 2) { kmax = 0; kmin = -1; }       // current '\'
                        else if (t == 3) { kmax = 1; kmin = 0; }   // current '/'
                        else { kmax = 1; kmin = -1; }              // unknown
                        nr = min3(rr, l + 2 * u + kmax, l + 2 * d - kmin);
                        nl = min3(l, rr + 2 * u - kmin, rr + 2 * d + kmax);
                        nu = min3(u, d + 2 * l - kmin, d + 2 * rr + kmax);
                        nd = min3(d, u + 2 * l + kmax, u + 2 * rr - kmin);
                        if (t >= 2) {           // known mirror: U+D = L+R
                            nr = Math.min(nr, u + d); nl = Math.min(nl, u + d);
                            nu = Math.min(nu, l + rr); nd = Math.min(nd, l + rr);
                        } else {                // unknown: empty (U=D,L=R) or mirror (U+D=L+R)
                            nu = Math.min(nu, Math.max(d, l + rr)); nd = Math.min(nd, Math.max(u, l + rr));
                            nl = Math.min(nl, Math.max(rr, u + d)); nr = Math.min(nr, Math.max(l, u + d));
                        }
                    }
                    if (isP) { if (ss == 0) nu--; else if (ss == 1) nd--; else if (ss == 2) nl--; else nr--; }
                    if (nu < cap[eu]) { cap[eu] = nu; changed = true; }
                    if (nd < cap[ed]) { cap[ed] = nd; changed = true; }
                    if (nl < cap[el]) { cap[el] = nl; changed = true; }
                    if (nr < cap[er]) { cap[er] = nr; changed = true; }
                    if (nu < 0 || nd < 0 || nl < 0 || nr < 0) return -1;
                }
            }
            if (!changed) break;
        }
        long sum = 0;
        for (int k = 0; k < n * n; k++) {
            int t = g[posOf[k]];
            if (t == 0) continue;
            long u = cap[pU[k]], d = cap[pD[k]], l = cap[pL[k]], rr = cap[pR[k]];
            if (k == P) { if (ss == 0) u++; else if (ss == 1) d++; else if (ss == 2) l++; else rr++; }
            sum += Math.min(u + d, l + rr);
        }
        if (sum >= BIG / 2) return BIG;
        int s = (int) sum;
        if (exitEdge >= 0) {
            boolean startVert = dir < 2, exitVert = isVerticalEdge(exitEdge);
            int parity = (startVert != exitVert) ? 1 : 0;   // each hit toggles orientation
            if ((s & 1) != parity) s--;
            if (s < 0) return -1;
        }
        return s;
    }
    static int min3(int a, int b, int c) { return Math.min(a, Math.min(b, c)); }

    int lastExit = 0;
    /** U(state) if <= budget, else some value > budget. */
    int bound(int pos, int dir, int budget) {
        tests++;
        int P = cellOf[pos];
        if (usePrefilter) { int pf = propagate(-1, P, dir); if (pf <= budget) { pre++; return Math.max(pf, 0); } }
        int mx = -1;
        int m = boundaryEdges.length;
        for (int i = 0; i < m; i++) {
            int idx = (lastExit + i) % m;
            int b = propagate(boundaryEdges[idx], P, dir);
            if (b > mx) mx = b;
            if (mx > budget) { lastExit = idx; return mx; }
        }
        return mx;
    }
    /** full max over exits (no early stop) and per-exit values */
    int[] boundPerExit(int pos, int dir) {
        int P = cellOf[pos];
        int[] out = new int[boundaryEdges.length];
        for (int i = 0; i < out.length; i++) out[i] = propagate(boundaryEdges[i], P, dir);
        return out;
    }

    // ---------------------------------------------------------------- search
    void dfs(int pos, int dir, int h) {
        int base = top;
        while (true) {
            byte val = g[pos];
            if (val == WALL) {
                leaves++;
                if (h > best.get()) record(h);
                break;
            }
            if (val == UNK) {
                nodes++;
                if ((nodes & 0x3FFF) == 0 && System.currentTimeMillis() > deadline) stop = true;
                if (stop) break;
                int inc = best.get();
                if (useBound && h + bound(pos, dir, inc - h) <= inc) { cuts++; break; }
                init[pos] = 0; g[pos] = 0; dfs(pos + step[dir], dir, h);
                init[pos] = 2; g[pos] = 3; dfs(pos + step[dir ^ 2], dir ^ 2, h + 1);
                init[pos] = 3; g[pos] = 2; dfs(pos + step[dir ^ 3], dir ^ 3, h + 1);
                g[pos] = UNK; init[pos] = 0;
                break;
            }
            if (val >= 2) { dir ^= val; g[pos] = (byte) (val ^ 1); stack[top++] = pos; h++; }
            pos += step[dir];
        }
        while (top > base) g[stack[--top]] ^= 1;
    }
    synchronized void record(int h) {
        synchronized (best) {
            if (h > best.get()) {
                best.set(h);
                bestBoard = new byte[n * n];
                for (int k = 0; k < n * n; k++) { byte x = g[posOf[k]]; bestBoard[k] = (x == UNK) ? 0 : init[posOf[k]]; }
                bestCol = curCol;
                globalBest = bestBoard.clone(); globalCol = curCol;
            }
        }
    }
    static volatile byte[] globalBest; static volatile int globalCol;

    String show(byte[] b, int col) {
        StringBuilder sb = new StringBuilder();
        for (int c = 0; c < col; c++) sb.append(' ');
        sb.append("V\n");
        for (int r = 0; r < n; r++) { for (int c = 0; c < n; c++) sb.append(".?\\/".charAt(b[r * n + c])); sb.append('\n'); }
        return sb.toString();
    }

    // replay a prefix of decisions from column col; returns state {pos,dir,h} or null if exits early
    int[] replay(int col, int[] choices) {
        reset(); curCol = col;
        int pos = S + 1 + col, dir = 0, h = 0, ci = 0;
        while (true) {
            byte val = g[pos];
            if (val == WALL) return null;
            if (val == UNK) {
                if (ci == choices.length) return new int[]{pos, dir, h};
                int ch = choices[ci++];
                init[pos] = (byte) ch;
                if (ch == 0) { g[pos] = 0; }
                else { g[pos] = (byte) ch; }
                continue;  // re-read as known cell (counts the hit below)
            }
            if (val >= 2) { dir ^= val; g[pos] = (byte) (val ^ 1); h++; }
            pos += step[dir];
        }
    }

    // ---------------------------------------------------------------- simulator (independent, coordinate based)
    static int sim(String[] rows, int col) {
        int n = rows.length; char[][] b = new char[n][]; for (int i = 0; i < n; i++) b[i] = rows[i].toCharArray();
        int r = 0, c = col, dr = 1, dc = 0, h = 0;
        while (r >= 0 && r < n && c >= 0 && c < n) {
            char x = b[r][c];
            if (x == '\\') { int t = dr; dr = dc; dc = t; b[r][c] = '/'; h++; }
            else if (x == '/') { int t = dr; dr = -dc; dc = -t; b[r][c] = '\\'; h++; }
            r += dr; c += dc;
        }
        return h;
    }

    // ================================================================ modes
    public static void main(String[] a) throws Exception {
        Thread.currentThread().setPriority(Thread.MIN_PRIORITY);
        switch (a[0]) {
            case "plain": plainMode(Integer.parseInt(a[1])); break;
            case "prove": proveMode(Integer.parseInt(a[1]), Integer.parseInt(a[2]), a.length > 3 ? Integer.parseInt(a[3]) : 1, a.length > 4 ? Double.parseDouble(a[4]) : 1e12); break;
            case "audit": auditMode(Integer.parseInt(a[1])); break;
            case "traj": trajMode(a[1]); break;
            case "estimate": estimateMode(Integer.parseInt(a[1]), Integer.parseInt(a[2]), Double.parseDouble(a[3]), a.length > 4 ? Integer.parseInt(a[4]) : 1); break;
            default: System.out.println("unknown mode");
        }
    }

    static void plainMode(int n) {
        AtomicInteger best = new AtomicInteger(-1);
        OpusBnB s = new OpusBnB(n, best); s.useBound = false;
        long t0 = System.nanoTime();
        for (int col = 0; col < (n + 1) / 2; col++) { s.reset(); s.curCol = col; s.dfs(s.S + 1 + col, 0, 0); }
        System.out.printf("plain n=%d best=%d decisionNodes=%d leaves=%d sec=%.3f%n", n, best.get(), s.nodes, s.leaves, (System.nanoTime() - t0) / 1e9);
    }

    static void proveMode(int n, int inc, int threads, double maxSec) throws Exception {
        AtomicInteger best = new AtomicInteger(inc);
        long t0 = System.nanoTime();
        long deadline = System.currentTimeMillis() + (long) (maxSec * 1000);
        // task generation: all live decision prefixes of length D0 (no bound applied there -> sound)
        int D0 = Math.min(8, n * n / 3);
        List<int[]> tasks = new ArrayList<>();
        OpusBnB gen = new OpusBnB(n, best);
        for (int col = 0; col < (n + 1) / 2; col++) genTasks(gen, col, new int[0], D0, tasks);
        Collections.shuffle(tasks, new Random(1));
        AtomicInteger next = new AtomicInteger();
        AtomicLong N = new AtomicLong(), L = new AtomicLong(), C = new AtomicLong(), T = new AtomicLong();
        // leaves reached during generation (prefix exits) count as checked boards
        long genLeaves = gen.leaves;
        Thread[] ws = new Thread[threads];
        final OpusBnB[] solvers = new OpusBnB[threads];
        for (int w = 0; w < threads; w++) {
            final OpusBnB s = new OpusBnB(n, best); s.deadline = deadline; solvers[w] = s;
            ws[w] = new Thread(() -> {
                int i;
                while (!s.stop && (i = next.getAndIncrement()) < tasks.size()) {
                    int[] tk = tasks.get(i);
                    int[] ch = Arrays.copyOfRange(tk, 1, tk.length);
                    int[] st = s.replay(tk[0], ch);
                    if (st == null) continue;
                    s.dfs(st[0], st[1], st[2]);
                }
            });
            ws[w].setPriority(Thread.MIN_PRIORITY); ws[w].setDaemon(true); ws[w].start();
        }
        for (Thread t : ws) t.join();
        boolean complete = true; long nodes = gen.nodes, leaves = genLeaves, cuts = 0, tests = 0, pre = 0;
        for (OpusBnB s : solvers) { complete &= !s.stop; nodes += s.nodes; leaves += s.leaves; cuts += s.cuts; tests += s.tests; pre += s.pre; }
        double sec = (System.nanoTime() - t0) / 1e9;
        System.out.printf("prove n=%d inc=%d threads=%d complete=%s best=%d decisionNodes=%d leaves=%d cuts=%d boundTests=%d prefilterCuts=%d sec=%.3f tasks=%d%n",
                n, inc, threads, complete, best.get(), nodes, leaves, cuts, tests, pre, sec, tasks.size());
        if (best.get() > inc && globalBest != null) {
            OpusBnB s = solvers[0];
            String txt = s.show(globalBest, globalCol);
            String[] rows = txt.substring(txt.indexOf('\n') + 1).split("\n");
            System.out.println("board (independent sim = " + sim(rows, globalCol) + "):\n" + txt);
        }
        if (complete) System.out.println(best.get() > inc ? "RESULT: found board(s) above " + inc + "; optimum = " + best.get() + " (proved: search complete)"
                : "RESULT: PROVED no board exceeds " + inc);
        else System.out.println("RESULT: time limit hit, no proof");
    }

    static void genTasks(OpusBnB s, int col, int[] prefix, int depth, List<int[]> out) {
        int[] st = s.replay(col, prefix);
        if (st == null) { s.leaves++; return; }
        if (prefix.length == depth) { int[] t = new int[prefix.length + 1]; t[0] = col; System.arraycopy(prefix, 0, t, 1, prefix.length); out.add(t); return; }
        s.nodes++;
        for (int ch : new int[]{0, 2, 3}) { int[] p = Arrays.copyOf(prefix, prefix.length + 1); p[prefix.length] = ch; genTasks(s, col, p, depth, out); }
    }

    // ---- audit: exact per-exit suffix maximum vs B(E), every decision node, n<=4
    static long auditNodes, auditChecks, auditViol, auditViolMax;
    static void auditMode(int n) {
        AtomicInteger best = new AtomicInteger(0);
        OpusBnB s = new OpusBnB(n, best);
        long t0 = System.nanoTime();
        int minSlack = Integer.MAX_VALUE;
        for (int col = 0; col < (n + 1) / 2; col++) { s.reset(); auditDfs(s, s.S + 1 + col, 0, 0); }
        System.out.printf("audit n=%d decisionNodes=%d exitChecks=%d violations=%d maxViolationAmount=%d sec=%.2f%n",
                n, auditNodes, auditChecks, auditViol, auditViolMax, (System.nanoTime() - t0) / 1e9);
    }
    static void auditDfs(OpusBnB s, int pos, int dir, int h) {
        int base = s.top;
        while (true) {
            byte val = s.g[pos];
            if (val == WALL) break;
            if (val == UNK) {
                auditNodes++;
                int[] exact = new int[s.boundaryEdges.length]; Arrays.fill(exact, -1);
                exactSuffix(s, pos, dir, 0, exact);
                int[] b = s.boundPerExit(pos, dir);
                int mxB = -1, mxE = -1;
                for (int i = 0; i < exact.length; i++) {
                    if (exact[i] >= 0) { auditChecks++; if (b[i] < exact[i]) { auditViol++; auditViolMax = Math.max(auditViolMax, exact[i] - b[i]); } }
                    mxB = Math.max(mxB, b[i]); mxE = Math.max(mxE, exact[i]);
                }
                // also the pre-filter must be >= overall exact max
                int pf = s.propagate(-1, s.cellOf[pos], dir);
                auditChecks++; if (pf != BIG && pf < mxE) { auditViol++; auditViolMax = Math.max(auditViolMax, mxE - pf); }
                s.g[pos] = 0; auditDfs(s, pos + s.step[dir], dir, h);
                s.g[pos] = 3; auditDfs(s, pos + s.step[dir ^ 2], dir ^ 2, h + 1);
                s.g[pos] = 2; auditDfs(s, pos + s.step[dir ^ 3], dir ^ 3, h + 1);
                s.g[pos] = UNK;
                break;
            }
            if (val >= 2) { dir ^= val; s.g[pos] = (byte) (val ^ 1); s.stack[s.top++] = pos; h++; }
            pos += s.step[dir];
        }
        while (s.top > base) s.g[s.stack[--s.top]] ^= 1;
    }
    /** plain enumeration of the suffix; records max future hits per exit edge */
    static void exactSuffix(OpusBnB s, int pos, int dir, int h, int[] exact) {
        int base = s.top;
        while (true) {
            byte val = s.g[pos];
            if (val == WALL) {
                int e = s.exitEdgeIndex(pos, dir);
                if (h > exact[e]) exact[e] = h;
                break;
            }
            if (val == UNK) {
                s.g[pos] = 0; exactSuffix(s, pos + s.step[dir], dir, h, exact);
                s.g[pos] = 3; exactSuffix(s, pos + s.step[dir ^ 2], dir ^ 2, h + 1, exact);
                s.g[pos] = 2; exactSuffix(s, pos + s.step[dir ^ 3], dir ^ 3, h + 1, exact);
                s.g[pos] = UNK;
                break;
            }
            if (val >= 2) { dir ^= val; s.g[pos] = (byte) (val ^ 1); s.stack[s.top++] = pos; h++; }
            pos += s.step[dir];
        }
        while (s.top > base) s.g[s.stack[--s.top]] ^= 1;
    }
    int exitEdgeIndex(int wallPos, int dir) {
        int prev = wallPos - step[dir]; int k = cellOf[prev]; int e;
        if (dir == 0) e = pD[k]; else if (dir == 1) e = pU[k]; else if (dir == 2) e = pR[k]; else e = pL[k];
        for (int i = 0; i < boundaryEdges.length; i++) if (boundaryEdges[i] == e) return i;
        throw new IllegalStateException();
    }

    // ---- trajectory check
    static void trajMode(String file) throws IOException {
        List<String> lines = new ArrayList<>();
        for (String l : Files.readAllLines(Paths.get(file))) if (!l.trim().isEmpty()) lines.add(l.replace("\r", ""));
        int col = lines.get(0).indexOf('V');
        String[] rows = lines.subList(1, lines.size()).toArray(new String[0]);
        int n = rows.length;
        int total = sim(rows, col);
        for (int mode = 0; mode < 2; mode++) {
            AtomicInteger best = new AtomicInteger(0);
            OpusBnB s = new OpusBnB(n, best);
            // mode 0: unvisited cells unknown (lazy tree state);  mode 1: all cells known
            for (int k = 0; k < n * n; k++) {
                char ch = rows[k / n].charAt(k % n);
                byte v = (byte) (ch == '\\' ? 2 : ch == '/' ? 3 : 0);
                s.g[s.posOf[k]] = mode == 0 ? UNK : v; s.init[s.posOf[k]] = v;
            }
            int pos = s.S + 1 + col, dir = 0, h = 0, steps = 0, checks = 0, minSlack = Integer.MAX_VALUE, minAt = -1;
            int rootU = -1;
            while (s.g[pos] != WALL) {
                int k = s.cellOf[pos];
                boolean decision = s.g[pos] == UNK;
                if (decision || mode == 1) {
                    int[] pe = s.boundPerExit(pos, dir);
                    int U = -1; for (int x : pe) U = Math.max(U, x);
                    if (rootU < 0) rootU = U;
                    int slack = h + U - total; checks++;
                    if (slack < minSlack) { minSlack = slack; minAt = steps; }
                    // exit-specific check: the true exit's B(E) must be >= true remaining
                    if (decision) s.g[pos] = s.init[pos];
                }
                byte val = s.g[pos];
                if (val >= 2) { dir ^= val; s.g[pos] = (byte) (val ^ 1); h++; }
                pos += s.step[dir]; steps++;
            }
            System.out.printf("traj %s n=%d total=%d (independent sim) mode=%s checks=%d rootU=%d minSlack(h+U-total)=%d at step %d %s%n",
                    file, n, total, mode == 0 ? "unknown-future" : "all-known", checks, rootU, minSlack, minAt, minSlack >= 0 ? "OK" : "VIOLATION");
        }
        // exit-specific: the true exit edge's B(E) at every step (all-known)
        AtomicInteger best = new AtomicInteger(0);
        OpusBnB s = new OpusBnB(n, best);
        for (int k = 0; k < n * n; k++) { char ch = rows[k / n].charAt(k % n); s.g[s.posOf[k]] = (byte) (ch == '\\' ? 2 : ch == '/' ? 3 : 0); }
        byte[] g0 = s.g.clone();
        int pos = s.S + 1 + col, dir = 0;
        while (s.g[pos] != WALL) { byte val = s.g[pos]; if (val >= 2) { dir ^= val; s.g[pos] = (byte) (val ^ 1); } pos += s.step[dir]; }
        int exitIdx = s.exitEdgeIndex(pos, dir);
        s.g = g0; pos = s.S + 1 + col; dir = 0; int h = 0, minS = Integer.MAX_VALUE;
        while (s.g[pos] != WALL) {
            int b = s.propagate(s.boundaryEdges[exitIdx], s.cellOf[pos], dir);
            minS = Math.min(minS, h + b - total);
            byte val = s.g[pos]; if (val >= 2) { dir ^= val; s.g[pos] = (byte) (val ^ 1); h++; } pos += s.step[dir];
        }
        System.out.printf("traj true-exit-only B(E): minSlack=%d %s%n", minS, minS >= 0 ? "OK" : "VIOLATION");
    }

    // ---- Knuth estimator
    static void estimateMode(int n, int inc, double seconds, int threads) throws Exception {
        long end = System.currentTimeMillis() + (long) (seconds * 1000);
        int cols = (n + 1) / 2;
        // per-thread accumulators: [probes, sumPlain, sumPlain^2, sumPruned, sumPruned^2, sumTests]
        double[][] acc = new double[threads][8];
        Thread[] ws = new Thread[threads];
        for (int w = 0; w < threads; w++) {
            final int W = w;
            ws[w] = new Thread(() -> {
                SplittableRandom rnd = new SplittableRandom(12345 + W);
                OpusBnB s = new OpusBnB(n, new AtomicInteger(inc));
                long tb = 0, nb = 0;
                while (System.currentTimeMillis() < end) {
                    int col = rnd.nextInt(cols);
                    s.reset();
                    int pos = s.S + 1 + col, dir = 0, h = 0;
                    double wgt = cols, plain = 0, pruned = 0; boolean alive = true;
                    while (true) {
                        byte val = s.g[pos];
                        if (val == WALL) break;
                        if (val == UNK) {
                            plain += wgt;
                            if (alive) {
                                pruned += wgt;
                                long t0 = System.nanoTime();
                                int U = s.bound(pos, dir, inc - h);
                                tb += System.nanoTime() - t0; nb++;
                                if (h + U <= inc) alive = false;
                            }
                            int ch = new int[]{0, 2, 3}[rnd.nextInt(3)];
                            wgt *= 3;
                            s.g[pos] = (byte) ch;   // set initial value, then fall through as known cell
                            continue;
                        }
                        if (val >= 2) { dir ^= val; s.g[pos] = (byte) (val ^ 1); h++; }
                        pos += s.step[dir];
                    }
                    double[] A = acc[W];
                    A[0]++; A[1] += plain; A[2] += plain * plain; A[3] += pruned; A[4] += pruned * pruned;
                }
                acc[W][5] = tb; acc[W][6] = nb;
            });
            ws[w].setPriority(Thread.MIN_PRIORITY); ws[w].setDaemon(true); ws[w].start();
        }
        for (Thread t : ws) t.join();
        double P = 0, s1 = 0, s2 = 0, q1 = 0, q2 = 0, tb = 0, nb = 0;
        for (double[] A : acc) { P += A[0]; s1 += A[1]; s2 += A[2]; q1 += A[3]; q2 += A[4]; tb += A[5]; nb += A[6]; }
        double mP = s1 / P, mQ = q1 / P;
        double seP = Math.sqrt(Math.max(0, s2 / P - mP * mP) / P), seQ = Math.sqrt(Math.max(0, q2 / P - mQ * mQ) / P);
        double nsPerTest = tb / nb;
        System.out.printf("estimate n=%d inc=%d probes=%.0f plainDecisionNodes=%.3e (+-%.1e) prunedDecisionNodes=%.3e (+-%.1e) ratio=%.2fx  boundCost=%.1f us/test%n",
                n, inc, P, mP, seP, mQ, seQ, mP / mQ, nsPerTest / 1000);
        double secs = mQ * nsPerTest / 1e9;
        System.out.printf("  projected B&B time (bound cost only, 1 thread): %.3e s = %.2f days = %.2f years%n", secs, secs / 86400, secs / 86400 / 365);
    }
}
