import java.util.*;

/**
 * Generalised copy of proof_astra/Gale.java's Gale.Table (Round 3 rectangle tables, link=false, no skew).
 * Port charges are split into an ENTRY charge (bonusIn, applied when a re-entering segment starts at the
 * port, in solve) and an EXIT charge (bonusOut, applied when a segment leaves through the port, in advance).
 *
 * Seams.  The right port at row i of a rectangle meets the bottom port i of the next rectangle (in that
 * rectangle's own frame; all four rectangles share one table).  For a crossing  A -> B  (out of A's right
 * port i, into B's bottom port i) the charges are  -x[i] (A exit) + x[i] (B entry) = 0;  for  B -> A  they
 * are  +y[i] (B exit) - y[i] (A entry) = 0.  So every completed crossing contributes exactly zero to the
 * sum over rectangles, for ANY integer vectors x, y.  Astra's tables are x = y = p with p = (3,2,2) at n=7.
 *
 * Center (odd n, plain table only).  A pass through the center cell is one exit (out of rectangle X through
 * its center port) plus one entry (into rectangle Y), and earns at most one hit = scale = 2 units.  The exit
 * is charged cOut and the entry 2 - cOut, so a pass earns exactly 2.  When the beam is pending AT the center
 * the exit of the current pass is already in the past, so the bound adds cOut (Astra: cOut = 1, the "+1"
 * in Bolt.fast/Gale.total; the GPU kernel's CCOR define).  The hollow table (center known empty) charges 0.
 *
 * With x = y = (3,2,2) and cOut = 1 this reproduces Gale.Table byte for byte (TableDump3 ... check).
 */
final class PricedTable2 {
    static final int BASE = 4096;
    final int h, w, count, states, scale;
    final int[] free, any, ports, step, bonusIn, bonusOut;
    final int[] shift = {0, 2, 1, 3};
    final int[] dx = {-1, 0, 1, 0}, dy = {0, 1, 0, -1};
    int full, maximum, direct;

    static int join(int x, int y) {
        return Math.max(x & 65535, y & 65535) | (Math.max(x >>> 16, y >>> 16) << 16);
    }

    int add(int x, int cost) {
        int a = x & 65535, b = x >>> 16;
        if (a != 0 && (a += cost) <= 0) throw new AssertionError("underflow");
        if (b != 0 && (b += cost) <= 0) throw new AssertionError("underflow");
        if (Math.max(a, b) >= 32768) throw new AssertionError("packing");
        maximum = Math.max(maximum, Math.max(a, b));
        return a | (b << 16);
    }

    PricedTable2(int n, boolean hollow, int[] x, int[] y, int cOut) {
        h = n / 2; w = n - h; count = w * h; scale = h == w ? 1 : 2;
        states = 1 << (2 * count);
        free = new int[states];
        any = new int[4 * count * (states / 4)];
        ports = new int[w + h];
        step = new int[4 * count]; bonusIn = new int[4 * count]; bonusOut = new int[4 * count];
        for (int i = 0; i < count; i++) {
            int r = i / w, c = i % w;
            for (int d = 0; d < 4; d++) {
                int a = r + dx[d], b = c + dy[d];
                step[4 * i + d] = a < 0 || b < 0 ? -2 : a >= h || b >= w ? -1 : a * w + b;
            }
        }
        for (int i = 0; i < h; i++) ports[i] = 4 * (i * w + w - 1) + 1;
        for (int i = 0; i < w; i++) ports[h + i] = 4 * ((h - 1) * w + i) + 2;
        if (scale == 2) {
            if (x.length != h || y.length != h) throw new IllegalArgumentException("need " + h + " prices");
            for (int i = 0; i < h; i++) {
                bonusOut[ports[i]] = -x[i]; bonusIn[ports[h + i]] = x[i];   // A -> B
                bonusOut[ports[h + i]] = y[i]; bonusIn[ports[i]] = -y[i];   // B -> A
            }
            // the only internal port that faces the center cell is ports[2h] = cell (h-1, h), downwards
            bonusOut[ports[2 * h]] = hollow ? 0 : cOut;
            bonusIn[ports[2 * h]] = hollow ? 0 : 2 - cOut;
        }
        for (int m = states - 1; m >= 0; m--) {
            if (missing(m) != 0) continue;
            full++; solve(m);
            for (int t = 0; t < 4 * count; t++) {
                int idx = slot(m, t);
                int v = first(m, t);
                any[idx] = join(any[idx], v);
            }
        }
        for (int m = states - 1; m >= 0; m--) {
            int bit = missing(m); if (bit == 0) continue;
            free[m] = merge(free, m, bit);
        }
        int block = states / 4;
        for (int t = 0; t < 4 * count; t++) for (int m = block - 1; m >= 0; m--) {
            int bit = Integer.lowestOneBit(~(m | (m >>> 1)) & ((block - 1) / 3));
            int i = t * block + m;
            if (bit != 0) any[i] = merge(any, i, bit);
        }
    }

    static int merge(int[] a, int i, int bit) {
        return join(a[i + bit], join(a[i + 2 * bit], a[i + 3 * bit]));
    }

    int missing(int m) { return Integer.lowestOneBit(~(m | (m >>> 1)) & ((states - 1) / 3)); }

    int solve(int m) {
        int v = free[m];
        if (v == -1) throw new AssertionError("cycle");
        if (v != 0) return v;
        free[m] = -1;
        v = BASE;  // zero score, stop without external exit
        for (int t : ports) v = join(v, advance(m, t, bonusIn[t]));
        return free[m] = v;
    }

    int advance(int m, int t, int cost) {
        int q = t >> 2, d = t & 3;
        for (;;) {
            int bit = q * 2, a = m >> bit & 3;
            if (a == 0) throw new AssertionError();
            d ^= shift[a];
            if (a != 1) { m ^= 1 << bit; cost += scale; }
            t = q * 4 + d; q = step[t]; d ^= 2;
            if (q == -2) return add(BASE << 16, cost);
            if (q == -1) return add(solve(m), cost + bonusOut[t]);
        }
    }

    int slot(int m, int t) {
        int mask = (1 << ((t >> 2) * 2)) - 1;
        return t * (states / 4) + (m & mask) + ((m >>> 2) & ~mask);
    }

    int first(int m, int t) {
        // A segment going directly outside earns nothing on other tiles.
        int v = advance(m, t, 0);
        if ((v & 65535) != 0) return v;
        int hits = ((v >>> 16) - BASE) / scale;
        if (hits > direct) direct = hits;
        return 0;
    }

    /** spec: "x0,x1,x2" (x = y) or "x0,x1,x2:y0,y1,y2"; an optional "@c" suffix sets cOut (default 1). */
    static PricedTable2 of(int n, boolean hollow, String spec) {
        int cOut = 1;
        int at = spec.indexOf('@');
        if (at >= 0) { cOut = Integer.parseInt(spec.substring(at + 1)); spec = spec.substring(0, at); }
        String[] xy = spec.split(":");
        int[] x = Arrays.stream(xy[0].split(",")).mapToInt(Integer::parseInt).toArray();
        int[] y = xy.length > 1 ? Arrays.stream(xy[1].split(",")).mapToInt(Integer::parseInt).toArray() : x.clone();
        return new PricedTable2(n, hollow, x, y, cOut);
    }

    static int cOutOf(String spec) {
        int at = spec.indexOf('@');
        return at >= 0 ? Integer.parseInt(spec.substring(at + 1)) : 1;
    }
}
