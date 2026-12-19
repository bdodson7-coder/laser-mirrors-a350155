// Lazy DFS over the m x m core cells of the board R^k(K), where R is the Kamenetsky-Butin 2022
// ring (applied k times) and K is a free core.  The beam enters the outer board at T0 (top of
// column 0, moving down).  Reports the best score and the core.  All ring cells are fixed.
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <ctime>
#include <windows.h>
typedef unsigned char u8;
static int m, k, N, P, NC;
static int stepv[4];
static u8 init_[1024];
static long long nodes = 0, leaves = 0;
static int best = -1;
static int hist[1 << 16];
static double t0;
static inline int idx(int r, int c) { return (r + 1) * P + (c + 1); }
static void leaf(int hits) {
    leaves++;
    if (hits < (1 << 16)) hist[hits]++;
    if (hits > best) {
        best = hits;
        printf("[%.0fs] best=%d core:", (double)clock() / CLOCKS_PER_SEC - t0, hits);
        for (int r = 0; r < m; r++) { putchar(' '); for (int c = 0; c < m; c++) { u8 v = init_[idx(r + k, c + k)]; putchar(v == 2 ? '\\' : v == 3 ? '/' : v == 4 ? '?' : '.'); } }
        putchar('\n'); fflush(stdout);
    }
}
static void dfs(const u8* bin, int pos, int dir, int hits) {
    u8 b[1024];
    memcpy(b, bin, NC);
    nodes++;
    if ((nodes & ((1LL << 28) - 1)) == 0) { printf("  ... nodes=%.3e leaves=%.3e best=%d t=%.0fs\n", (double)nodes, (double)leaves, best, (double)clock() / CLOCKS_PER_SEC - t0); fflush(stdout); }
    for (;;) {
        u8 v = b[pos];
        if (v == 1) { leaf(hits); return; }
        if (v == 4) {
            static const u8 ch[3] = {0, 2, 3};
            for (int q = 0; q < 3; q++) { b[pos] = ch[q]; init_[pos] = ch[q]; dfs(b, pos, dir, hits); }
            init_[pos] = 4; return;
        }
        if (v >= 2) { dir ^= (v == 2 ? 2 : 3); b[pos] ^= 1; hits++; }
        pos += stepv[dir];
    }
}
int main(int argc, char** argv) {
    SetPriorityClass(GetCurrentProcess(), IDLE_PRIORITY_CLASS);
    m = atoi(argv[1]); k = atoi(argv[2]);
    N = m + 2 * k; P = N + 2; NC = P * P;
    stepv[0] = P; stepv[1] = -P; stepv[2] = 1; stepv[3] = -1;
    u8 b[1024];
    for (int i = 0; i < NC; i++) b[i] = 1;
    for (int r = 0; r < N; r++) for (int c = 0; c < N; c++) b[idx(r, c)] = 0;
    for (int lev = 0; lev < k; lev++) {
        int o = lev, n = N - 2 * lev;   // ring of the n-board at offset o
        int bs[6][2] = {{0, 0}, {0, 1}, {0, n - 2}, {0, n - 1}, {n - 1, 0}, {n - 1, 1}};
        for (auto& q : bs) b[idx(q[0] + o, q[1] + o)] = 2;
        b[idx(n - 1 + o, n - 2 + o)] = 3; b[idx(n - 1 + o, n - 1 + o)] = 3;
    }
    for (int r = 0; r < m; r++) for (int c = 0; c < m; c++) b[idx(r + k, c + k)] = 4;
    memcpy(init_, b, NC);
    t0 = (double)clock() / CLOCKS_PER_SEC;
    dfs(b, idx(0, 0), 0, 0);
    printf("DONE m=%d k=%d nodes=%lld leaves=%lld best=%d time=%.1fs\n", m, k, nodes, leaves, best, (double)clock() / CLOCKS_PER_SEC - t0);
    int shown = 0;
    for (int h = (1 << 16) - 1; h >= 0 && shown < 10; h--) if (hist[h]) { printf("  %d : %d\n", h, hist[h]); shown++; }
}
