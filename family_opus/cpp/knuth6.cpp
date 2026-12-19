// Knuth estimator for the size of the lazy DFS tree used by core_search (m x m board, entry T0).
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <random>
typedef unsigned char u8;
int main(int argc, char** argv) {
    int m = atoi(argv[1]); long long probes = atoll(argv[2]);
    int S = m + 2, NC = S * S; int stepv[4] = {S, -S, 1, -1};
    std::mt19937_64 rng(12345);
    double sumNodes = 0, sumLeaves = 0;
    for (long long p = 0; p < probes; p++) {
        u8 b[256];
        for (int i = 0; i < NC; i++) b[i] = 1;
        for (int r = 1; r <= m; r++) for (int c = 1; c <= m; c++) b[r * S + c] = 4;
        int pos = S + 1, dir = 0; double w = 1, nodes = 1;
        for (;;) {
            u8 v = b[pos];
            if (v == 1) break;
            if (v == 4) { int k = rng() % 3; static const u8 ch[3] = {0, 2, 3}; b[pos] = ch[k]; w *= 3; nodes += w; continue; }
            if (v >= 2) { dir ^= (v == 2 ? 2 : 3); b[pos] ^= 1; }
            pos += stepv[dir];
        }
        sumNodes += nodes; sumLeaves += w;
    }
    printf("m=%d est nodes=%.3e leaves=%.3e\n", m, sumNodes / probes, sumLeaves / probes);
}
