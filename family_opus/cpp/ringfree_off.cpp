// Free frame around a CONCRETE core placed at offset (r0,c0) inside an NxN board; every other cell free.
// Exhaustive lazy DFS over the free cells along the beam, all 4N entry ports.
// usage: ringfree_off N r0 c0 K_rows('|'-joined)
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <ctime>
#include <windows.h>
typedef unsigned char u8;
static int m, N, P, NC; static int stepv[4];
static u8 init_[4096];
static long long nodes = 0; static int best = -1; static double t0; static int curSide, curK;
static u8 bestB[4096]; static int bestSide, bestK;
static inline int idx(int r, int c) { return (r + 1) * P + (c + 1); }
static void dfs(const u8* bin, int pos, int dir, int hits) {
    u8 b[4096]; memcpy(b, bin, NC); nodes++;
    for (;;) {
        u8 v = b[pos];
        if (v == 1) { if (hits > best) { best = hits; memcpy(bestB, init_, NC); bestSide = curSide; bestK = curK; } return; }
        if (v == 4) { static const u8 ch[3] = {0, 2, 3}; for (int q = 0; q < 3; q++) { b[pos] = ch[q]; init_[pos] = ch[q]; dfs(b, pos, dir, hits); } init_[pos] = 4; return; }
        if (v >= 2) { dir ^= (v == 2 ? 2 : 3); b[pos] ^= 1; hits++; }
        pos += stepv[dir];
    }
}
int main(int argc, char** argv) {
    SetPriorityClass(GetCurrentProcess(), IDLE_PRIORITY_CLASS);
    N = atoi(argv[1]); int r0 = atoi(argv[2]), c0 = atoi(argv[3]); const char* K = argv[4];
    m = 0; for (const char* p = K; *p && *p != '|'; p++) m++;
    P = N + 2; NC = P * P; stepv[0] = P; stepv[1] = -P; stepv[2] = 1; stepv[3] = -1;
    u8 b[4096]; for (int i = 0; i < NC; i++) b[i] = 1;
    for (int r = 0; r < N; r++) for (int c = 0; c < N; c++) b[idx(r, c)] = 4;
    int r = 0, c = 0;
    for (const char* p = K; *p; p++) { if (*p == '|') { r++; c = 0; continue; } if (*p == '\r' || *p == '\n') continue; b[idx(r + r0, c + c0)] = (*p == '\\') ? 2 : (*p == '/') ? 3 : 0; c++; }
    t0 = (double)clock() / CLOCKS_PER_SEC;
    for (curSide = 0; curSide < 4; curSide++) for (curK = 0; curK < N; curK++) {
        int pos, dir;
        if (curSide == 0) { pos = idx(0, curK); dir = 0; } else if (curSide == 1) { pos = idx(N - 1, curK); dir = 1; }
        else if (curSide == 2) { pos = idx(curK, 0); dir = 2; } else { pos = idx(curK, N - 1); dir = 3; }
        memcpy(init_, b, NC); dfs(b, pos, dir, 0);
    }
    printf("DONE N=%d off=(%d,%d) m=%d nodes=%lld best=%d entry=%c%d time=%.1fs board=", N, r0, c0, m, nodes, best, "TBLR"[bestSide], bestK, (double)clock() / CLOCKS_PER_SEC - t0);
    for (int r = 0; r < N; r++) { for (int c = 0; c < N; c++) { u8 w = bestB[idx(r, c)]; putchar(w == 2 ? '\\' : w == 3 ? '/' : '.'); } if (r < N - 1) putchar('|'); }
    putchar('\n');
}
