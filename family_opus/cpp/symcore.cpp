// Exhaustive lazy DFS over m x m boards (entry top of col 0 going down).  At each leaf check
// whether the final state S1 equals g(S0) for a dihedral map g (with the correct mirror-char
// action), and record the best score per (g, exit port).  g in {R90cw, R90ccw, R180, UD, LR, TR, ATR}.
// Mirror chars: rotations by 90 swap '\\' and '/', R180 keeps, UD/LR swap, TR/ATR keep.
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <ctime>
#include <map>
#include <string>
#include <windows.h>
typedef unsigned char u8;
static int m, S, NC;
static int stepv[4];
static u8 init_[256];
static long long nodes = 0, leaves = 0;
static double t0;
static const char* gname[7] = {"R90cw", "R90ccw", "R180", "UD", "LR", "TR", "ATR"};
static std::map<std::string, std::pair<int, std::string>> best;
static int histG[7];
static inline u8 chmap(int g, u8 v) {
    if (v < 2) return v;
    bool swap = (g == 0 || g == 1 || g == 3 || g == 4);
    return swap ? (v ^ 1) : v;
}
// image position of (r,c) under g (0-based core coords)
static inline void gpos(int g, int r, int c, int* rr, int* cc) {
    switch (g) {
        case 0: *rr = c; *cc = m - 1 - r; break;          // rotate clockwise
        case 1: *rr = m - 1 - c; *cc = r; break;          // counter-clockwise
        case 2: *rr = m - 1 - r; *cc = m - 1 - c; break;
        case 3: *rr = m - 1 - r; *cc = c; break;
        case 4: *rr = r; *cc = m - 1 - c; break;
        case 5: *rr = c; *cc = r; break;
        default: *rr = m - 1 - c; *cc = m - 1 - r; break;
    }
}
static void leaf(const u8* fin, int pos, int dir, int hits) {
    leaves++;
    u8 s0[64], s1[64];
    for (int r = 0; r < m; r++) for (int c = 0; c < m; c++) {
        u8 a = init_[(r + 1) * S + c + 1]; s0[r * m + c] = a == 4 ? 0 : a;
        u8 b = fin[(r + 1) * S + c + 1]; s1[r * m + c] = b == 4 ? 0 : b;
    }
    int er = pos / S - 1, ec = pos % S - 1;
    char ex[16];
    if (er < 0) snprintf(ex, 16, "T%d", ec); else if (er >= m) snprintf(ex, 16, "B%d", ec);
    else if (ec < 0) snprintf(ex, 16, "L%d", er); else snprintf(ex, 16, "R%d", er);
    for (int g = 0; g < 7; g++) {
        bool ok = true;
        for (int r = 0; r < m && ok; r++) for (int c = 0; c < m; c++) {
            int rr, cc; gpos(g, r, c, &rr, &cc);
            if (s1[rr * m + cc] != chmap(g, s0[r * m + c])) { ok = false; break; }
        }
        if (!ok) continue;
        histG[g]++;
        std::string key = std::string(gname[g]) + " exit " + ex;
        auto it = best.find(key);
        if (it == best.end() || hits > it->second.first) {
            std::string b;
            for (int r = 0; r < m; r++) { for (int c = 0; c < m; c++) { u8 v = s0[r * m + c]; b += v == 2 ? '\\' : v == 3 ? '/' : '.'; } if (r < m - 1) b += '|'; }
            best[key] = std::make_pair(hits, b);
        }
    }
}
static void dfs(const u8* bin, int pos, int dir, int hits) {
    u8 b[256];
    memcpy(b, bin, NC);
    nodes++;
    if ((nodes & ((1LL << 30) - 1)) == 0) { printf("  ... nodes=%.3e t=%.0fs\n", (double)nodes, (double)clock() / CLOCKS_PER_SEC - t0); fflush(stdout); }
    for (;;) {
        u8 v = b[pos];
        if (v == 1) { leaf(b, pos, dir, hits); return; }
        if (v == 4) {
            static const u8 ch[3] = {0, 2, 3};
            for (int k = 0; k < 3; k++) { b[pos] = ch[k]; init_[pos] = ch[k]; dfs(b, pos, dir, hits); }
            init_[pos] = 4; return;
        }
        if (v >= 2) { dir ^= (v == 2 ? 2 : 3); b[pos] ^= 1; hits++; }
        pos += stepv[dir];
    }
}
int main(int argc, char** argv) {
    SetPriorityClass(GetCurrentProcess(), IDLE_PRIORITY_CLASS);
    m = atoi(argv[1]); int col = argc > 2 ? atoi(argv[2]) : 0;
    S = m + 2; NC = S * S;
    stepv[0] = S; stepv[1] = -S; stepv[2] = 1; stepv[3] = -1;
    u8 b[256];
    for (int i = 0; i < NC; i++) { b[i] = 1; init_[i] = 1; }
    for (int r = 1; r <= m; r++) for (int c = 1; c <= m; c++) { b[r * S + c] = 4; init_[r * S + c] = 4; }
    t0 = (double)clock() / CLOCKS_PER_SEC;
    dfs(b, 1 * S + 1 + col, 0, 0);
    printf("DONE m=%d col=%d nodes=%lld leaves=%lld\n", m, col, nodes, leaves);
    for (int g = 0; g < 7; g++) printf("  %s: %d leaves\n", gname[g], histG[g]);
    for (auto& kv : best) if (kv.second.first >= 10) printf("  %-22s best=%4d  %s\n", kv.first.c_str(), kv.second.first, kv.second.second.c_str());
}
