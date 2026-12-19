// Knuth estimate of the lazy free t-thick ring DFS (ringfree_conc) tree size, per entry port and total.
// usage: knuth_ring t K_rows probes
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <random>
#include <windows.h>
typedef unsigned char u8;
static int m, t, N, P, NC; static int stepv[4];
static inline int idx(int r, int c) { return (r + 1) * P + (c + 1); }
int main(int argc, char** argv) {
    SetPriorityClass(GetCurrentProcess(), IDLE_PRIORITY_CLASS);
    t = atoi(argv[1]); const char* K = argv[2]; int probes = atoi(argv[3]);
    m = 0; for (const char* p = K; *p && *p != '|'; p++) m++;
    N = m + 2 * t; P = N + 2; NC = P * P;
    stepv[0] = P; stepv[1] = -P; stepv[2] = 1; stepv[3] = -1;
    u8 b0[4096];
    for (int i = 0; i < NC; i++) b0[i] = 1;
    for (int r = 0; r < N; r++) for (int c = 0; c < N; c++) b0[idx(r, c)] = 4;
    int r = 0, c = 0;
    for (const char* p = K; *p; p++) { if (*p == '|') { r++; c = 0; continue; } b0[idx(r + t, c + t)] = (*p == '\\') ? 2 : (*p == '/') ? 3 : 0; c++; }
    std::mt19937_64 rng(12345);
    double total = 0; int maxh = 0;
    for (int side = 0; side < 4; side++) for (int k = 0; k < N; k++) {
        double est = 0;
        for (int pr = 0; pr < probes; pr++) {
            u8 b[4096]; memcpy(b, b0, NC);
            int pos, dir;
            if (side == 0) { pos = idx(0, k); dir = 0; } else if (side == 1) { pos = idx(N - 1, k); dir = 1; }
            else if (side == 2) { pos = idx(k, 0); dir = 2; } else { pos = idx(k, N - 1); dir = 3; }
            double w = 1, nodes = 1; int hits = 0;
            for (;;) {
                u8 v = b[pos];
                if (v == 1) break;
                if (v == 4) { static const u8 ch[3] = {0, 2, 3}; b[pos] = ch[rng() % 3]; w *= 3; nodes += w; continue; }
                if (v >= 2) { dir ^= (v == 2 ? 2 : 3); b[pos] ^= 1; hits++; }
                pos += stepv[dir];
            }
            if (hits > maxh) maxh = hits;
            est += nodes;
        }
        total += est / probes;
    }
    printf("t=%d m=%d N=%d est_nodes=%.3e (probe max hits %d)\n", t, m, N, total, maxh);
}
