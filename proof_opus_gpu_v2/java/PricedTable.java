import java.util.*;

/**
 * Copy of proof_astra/Gale.java's Gale.Table (Round 3 tables, link=false) with ONE change:
 * the seam prices are a parameter instead of the hard-coded (h==3&&i==0)?3:2.
 *
 * Soundness (WIND.md / ROUND3.md "Shared crossings"): the right port at row i of a rectangle
 * meets the bottom port i of the next rectangle in its local frame.  The former is charged -p[i]
 * and the latter +p[i] for either travel direction, so every completed seam crossing contributes
 * zero to the global sum.  This holds for ANY integer vector p; Astra picked p=(3,2,2) for n=7 by
 * testing.  The center-edge bonus (+1, or 0 for the hollow table) is unchanged.
 * With prices = {3,2,2} (n=7) this class reproduces Gale.Table byte for byte (checked by
 * TableDump2 against the original tables' SHA-256).
 */
final class PricedTable {
    static final int BASE = 4096;
    final int h, w, count, states, scale;
    final int[] free, any, ports, step, bonus;
    final int[] shift = {0, 2, 1, 3};
    final int[] dx = {-1, 0, 1, 0}, dy = {0, 1, 0, -1};
    int full, maximum;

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

    PricedTable(int n, boolean hollow, int[] prices) {
        h = n / 2; w = n - h; count = w * h; scale = h == w ? 1 : 2;
        states = 1 << (2 * count);
        free = new int[states];
        any = new int[4 * count * (states / 4)];
        ports = new int[w + h];
        step = new int[4 * count]; bonus = new int[4 * count];
        for (int i = 0; i < count; i++) {
            int r = i / w, c = i % w;
            for (int d = 0; d < 4; d++) {
                int a = r + dx[d], b = c + dy[d];
                step[4 * i + d] = a < 0 || b < 0 ? -2 : a >= h || b >= w ? -1 : a * w + b;
                if (a == h && b == h && scale == 2) bonus[4 * i + d] = 1;
            }
        }
        for (int i = 0; i < h; i++) ports[i] = 4 * (i * w + w - 1) + 1;
        for (int i = 0; i < w; i++) ports[h + i] = 4 * ((h - 1) * w + i) + 2;
        if (scale == 2) {
            if (prices.length != h) throw new IllegalArgumentException("need " + h + " prices");
            for (int i = 0; i < h; i++) {
                int price = prices[i];
                bonus[ports[i]] = -price;
                bonus[ports[h + i]] = price;
            }
        }
        if (scale == 2) bonus[ports[2 * h]] = hollow ? 0 : 1;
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
        for (int t : ports) v = join(v, advance(m, t, bonus[t]));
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
            if (q == -1) return add(solve(m), cost + bonus[t]);
        }
    }

    int direct;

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
}
