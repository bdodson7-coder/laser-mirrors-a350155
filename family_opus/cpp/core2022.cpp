// Exhaustive lazy-DFS over m x m cores (beam enters top of col 0 going down) that are
// compatible with the Kamenetsky-Butin 2022 doubling ring:
//   M : S0, enter T0 (down)        -> exit bottom of col m-1 (down), state S1
//   B : S1, enter bottom col 0 (up) -> exit top of col m-1 (up),     state S0
//   C : S1, enter top col m-1 (down)-> exit bottom of col 0 (down),  state S0
// Ranks compatible cores by the asymptotic family constant
//   3A = 3c + 2rB + rC + 24     (c_k = A*4^k - 4k - (2rB+rC+24)/3 under repeated wrapping)
// Optional argv[2] = first-decision prefix string over {0,1,2} ('.','\\','/') to split work.
// Runs single-threaded at IDLE priority.
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <ctime>
#include <windows.h>
typedef unsigned char u8;
static int m, S, NC;
static int stepv[4];
static u8 init_[256];
static long long nodes = 0, leaves = 0, okCount = 0;
static int best3A = -1, bestC = -1;
static double t0;
static const char* prefix = "";
static int prefLen = 0, depthDecided = 0;
static FILE* dumpF;
static int dumpMin3A;
static int hist[8192];

static double now() { return (double)clock() / CLOCKS_PER_SEC; }

static void boardStr(const u8* b, char* out) {
    int k = 0;
    for (int r = 1; r <= m; r++) {
        for (int c = 1; c <= m; c++) { u8 v = b[r * S + c]; out[k++] = v == 2 ? '\\' : v == 3 ? '/' : '.'; }
        if (r < m) out[k++] = '|';
    }
    out[k] = 0;
}

static bool runReset(const u8* s1, const u8* s0, int pos, int dir, int exitPos, int exitDir, int* hout) {
    u8 b[256];
    memcpy(b, s1, NC);
    int h = 0;
    while (b[pos] != 1) {
        u8 v = b[pos];
        if (v >= 2) { dir ^= (v == 2 ? 2 : 3); b[pos] ^= 1; h++; if (h > 4000) return false; }
        pos += stepv[dir];
    }
    *hout = h;
    if (pos != exitPos || dir != exitDir) return false;
    return memcmp(b, s0, NC) == 0;
}

static void leaf(const u8* fin, int pos, int dir, int hits) {
    leaves++;
    if (!(pos == (m + 1) * S + m && dir == 0)) return;
    u8 s0[256], s1[256];
    for (int i = 0; i < NC; i++) { s0[i] = init_[i] == 4 ? 0 : init_[i]; s1[i] = fin[i] == 4 ? 0 : fin[i]; }
    int hB, hC;
    if (!runReset(s1, s0, m * S + 1, 1, m, 1, &hB)) return;
    if (!runReset(s1, s0, 1 * S + m, 0, (m + 1) * S + 1, 0, &hC)) return;
    okCount++;
    int t = 3 * hits + 2 * hB + hC + 24;
    if (t < 8192) hist[t]++;
    if (hits > bestC) bestC = hits;
    if (t >= dumpMin3A || t > best3A) {
        char s[512]; boardStr(s0, s);
        fprintf(dumpF, "3A=%d c=%d rB=%d rC=%d %s\n", t, hits, hB, hC, s); fflush(dumpF);
    }
    if (t > best3A) {
        best3A = t;
        printf("[%.0fs] new best 3A=%d (A=%.3f) c=%d rB=%d rC=%d\n", now() - t0, t, t / 3.0, hits, hB, hC);
        fflush(stdout);
    }
}

static void dfs(const u8* bin, int pos, int dir, int hits, int depth) {
    u8 b[256];
    memcpy(b, bin, NC);
    nodes++;
    if ((nodes & ((1LL << 30) - 1)) == 0) {
        printf("  ... nodes=%.3e leaves=%.3e ok=%lld best3A=%d bestC=%d t=%.0fs\n",
               (double)nodes, (double)leaves, okCount, best3A, bestC, now() - t0);
        fflush(stdout);
    }
    for (;;) {
        u8 v = b[pos];
        if (v == 1) { leaf(b, pos, dir, hits); return; }
        if (v == 4) {
            static const u8 ch[3] = {0, 2, 3};
            int k0 = 0, k1 = 3;
            if (depth < prefLen) { k0 = prefix[depth] - '0'; k1 = k0 + 1; }
            for (int k = k0; k < k1; k++) {
                b[pos] = ch[k]; init_[pos] = ch[k];
                dfs(b, pos, dir, hits, depth + 1);
            }
            init_[pos] = 4;
            return;
        }
        if (v >= 2) { dir ^= (v == 2 ? 2 : 3); b[pos] ^= 1; hits++; }
        pos += stepv[dir];
    }
}

int main(int argc, char** argv) {
    SetPriorityClass(GetCurrentProcess(), IDLE_PRIORITY_CLASS);
    m = argc > 1 ? atoi(argv[1]) : 5;
    if (argc > 2 && strcmp(argv[2], "-") != 0) { prefix = argv[2]; prefLen = (int)strlen(prefix); }
    const char* dumpName = argc > 3 ? argv[3] : "core2022_dump.txt";
    dumpMin3A = argc > 4 ? atoi(argv[4]) : 0;
    dumpF = fopen(dumpName, "w");
    S = m + 2; NC = S * S;
    stepv[0] = S; stepv[1] = -S; stepv[2] = 1; stepv[3] = -1;
    u8 b[256];
    for (int i = 0; i < NC; i++) { b[i] = 1; init_[i] = 1; }
    for (int r = 1; r <= m; r++) for (int c = 1; c <= m; c++) { b[r * S + c] = 4; init_[r * S + c] = 4; }
    t0 = now();
    dfs(b, 1 * S + 1, 0, 0, 0);
    printf("DONE m=%d prefix=%s nodes=%lld leaves=%lld compatible=%lld best3A=%d bestC=%d time=%.1fs\n",
           m, prefix, nodes, leaves, okCount, best3A, bestC, now() - t0);
    printf("top 3A values:\n");
    int shown = 0;
    for (int h = 8191; h >= 0 && shown < 12; h--) if (hist[h]) { printf("  3A=%d : %d\n", h, hist[h]); shown++; }
    fclose(dumpF);
    return 0;
}
