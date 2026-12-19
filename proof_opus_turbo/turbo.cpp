// Turbo: a faithful C++ port of Astra's Round 3 Gale/Bolt/Hollow/Summit engine
// (proof_astra/Gale.java, Bolt.java, Hollow.java, Summit.java, Flow.java).
//
// Same physical rule, same packed rectangle tables, same pruning test, same
// child order (2,3,1), same node/cut/leaf/test accounting. Only the
// implementation differs (flat arrays, int8 grid, precomputed slot masks,
// both tilings' lookups prefetched together, native threads).
//
// Build:  g++ -O3 -march=native -std=c++17 -static -Wl,--stack,536870912 turbo.cpp -o turbo.exe
//
// Usage:
//   turbo run    N MODE INCUMBENT SECONDS [MAXNODES] [check]   single worker, like Gale.run(0,1,SECONDS,INCUMBENT)
//                MAXNODES stops at that node count (checked every 16384 nodes like Java's deadline),
//                so a Java timed run can be replayed to the identical node/cut/leaf/test counts.
//                "check" compares incremental codes with fresh encodings and fast() with Gale.bound at every test.
//   turbo summit N MODE TARGET WORKERS [SPLIT=8] [LANES=0]      fixed-threshold proof, like Summit (WORKERS <= 2)
//   turbo exact  N MODE WORKERS [SPLIT=8] [LANES=0]             from-zero exact value with a shared monotone incumbent, like Six
// MODE = bolt (ordinary table only, = Bolt/Summit) | hollow (second table when the center is empty, = Hollow)
// LANES>0 interleaves that many job searches per thread with prefetching (same counts; measured slower here).
// Env: TURBO_DEADLINE=sec (summit/exact: abort -> INCONCLUSIVE). The process runs at IDLE priority.
#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <cstring>
#include <vector>
#include <atomic>
#include <thread>
#include <chrono>
#include <string>
#include <stdexcept>
#include <algorithm>
#include <array>
#include <immintrin.h>
#include <windows.h>

typedef uint32_t u32;
typedef long long ll;
static const int BASE = 4096;
static const int WITNESS[8] = {0, 1, 6, 18, 49, 120, 233, 472};

static void die(const char* msg) { fprintf(stderr, "ASSERTION FAILED: %s\n", msg); fflush(stdout); exit(3); }

static std::chrono::steady_clock::time_point T0 = std::chrono::steady_clock::now();
static double cpu() {  // process CPU seconds (user+kernel), robust to machine load
    FILETIME c, e, k, u; GetProcessTimes(GetCurrentProcess(), &c, &e, &k, &u);
    auto f = [](FILETIME t) { return ((ULONGLONG)t.dwHighDateTime << 32 | t.dwLowDateTime) * 1e-7; };
    return f(k) + f(u);
}
static double sec() { return std::chrono::duration<double>(std::chrono::steady_clock::now() - T0).count(); }

// ---------------------------------------------------------------- Gale.Table
struct Table {
    int h, w, count, states, scale, block;
    u32* fr = nullptr;   // free[states]
    u32* any = nullptr;  // any[4*count*block]
    std::vector<int> ports, step, bonus;
    int full = 0, maximum = 0, direct = 0;
    static constexpr int shift[4] = {0, 2, 1, 3};
    static constexpr int dx[4] = {-1, 0, 1, 0}, dy[4] = {0, 1, 0, -1};

    static u32* alloc(size_t n) {
        void* p = VirtualAlloc(nullptr, n * sizeof(u32), MEM_RESERVE | MEM_COMMIT, PAGE_READWRITE);
        if (!p) die("VirtualAlloc");
        return (u32*)p;  // zero-filled
    }
    static inline u32 join(u32 x, u32 y) {
        return std::max(x & 65535u, y & 65535u) | (std::max(x >> 16, y >> 16) << 16);
    }
    u32 add(u32 x, int cost) {
        int a = x & 65535, b = x >> 16;
        if (a != 0 && (a += cost) <= 0) die("underflow");
        if (b != 0 && (b += cost) <= 0) die("underflow");
        if (std::max(a, b) >= 32768) die("packing");
        maximum = std::max(maximum, std::max(a, b));
        return (u32)a | ((u32)b << 16);
    }
    inline u32 missing(u32 m) const {
        u32 x = ~(m | (m >> 1)) & ((u32)(states - 1) / 3);
        return x & (0u - x);
    }
    inline u32 slot(u32 m, int t) const {
        u32 mask = (1u << ((t >> 2) * 2)) - 1;
        return (u32)t * (u32)block + (m & mask) + ((m >> 2) & ~mask);
    }
    u32 solve(u32 m) {
        u32 v = fr[m];
        if (v == 0xFFFFFFFFu) die("cycle");
        if (v != 0) return v;
        fr[m] = 0xFFFFFFFFu;
        v = BASE;  // zero score, stop without external exit
        for (int t : ports) v = join(v, advance(m, t, bonus[t]));
        return fr[m] = v;
    }
    u32 advance(u32 m, int t, int cost) {
        int q = t >> 2, d = t & 3;
        for (;;) {
            int bit = q * 2, a = (m >> bit) & 3;
            if (a == 0) die("advance on unknown");
            d ^= shift[a];
            if (a != 1) { m ^= 1u << bit; cost += scale; }
            t = q * 4 + d; q = step[t]; d ^= 2;
            if (q == -2) return add((u32)BASE << 16, cost);
            if (q == -1) return add(solve(m), cost + bonus[t]);
        }
    }
    u32 first(u32 m, int t) {
        u32 v = advance(m, t, 0);
        if ((v & 65535) != 0) return v;
        int hits = ((int)(v >> 16) - BASE) / scale;
        if (hits > direct) direct = hits;
        return 0;
    }
    u32 merge(const u32* a, u32 i, u32 bit) const {
        return join(a[i + bit], join(a[i + 2 * bit], a[i + 3 * bit]));
    }
    Table(int n, int skew, bool hollow) {
        h = n / 2; w = n - h; count = w * h; scale = h == w ? 1 : 2;
        states = 1 << (2 * count); block = states / 4;
        fr = alloc(states);
        any = alloc((size_t)4 * count * block);
        ports.assign(w + h, 0); step.assign(4 * count, 0); bonus.assign(4 * count, 0);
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
        if (scale == 2)
            for (int i = 0; i < h; i++) {
                int price = (h == 3 && i == 0) ? 3 : 2;
                bonus[ports[i]] = -price;
                bonus[ports[h + i]] = price;
            }
        for (int i = 0; i < 2 * h; i++) bonus[ports[i]] += skew;
        if (scale == 2) bonus[ports[2 * h]] = hollow ? 0 : 1 + (skew > 0) - (skew < 0);
        for (int m = states - 1; m >= 0; m--) {
            if (missing(m) != 0) continue;
            full++; solve(m);
            for (int t = 0; t < 4 * count; t++) {
                u32 idx = slot(m, t);
                u32 v = first(m, t);
                any[idx] = join(any[idx], v);
            }
        }
        for (int m = states - 1; m >= 0; m--) {
            u32 bit = missing(m); if (bit == 0) continue;
            fr[m] = merge(fr, m, bit);
        }
        u32 bmask = (u32)(block - 1) / 3;
        for (int t = 0; t < 4 * count; t++)
            for (int m = block - 1; m >= 0; m--) {
                u32 x = ~((u32)m | ((u32)m >> 1)) & bmask;
                u32 bit = x & (0u - x);
                u32 i = (u32)t * block + m;
                if (bit != 0) any[i] = merge(any, i, bit);
            }
    }
};
constexpr int Table::shift[4];
constexpr int Table::dx[4];
constexpr int Table::dy[4];

// ---------------------------------------------------------------- Flow + Gale geometry
struct Geo {
    int n, S, z, N, center, count, w, h;
    int step[4];
    std::vector<int> cells, coord, index, local;
    int mirror[8];
    std::vector<int8_t> grid;  // template grid: -1 border, 0 cells
    std::vector<u32> bit, back;
    explicit Geo(int n_) : n(n_) {
        if (n < 3 || n > 7) die("n out of range");
        N = n * n; S = n + 2; z = S * S;
        step[0] = -S; step[1] = 1; step[2] = S; step[3] = -1;
        grid.assign(z, -1); cells.assign(N, 0);
        for (int i = 0; i < N; i++) { int x = i / n, y = i % n, p = (x + 1) * S + y + 1; cells[i] = p; grid[p] = 0; }
        center = n % 2 == 0 ? -1 : cells[N / 2];
        h = n / 2; w = n - h; count = w * h;
        coord.assign(8 * count, 0); local.assign(8 * z, 0); index.assign(2 * z, 0);
        for (int j = 0; j < 8; j++) {
            int k = j % 4;
            mirror[j] = (k & 1) ^ (j / 4);
            for (int i = 0; i < count; i++) {
                int r = i / w, c = i % w;
                for (int a = 0; a < k; a++) { int tmp = r; r = c; c = n - 1 - tmp; }
                if (j >= 4) c = n - 1 - c;
                int p = cells[r * n + c], l = p + (j / 4) * z;
                coord[j * count + i] = p; index[l] = j;
                for (int d = 0; d < 4; d++) {
                    int dir = j >= 4 ? (-d & 3) : d;
                    local[4 * l + d] = 4 * i + ((dir - k) & 3);
                }
            }
        }
        bit.assign(2 * z, 0); back.assign(2 * z, 0);
        for (int j = 0; j < 8; j++)
            for (int i = 0; i < count; i++) {
                int q = coord[j * count + i] + (j / 4) * z;
                bit[q] = 1u << (i * 2); back[q] = bit[q] * (2 + mirror[j]);
            }
    }
    u32 encode(int j, const int8_t* g) const {
        u32 a = 0;
        for (int i = 0; i < count; i++) a |= (u32)g[coord[j * count + i]] << (2 * i);
        return mirror[j] == 0 ? a : a ^ ((a >> 1) & 0x55555555u);
    }
};

struct Stop {};
static int NOPF = getenv("TURBO_NOPF") ? atoi(getenv("TURBO_NOPF")) : 0;  // benchmarking knob: bit0 lanes r0, bit1 r1 prefetch off

// ---------------------------------------------------------------- Bolt / Hollow engine
// Search state lives in one 128-byte frame per decision depth: the eight packed
// tile codes in one AVX2 lane vector plus the bordered grid. A child copies its
// parent's frame, so there is no undo pass. Mirror flips are branch-free.
struct alignas(32) Frame { __m256i code; int8_t g[96]; };

template <int NN>
struct alignas(64) Engine {
    // Board constants are compile-time (Flow layout: (n+2)^2 bordered grid, row-major).
    static constexpr int n = NN, S = NN + 2, z = S * S, odd = NN & 1, scale = odd ? 2 : 1;
    static constexpr int center = odd ? (NN / 2 + 1) * S + NN / 2 + 1 : -1;
    static constexpr int step[4] = {-S, 1, S, -1};
    const Geo& G;
    const Table* T;  // ordinary table
    const Table* H;  // hollow table or nullptr (bolt mode)
    Frame fr[72];
    __m256i MV[96 * 2];    // MV[2p+1]: XOR that flips the mirror at p in both tilings; MV[2p]=0
    __m256i AV[96 * 4];    // AV[4p+v]: XOR that sets unknown p to value v
    struct LK { u32 off, mask; };
    LK lk[2][96][4];       // per tiling r, cell p, entry port d: "any" offset and slot mask
    uint8_t jj[2][96];     // tile index of p in tiling r
    const int8_t* g = nullptr;  // current frame (for the cap test)
    const u32* code = nullptr;
    ll nodes = 0, cuts = 0, leaves = 0, tests = 0;
    int best = 0;
    ll limit = 0;                 // stop when nodes reach limit (checked at multiples of 16384, as Java)
    double deadline = 0;          // seconds since T0, 0 = none
    bool check = false;
    std::atomic<int>* shared = nullptr;         // shared monotone incumbent (exact mode)
    std::atomic<int>* counterexample = nullptr; // summit mode

    Engine(const Geo& geo, const Table* t, const Table* hh) : G(geo), T(t), H(hh) {
        if (G.n != NN || G.z != z || G.center != center || T->scale != scale) die("geometry mismatch");
        for (int d = 0; d < 4; d++) if (G.step[d] != step[d]) die("step mismatch");
        memset(fr, 0, sizeof fr);
        for (int q = 0; q < 96; q++) {
            alignas(32) u32 lane[8];
            memset(lane, 0, sizeof lane); MV[2 * q] = _mm256_load_si256((const __m256i*)lane);
            for (int v = 0; v < 4; v++) AV[4 * q + v] = MV[2 * q];
            if (q >= z) continue;
            int j0 = G.index[q], j1 = G.index[q + z];
            u32 b0 = G.bit[q], b1 = G.bit[q + z], k0 = G.back[q], k1 = G.back[q + z];
            // flip: bit; set 2: back; set 3: back^bit; set 1: bit (Bolt's assign/flip/assign chain)
            u32 val0[4] = {0, b0, k0, k0 ^ b0}, val1[4] = {0, b1, k1, k1 ^ b1};
            memset(lane, 0, sizeof lane); lane[j0] ^= b0; lane[j1] ^= b1;
            MV[2 * q + 1] = _mm256_load_si256((const __m256i*)lane);
            for (int v = 0; v < 4; v++) {
                memset(lane, 0, sizeof lane); lane[j0] ^= val0[v]; lane[j1] ^= val1[v];
                AV[4 * q + v] = _mm256_load_si256((const __m256i*)lane);
            }
            for (int r = 0; r < 2; r++) {
                int l = q + r * z;
                jj[r][q] = (uint8_t)G.index[l];
                for (int d = 0; d < 4; d++) {
                    int tt = G.local[l * 4 + d];
                    lk[r][q][d].off = (u32)tt * (u32)T->block;
                    lk[r][q][d].mask = (1u << ((tt >> 2) * 2)) - 1;
                }
            }
        }
    }
    // Load a grid into frame 0 and encode the tile codes from scratch.
    void load(const int8_t* grid) {
        memset(fr[0].g, -1, sizeof fr[0].g);
        memcpy(fr[0].g, grid, z);
        alignas(32) u32 c[8];
        for (int j = 0; j < 8; j++) c[j] = G.encode(j, fr[0].g);
        fr[0].code = _mm256_load_si256((const __m256i*)c);
    }

    // Bolt.fast(p,d,r,tab): exact port
    inline int fast(int p, int d, int r, const Table* tab) const {
        const u32* frt = tab->fr;
        int j; u32 x;
        bool c = p == center;
        if (c) { j = 4 * r; x = frt[code[j]]; }
        else {
            j = jj[r][p];
            const LK& L = lk[r][p][d];
            u32 m = code[j];
            x = tab->any[L.off + (m & L.mask) + ((m >> 2) & ~L.mask)];
        }
        int a = x & 65535;
        if (a == 0) return tab->direct;
        u32 y = frt[code[j ^ 1]], u = frt[code[j ^ 2]], v = frt[code[j ^ 3]];
        int b = y & 65535, cc = u & 65535, e = v & 65535;
        if (((x | y | u | v) >> 16) == 0) return c ? -1 : tab->direct;
        int gain = std::max(std::max((int)(x >> 16) - a, (int)(y >> 16) - b), std::max((int)(u >> 16) - cc, (int)(v >> 16) - e));
        int sum = a + b + cc + e + gain - 4 * BASE + (c ? 1 : 0);
        return std::max(c ? -1 : tab->direct, sum / scale);  // Java int division (truncation); scale is constexpr
    }
    inline void prefetchTiling(int p, int d, int r, const Table* tab) const {
        const u32* frt = tab->fr;
        int j;
        if (p == center) { j = 4 * r; __builtin_prefetch(frt + code[j]); }
        else {
            j = jj[r][p];
            const LK& L = lk[r][p][d];
            u32 m = code[j];
            __builtin_prefetch(tab->any + L.off + (m & L.mask) + ((m >> 2) & ~L.mask));
        }
        __builtin_prefetch(frt + code[j ^ 1]);
        __builtin_prefetch(frt + code[j ^ 2]);
        __builtin_prefetch(frt + code[j ^ 3]);
    }
    // ---- Gale.bound (non-incremental, fresh encodings) for check mode
    int slowBound(int p, int d, int r, const Table* tab) const {
        u32 v[4];
        for (int a = 0; a < 4; a++) {
            int j = 4 * r + a; u32 m = G.encode(j, g);
            if (p != center && G.index[p + r * z] == j) {
                int t = G.local[(p + r * z) * 4 + d];
                if (((m >> ((t >> 2) * 2)) & 3) != 0) die("pending digit not unknown");
                v[a] = tab->any[tab->slot(m, t)];
            } else v[a] = tab->fr[m];
        }
        int bst = p == center ? -1 : tab->direct;
        for (int a = 0; a < 4; a++) {
            int x = v[a] >> 16, y = v[(a + 1) & 3] & 65535, b = v[(a + 2) & 3] & 65535, c = v[(a + 3) & 3] & 65535;
            if (x == 0 || y == 0 || b == 0 || c == 0) continue;
            bst = std::max(bst, (x + y + b + c - 4 * BASE + (p == center ? 1 : 0)) / tab->scale);
        }
        return bst;
    }
    inline bool cutTest(int p, int d, int h) {
        const Table* tab = (H && g[center] == 1) ? H : T;  // Hollow.use
        tests++;
        if (check) {
            for (int j = 0; j < 8; j++) if (code[j] != G.encode(j, g)) die("packing");
            for (int r = 0; r < 1 + odd; r++) if (fast(p, d, r, tab) != slowBound(p, d, r, tab)) die("cap");
        }
        if (odd && !(NOPF & 2)) prefetchTiling(p, d, 1, tab);
        if (h + fast(p, d, 0, tab) <= best) return true;
        if (odd && h + fast(p, d, 1, tab) <= best) return true;
        return false;
    }
    void stopCheck() {
        if (limit && nodes >= limit) throw Stop();
        if (deadline > 0 && sec() >= deadline) throw Stop();
        if (shared) { int s = shared->load(std::memory_order_relaxed); if (s > best) best = s; }
    }
    void improve(int h) {
        best = h;
        if (shared) {
            int cur = shared->load();
            while (h > cur && !shared->compare_exchange_weak(cur, h)) {}
            if (shared->load() > best) best = shared->load();
        }
        if (counterexample) {
            int cur = counterexample->load();
            while (h > cur && !counterexample->compare_exchange_weak(cur, h)) {}
        }
    }
    // Same node semantics as Bolt.dfs: one node per corridor plus decision.
    void dfs(int depth, int p, int d, int h) {
        if (((++nodes) & 16383) == 0) stopCheck();
        Frame& F = fr[depth];
        int8_t* gg = F.g;
        __m256i cv = F.code;
        int a;
        while ((a = gg[p]) > 0) {
            d ^= (0x3122 >> (a * 4)) & 15;   // shifts = {2,2,1,3}
            int fl = a >> 1;                 // 1 on a mirror: count a hit and flip it
            gg[p] = (int8_t)(a ^ fl);
            cv = _mm256_xor_si256(cv, MV[2 * p + fl]);
            h += fl;
            p += step[d]; d ^= 2;
        }
        if (a < 0) { leaves++; if (h > best) improve(h); return; }
        F.code = cv;
        g = gg; code = (const u32*)&F.code;
        if (cutTest(p, d, h)) { cuts++; return; }
        Frame& C = fr[depth + 1];
        static const int order[3] = {2, 3, 1};
        for (int k = 0; k < 3; k++) {
            int v = order[k];
            memcpy(C.g, gg, sizeof C.g);
            C.g[p] = (int8_t)v;
            C.code = _mm256_xor_si256(cv, AV[4 * p + v]);
            dfs(depth + 1, p, d, h);
        }
    }
};

// ---------------------------------------------------------------- interleaved lanes
// K independent job searches per thread, each an explicit-stack copy of Engine::dfs.
// A lane runs until it needs a cap test, prefetches the eight table lines for both
// tilings and yields; the next lane runs while those lines arrive. Every job's tree,
// node order within the job and node/cut/leaf/test counts are those of Engine::dfs.
struct Job { int col; std::vector<int8_t> grid; int p, d, h; };

template <int NN>
struct Lanes {
    using E = Engine<NN>;
    static constexpr int center = E::center, odd = E::odd;
    E& pre;
    const std::vector<Job>& jobs;
    std::atomic<size_t>& next;
    std::atomic<int>* shared;   // exact mode
    std::atomic<int>* cex;      // summit mode
    int target;
    ll* per;                    // per[col*4 + k] for this worker
    std::atomic<size_t>& doneJobs;
    struct alignas(32) Lane {
        Frame fr[64];
        int P[64], D[64], Hh[64]; int8_t K[64];
        const Table* tab;
        int depth, best, col; bool done;
        ll nodes, cuts, leaves, tests;
    };
    Lane* L; int nl;
    Lanes(E& e, const std::vector<Job>& j, std::atomic<size_t>& nx, std::atomic<int>* sh, std::atomic<int>* cx, int tg, ll* pr, std::atomic<size_t>& dj, int k)
        : pre(e), jobs(j), next(nx), shared(sh), cex(cx), target(tg), per(pr), doneJobs(dj), nl(k) {
        L = new Lane[k];
    }
    ~Lanes() { delete[] L; }
    void improve(Lane& l, int h) {
        l.best = h;
        if (shared) {
            int cur = shared->load();
            while (h > cur && !shared->compare_exchange_weak(cur, h)) {}
            l.best = std::max(l.best, shared->load());
        }
        if (cex) { int cur = cex->load(); while (h > cur && !cex->compare_exchange_weak(cur, h)) {} }
    }
    // Enter a node at l.depth with ray entering p through d. Returns true if a cap test is pending.
    inline bool enter(Lane& l, int p, int d, int h) {
        if (((++l.nodes) & 16383) == 0 && shared) l.best = std::max(l.best, shared->load(std::memory_order_relaxed));
        Frame& F = l.fr[l.depth];
        int8_t* gg = F.g;
        __m256i cv = F.code;
        int a;
        while ((a = gg[p]) > 0) {
            d ^= (0x3122 >> (a * 4)) & 15;
            int fl = a >> 1;
            gg[p] = (int8_t)(a ^ fl);
            cv = _mm256_xor_si256(cv, pre.MV[2 * p + fl]);
            h += fl;
            p += E::step[d]; d ^= 2;
        }
        if (a < 0) { l.leaves++; if (h > l.best) improve(l, h); return false; }
        F.code = cv;
        int dep = l.depth;
        l.P[dep] = p; l.D[dep] = d; l.Hh[dep] = h;
        const Table* tab = (pre.H && gg[center] == 1) ? pre.H : pre.T;
        l.tab = tab;
        pre.code = (const u32*)&F.code;
        if (!(NOPF & 1)) pre.prefetchTiling(p, d, 0, tab);
        if (odd && !(NOPF & 2)) pre.prefetchTiling(p, d, 1, tab);
        return true;
    }
    inline bool descend(Lane& l) {
        int dep = l.depth, p = l.P[dep];
        static const int order[3] = {2, 3, 1};
        int v = order[(int)l.K[dep]];
        Frame& F = l.fr[dep]; Frame& C = l.fr[dep + 1];
        memcpy(C.g, F.g, sizeof C.g);
        C.g[p] = (int8_t)v;
        C.code = _mm256_xor_si256(F.code, pre.AV[4 * p + v]);
        l.depth = dep + 1;
        return enter(l, p, l.D[dep], l.Hh[dep]);
    }
    void tally(Lane& l) {
        ll* a = per + l.col * 4;
        a[0] += l.nodes; a[1] += l.cuts; a[2] += l.leaves; a[3]++;
        if (!shared && l.best != target) { printf("COUNTEREXAMPLE %d\n", l.best); fflush(stdout); }
        size_t dj = ++doneJobs;
        if (dj % 1000 == 0) { printf("sec=%.3f jobs=%zu/%zu best=%d\n", sec(), dj, jobs.size(), shared ? shared->load() : target); fflush(stdout); }
    }
    // 0 = no jobs left, 1 = cap test pending, 2 = job finished at once (terminal root)
    int startJob(Lane& l) {
        size_t i = next.fetch_add(1);
        if (i >= jobs.size()) return 0;
        const Job& j = jobs[i];
        memset(l.fr[0].g, -1, sizeof l.fr[0].g);
        memcpy(l.fr[0].g, j.grid.data(), E::z);
        alignas(32) u32 c[8];
        for (int q = 0; q < 8; q++) c[q] = pre.G.encode(q, l.fr[0].g);
        l.fr[0].code = _mm256_load_si256((const __m256i*)c);
        l.depth = 0; l.col = j.col;
        l.nodes = l.cuts = l.leaves = l.tests = 0;
        l.best = shared ? shared->load() : target;
        return enter(l, j.p, j.d, j.h) ? 1 : 2;
    }
    // The node at l.depth is finished: backtrack until a cap test is pending or no work remains.
    void finished(Lane& l) {
        for (;;) {
            if (l.depth == 0) {
                tally(l);
                for (;;) {
                    int r = startJob(l);
                    if (r == 0) { l.done = true; return; }
                    if (r == 1) return;
                    tally(l);
                }
            }
            l.depth--;
            int dep = l.depth;
            if (++l.K[dep] < 3 && descend(l)) return;
        }
    }
    inline void step(Lane& l) {
        int dep = l.depth;
        Frame& F = l.fr[dep];
        pre.code = (const u32*)&F.code; pre.g = F.g;
        l.tests++;
        int p = l.P[dep], d = l.D[dep], h = l.Hh[dep];
        bool cut = h + pre.fast(p, d, 0, l.tab) <= l.best || (odd && h + pre.fast(p, d, 1, l.tab) <= l.best);
        if (cut) l.cuts++;
        else { l.K[dep] = 0; if (descend(l)) return; }
        finished(l);
    }
    void run() {
        int active = 0;
        for (int k = 0; k < nl; k++) {
            Lane& l = L[k]; l.done = false;
            for (;;) {
                int r = startJob(l);
                if (r == 0) { l.done = true; break; }
                if (r == 1) { active++; break; }
                tally(l);
            }
        }
        while (active > 0) {
            for (int k = 0; k < nl; k++) {
                Lane& l = L[k];
                if (l.done) continue;
                step(l);
                if (l.done) active--;
            }
        }
    }
};

// ---------------------------------------------------------------- drivers
static void setIdle() {
    SetPriorityClass(GetCurrentProcess(), IDLE_PRIORITY_CLASS);
    SetThreadPriority(GetCurrentThread(), THREAD_PRIORITY_IDLE);
}

struct Tables {
    Table* T = nullptr; Table* H = nullptr;
    Tables(int n, bool hollow) {
        double t = sec();
        if (hollow && n % 2 == 1) {
            // build both tables at once on two threads (stack-hungry recursion -> big stacks)
            struct Arg { int n; bool hol; Table* out; };
            Arg a0{n, false, nullptr}, a1{n, true, nullptr};
            auto fn = [](LPVOID p) -> DWORD { Arg* a = (Arg*)p; SetThreadPriority(GetCurrentThread(), THREAD_PRIORITY_IDLE); a->out = new Table(a->n, 0, a->hol); return 0; };
            HANDLE h0 = CreateThread(nullptr, 512u << 20, fn, &a0, STACK_SIZE_PARAM_IS_A_RESERVATION, nullptr);
            HANDLE h1 = CreateThread(nullptr, 512u << 20, fn, &a1, STACK_SIZE_PARAM_IS_A_RESERVATION, nullptr);
            WaitForSingleObject(h0, INFINITE); WaitForSingleObject(h1, INFINITE);
            CloseHandle(h0); CloseHandle(h1);
            T = a0.out; H = a1.out;
        } else {
            T = new Table(n, 0, false);
        }
        printf("tables n=%d hollow=%d setup=%.4f direct=%d largestScore=%d full=%d", n, H != nullptr, sec() - t, T->direct, T->maximum - BASE, T->full);
        if (H) printf(" hollowDirect=%d hollowLargest=%d", H->direct, H->maximum - BASE);
        printf("\n"); fflush(stdout);
    }
};

template <int NN>
static int cmdRun(int n, bool hollow, int incumbent, int seconds, ll maxnodes, bool check) {
    Geo G(n); Tables tb(n, hollow);
    Engine<NN>& E = *new Engine<NN>(G, tb.T, tb.H);
    E.check = check; E.best = incumbent; E.limit = maxnodes;
    double t = sec(), c0 = cpu();
    E.deadline = seconds > 0 ? t + seconds : 0;
    bool done = false;
    try { for (int s = 0; s < (n + 1) / 2; s++) { E.load(G.grid.data()); E.dfs(0, G.cells[s], 0, 0); } done = true; } catch (Stop&) {}
    double el = sec() - t, ce = cpu() - c0;
    printf("n=%d mode=%s check=%d initial=%d done=%s best=%d nodes=%lld cuts=%lld leaves=%lld tests=%lld sec=%.6f Mnodes/s=%.3f cpuSec=%.3f Mnodes/cpu-s=%.3f\n",
           n, hollow ? "hollow" : "bolt", check, incumbent, done ? "true" : "false", E.best, E.nodes, E.cuts, E.leaves, E.tests, el, E.nodes / 1e6 / el, ce, E.nodes / 1e6 / ce);
    if (incumbent > 0) printf("target=%d proved=%s\n", incumbent, done && E.best == incumbent ? "true" : "false");
    if (done && (E.nodes != 3 * (E.nodes - E.leaves - E.cuts) + (n + 1) / 2 || E.best < WITNESS[n])) die("identity/witness");
    if (done) printf("identity=PASS\n");
    return 0;
}


// Exact unpruned top SPLIT levels (Summit.split). Terminal prefixes finish here.
struct Splitter {
    const Geo& G; std::vector<Job>& jobs; int8_t g[96]; int undo[512];
    ll counts[8][4] = {};
    int maxLeaf = 0; int splitDepth;
    Splitter(const Geo& geo, std::vector<Job>& j, int sd) : G(geo), jobs(j), splitDepth(sd) { memcpy(g, G.grid.data(), G.z); }
    void split(int col, int p, int d, int h, int depth) {
        if (depth == splitDepth) { jobs.push_back(Job{col, std::vector<int8_t>(g, g + G.z), p, d, h}); return; }
        int mark = h;
        counts[col][0]++;
        while (g[p] > 0) {
            int a = g[p]; d ^= (0x3122 >> (a * 4)) & 15;
            if (a != 1) { g[p] ^= 1; undo[h++] = p; }
            p += G.step[d]; d ^= 2;
        }
        if (g[p] < 0) { counts[col][2]++; maxLeaf = std::max(maxLeaf, h); }
        else { for (int v = 1; v <= 3; v++) { g[p] = v; split(col, p, d, h, depth + 1); } g[p] = 0; }
        while (h > mark) g[undo[--h]] ^= 1;
    }
};

template <int NN>
static int cmdParallel(int n, bool hollow, int target, int workers, int splitDepth, bool exact, int lanes) {
    if (workers < 1 || workers > 2) die("workers must be 1 or 2 (CPU cap)");
    Geo G(n);
    printf("n=%d mode=%s %s=%d workers=%d split=%d lanes=%d\n", n, hollow ? "hollow" : "bolt", exact ? "exact" : "target", exact ? 0 : target, workers, splitDepth, lanes);
    Tables tb(n, hollow);
    std::vector<Job> jobs;
    Splitter sp(G, jobs, splitDepth);
    int roots = (n + 1) / 2;
    for (int i = 0; i < roots; i++) sp.split(i, G.cells[i], 0, 0, 0);
    std::atomic<int> shared(exact ? sp.maxLeaf : 0);
    std::atomic<int> cex(0);
    if (!exact && sp.maxLeaf > target) { printf("counterexample in split: %d\n", sp.maxLeaf); return 2; }
    printf("setup=%.4f jobs=%zu\n", sec(), jobs.size()); fflush(stdout);
    std::atomic<size_t> next(0);
    std::vector<std::array<ll, 4>> per(workers * 8);
    for (auto& a : per) a.fill(0);
    std::atomic<size_t> doneJobs(0);
    std::atomic<bool> aborted(false);
    double deadlineAt = getenv("TURBO_DEADLINE") ? sec() + atof(getenv("TURBO_DEADLINE")) : 0;  // wall-clock cap; aborts = inconclusive
    if (deadlineAt > 0 && lanes > 0) { printf("deadline requires lanes=0; using recursive engine\n"); lanes = 0; }
    auto work = [&](int wid) {
        SetThreadPriority(GetCurrentThread(), THREAD_PRIORITY_IDLE);
        Engine<NN>* E = new Engine<NN>(G, tb.T, tb.H);
        if (exact) E->shared = &shared; else { E->counterexample = &cex; }
        if (lanes > 0) {
            std::vector<ll> pc(32, 0);
            Lanes<NN> LN(*E, jobs, next, exact ? &shared : nullptr, exact ? nullptr : &cex, target, pc.data(), doneJobs, lanes);
            LN.run();
            for (int c = 0; c < 8; c++) for (int q = 0; q < 4; q++) per[wid * 8 + c][q] += pc[c * 4 + q];
            delete E; return;
        }
        for (size_t i; !aborted && (i = next.fetch_add(1)) < jobs.size();) {
            const Job& j = jobs[i];
            E->load(j.grid.data());
            E->nodes = E->cuts = E->leaves = E->tests = 0;
            E->best = exact ? shared.load() : target;
            E->deadline = deadlineAt;
            try { E->dfs(0, j.p, j.d, j.h); } catch (Stop&) { aborted = true; break; }
            if (!exact && E->best != target) { printf("COUNTEREXAMPLE %d\n", E->best); fflush(stdout); }
            auto& a = per[wid * 8 + j.col];
            a[0] += E->nodes; a[1] += E->cuts; a[2] += E->leaves; a[3]++;
            size_t dj = ++doneJobs;
            if (dj % 1000 == 0) { printf("sec=%.3f jobs=%zu/%zu best=%d\n", sec(), dj, jobs.size(), exact ? shared.load() : target); fflush(stdout); }
        }
        delete E;
    };
    double t = sec(), c0 = cpu();
    std::vector<std::thread> th;
    for (int k = 0; k < workers; k++) th.emplace_back(work, k);
    for (auto& x : th) x.join();
    double el = sec() - t, ce = cpu() - c0;
    ll total = 0, jobsDone = 0;
    bool ok = true;
    for (int c = 0; c < roots; c++) {
        ll a[4] = {sp.counts[c][0], sp.counts[c][1], sp.counts[c][2], 0};
        for (int k = 0; k < workers; k++) for (int q = 0; q < 4; q++) a[q] += per[k * 8 + c][q];
        bool id = a[0] == 3 * (a[0] - a[1] - a[2]) + 1;
        ok &= id;
        jobsDone += a[3]; total += a[0];
        printf("col=%d nodes=%lld cuts=%lld leaves=%lld jobs=%lld identity=%s\n", c, a[0], a[1], a[2], a[3], id ? "PASS" : "FAIL");
    }
    if (aborted) { ok = false; printf("deadline reached: INCONCLUSIVE (partial counts above)\n"); }
    if ((size_t)jobsDone != jobs.size()) { ok = false; printf("job coverage FAIL (%lld of %zu jobs)\n", jobsDone, jobs.size()); }
    if (exact) {
        printf("done=%s exact=%d nodes=%lld jobs=%lld searchSec=%.3f Mnodes/s=%.3f cpuSec=%.3f Mnodes/cpu-s=%.3f wallIncludingSetup=%.3f\n", ok ? "true" : "false", shared.load(), total, jobsDone, el, total / 1e6 / el, ce, total / 1e6 / ce, sec());
    } else {
        bool proved = ok && cex.load() <= target;
        printf("done=%s proved=%s upper=%d nodes=%lld jobs=%lld searchSec=%.3f Mnodes/s=%.3f cpuSec=%.3f Mnodes/cpu-s=%.3f wallIncludingSetup=%.3f\n", ok ? "true" : "false", proved ? "true" : "false", target, total, jobsDone, el, total / 1e6 / el, ce, total / 1e6 / ce, sec());
        if (cex.load() > target) printf("COUNTEREXAMPLE best leaf=%d\n", cex.load());
    }
    return ok ? 0 : 1;
}

int main(int argc, char** argv) {
    setIdle();
    setvbuf(stdout, nullptr, _IOLBF, 1 << 16);
    if (argc < 3) { fprintf(stderr, "usage: see header\n"); return 1; }
    std::string cmd = argv[1];
    int n = atoi(argv[2]);
    bool hollow = argc > 3 && std::string(argv[3]) == "hollow";
    if (cmd == "run") {
        int inc = atoi(argv[4]), secs = atoi(argv[5]);
        ll mx = argc > 6 ? atoll(argv[6]) : 0;
        bool chk = argc > 7 && std::string(argv[7]) == "check";
        switch (n) { case 3: return cmdRun<3>(n, hollow, inc, secs, mx, chk); case 4: return cmdRun<4>(n, hollow, inc, secs, mx, chk);
            case 5: return cmdRun<5>(n, hollow, inc, secs, mx, chk); case 6: return cmdRun<6>(n, hollow, inc, secs, mx, chk);
            case 7: return cmdRun<7>(n, hollow, inc, secs, mx, chk); default: die("n"); }
    }
    if (cmd == "summit" || cmd == "exact") {
        bool ex = cmd == "exact";
        int target = ex ? 0 : atoi(argv[4]), workers = atoi(argv[ex ? 4 : 5]);
        int split = argc > (ex ? 5 : 6) ? atoi(argv[ex ? 5 : 6]) : 8;
        int lanes = argc > (ex ? 6 : 7) ? atoi(argv[ex ? 6 : 7]) : 0;  // 0 = recursive engine (fastest measured)
        switch (n) { case 3: return cmdParallel<3>(n, hollow, target, workers, split, ex, lanes); case 4: return cmdParallel<4>(n, hollow, target, workers, split, ex, lanes);
            case 5: return cmdParallel<5>(n, hollow, target, workers, split, ex, lanes); case 6: return cmdParallel<6>(n, hollow, target, workers, split, ex, lanes);
            case 7: return cmdParallel<7>(n, hollow, target, workers, split, ex, lanes); default: die("n"); }
    }
    fprintf(stderr, "unknown command\n");
    return 1;
}
