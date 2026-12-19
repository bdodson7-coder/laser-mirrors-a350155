// Self-similar ring search with a concrete core.
// Board_L = R_{m+2L}( ... R_{m+2}(K) ...) where every ring uses the SAME parametric pattern:
// classes = 4 corners + per side {pos1, pos2, centre, pos-2, pos-1} (pos counted from the corner,
// centre only for odd sizes); all other ring cells empty.  The pattern is decided lazily while
// simulating the main pass (entry T0) of Board_L.  Objective: maximise score(Board_L).
// usage: paramring m L K_rows(joined by '|') [threshold]
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <ctime>
#include <windows.h>
typedef unsigned char u8;
static int m, L, N, P, NC;
static int stepv[4];
static int cls[2048];        // class id of each board cell (-1 = fixed)
static u8 pat[32];           // pattern value per class (4 = undecided)
static long long nodes = 0, leaves = 0;
static int best = -1, thr = 0;
static double t0;
static inline int idx(int r, int c) { return (r + 1) * P + (c + 1); }
static const char* cname(int k) {
    static char buf[16];
    if (k < 4) { const char* cn[4] = {"TL", "TR", "BL", "BR"}; return cn[k]; }
    int s = (k - 4) / 5, p = (k - 4) % 5;
    const char* sn = "TBLR"; const char* pn[5] = {"1", "2", "c", "-2", "-1"};
    snprintf(buf, 16, "%c%s", sn[s], pn[p]); return buf;
}
static void report(int hits) {
    printf("[%.0fs] score=%d pattern:", (double)clock() / CLOCKS_PER_SEC - t0, hits);
    for (int k = 0; k < 24; k++) if (pat[k] != 4 && pat[k] != 0) printf(" %s=%c", cname(k), pat[k] == 2 ? '\\' : '/');
    printf("\n"); fflush(stdout);
}
static void dfs(const u8* bin, int pos, int dir, int hits) {
    u8 b[2048];
    memcpy(b, bin, NC);
    nodes++;
    if ((nodes & ((1LL << 26) - 1)) == 0) { printf("  ... nodes=%.3e leaves=%.3e best=%d t=%.0fs\n", (double)nodes, (double)leaves, best, (double)clock() / CLOCKS_PER_SEC - t0); fflush(stdout); }
    for (;;) {
        u8 v = b[pos];
        if (v == 1) { leaves++; if (hits > best) { best = hits; report(hits); } else if (hits >= thr && thr > 0) report(hits); return; }
        if (v == 4) {
            int k = cls[pos];
            static const u8 ch[3] = {0, 2, 3};
            for (int q = 0; q < 3; q++) {
                pat[k] = ch[q];
                // set all undecided cells of class k (they are untouched so far)
                u8 b2[2048]; memcpy(b2, b, NC);
                for (int i = 0; i < NC; i++) if (cls[i] == k && b2[i] == 4) b2[i] = ch[q];
                dfs(b2, pos, dir, hits);
            }
            pat[k] = 4; return;
        }
        if (v >= 2) { dir ^= (v == 2 ? 2 : 3); b[pos] ^= 1; hits++; }
        pos += stepv[dir];
    }
}
int main(int argc, char** argv) {
    SetPriorityClass(GetCurrentProcess(), IDLE_PRIORITY_CLASS);
    m = atoi(argv[1]); L = atoi(argv[2]); const char* K = argv[3]; thr = argc > 4 ? atoi(argv[4]) : 0;
    N = m + 2 * L; P = N + 2; NC = P * P;
    stepv[0] = P; stepv[1] = -P; stepv[2] = 1; stepv[3] = -1;
    u8 b[2048];
    for (int i = 0; i < NC; i++) { b[i] = 1; cls[i] = -1; }
    for (int r = 0; r < N; r++) for (int c = 0; c < N; c++) b[idx(r, c)] = 0;
    for (int lev = 0; lev < L; lev++) {
        int o = lev, n = N - 2 * lev;
        auto setc = [&](int r, int c, int k) { b[idx(r + o, c + o)] = 4; cls[idx(r + o, c + o)] = k; };
        setc(0, 0, 0); setc(0, n - 1, 1); setc(n - 1, 0, 2); setc(n - 1, n - 1, 3);
        for (int s = 0; s < 4; s++) {
            int posv[5] = {1, 2, (n % 2) ? (n - 1) / 2 : -100, n - 3, n - 2};
            for (int p = 0; p < 5; p++) {
                int q = posv[p]; if (q < 1 || q > n - 2) continue;
                if (p == 2 && (q == 1 || q == 2 || q == n - 3 || q == n - 2)) continue;  // centre coincides
                int k = 4 + s * 5 + p;
                if (s == 0) setc(0, q, k); else if (s == 1) setc(n - 1, q, k); else if (s == 2) setc(q, 0, k); else setc(q, n - 1, k);
            }
        }
    }
    // core
    int r = 0, c = 0;
    for (const char* p = K; *p; p++) {
        if (*p == '|') { r++; c = 0; continue; }
        b[idx(r + L, c + L)] = (*p == '\\') ? 2 : (*p == '/') ? 3 : 0; c++;
    }
    for (int k = 0; k < 32; k++) pat[k] = 4;
    t0 = (double)clock() / CLOCKS_PER_SEC;
    dfs(b, idx(0, 0), 0, 0);
    printf("DONE m=%d L=%d nodes=%lld leaves=%lld best=%d time=%.1fs\n", m, L, nodes, leaves, best, (double)clock() / CLOCKS_PER_SEC - t0);
}
