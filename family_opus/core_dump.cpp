// Exhaustive lazy-DFS search for m x m cores compatible with the 2022 doubling ring.
// Interface: main pass M enters top of col 0 going down and must exit bottom of col m-1
// going down (S0 -> S1).  Resets: from S1, entering bottom of col 0 going up must exit top
// of col m-1 going up restoring S0 (B); entering top of col m-1 going down must exit bottom of
// col 0 going down restoring S0 (C).  Cells never visited by M are taken to be empty.
// Runs single-threaded at IDLE priority.
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <ctime>
#include <windows.h>
typedef unsigned char u8;
static int m, S, T, NC;
static int stepv[4];
static u8 init_[256];
static long long nodes = 0, leaves = 0, leavesBR = 0, okCount = 0;
static int bestBR = -1, bestOK = -1, bestAny = -1;
static u8 bestOKboard[256];
static double t0;
static FILE* dumpF = 0; static int dumpMin = 0;
static int histOK[4096];

static double now() { return (double)clock() / CLOCKS_PER_SEC; }

static void printBoard(const u8* b) {
    for (int r = 1; r <= m; r++) {
        for (int c = 1; c <= m; c++) {
            u8 v = b[r * S + c];
            putchar(v == 2 ? '\\' : v == 3 ? '/' : '.');
        }
        putchar('\n');
    }
}

static bool runReset(const u8* s1, const u8* s0, int pos, int dir, int exitPos, int exitDir, int* hout) {
    u8 b[256];
    memcpy(b, s1, NC);
    int h = 0;
    while (b[pos] != 1) {
        u8 v = b[pos];
        if (v >= 2) { dir ^= (v == 2 ? 2 : 3); b[pos] ^= 1; h++; }
        pos += stepv[dir];
    }
    *hout = h;
    if (pos != exitPos || dir != exitDir) return false;
    return memcmp(b, s0, NC) == 0;
}

static void leaf(const u8* fin, int pos, int dir, int hits) {
    leaves++;
    if (hits > bestAny) bestAny = hits;
    if (!(pos == (m + 1) * S + m && dir == 0)) return;
    leavesBR++;
    if (hits > bestBR) bestBR = hits;
    u8 s0[256], s1[256];
    for (int i = 0; i < NC; i++) { s0[i] = init_[i] == 4 ? 0 : init_[i]; s1[i] = fin[i] == 4 ? 0 : fin[i]; }
    int hB, hC;
    if (!runReset(s1, s0, m * S + 1, 1, m, 1, &hB)) return;
    if (!runReset(s1, s0, 1 * S + m, 0, (m + 1) * S + 1, 0, &hC)) return;
    okCount++;
    if (dumpF && hits >= dumpMin) { fprintf(dumpF, "%d %d %d ", hits, hB, hC); for (int r = 1; r <= m; r++) { for (int c = 1; c <= m; c++) { u8 v = s0[r*S+c]; fputc(v==2?92:v==3?47:46, dumpF);} if (r<m) fputc(124, dumpF); } fputc(10, dumpF); }
    if (hits < 4096) histOK[hits]++;
    if (hits > bestOK) {
        bestOK = hits;
        memcpy(bestOKboard, s0, NC);
        printf("[%.1fs] new best compatible core: c=%d rB=%d rC=%d\n", now() - t0, hits, hB, hC);
        printBoard(s0);
        fflush(stdout);
    }
}

static void dfs(const u8* bin, int pos, int dir, int hits) {
    u8 b[256];
    memcpy(b, bin, NC);
    nodes++;
    if ((nodes & ((1LL << 28) - 1)) == 0) {
        printf("  ... nodes=%lld leaves=%lld BR=%lld ok=%lld bestAny=%d bestBR=%d bestOK=%d t=%.0fs\n",
               nodes, leaves, leavesBR, okCount, bestAny, bestBR, bestOK, now() - t0);
        fflush(stdout);
    }
    for (;;) {
        u8 v = b[pos];
        if (v == 1) { leaf(b, pos, dir, hits); return; }
        if (v == 4) {
            static const u8 ch[3] = {0, 2, 3};
            for (int k = 0; k < 3; k++) {
                b[pos] = ch[k]; init_[pos] = ch[k];
                dfs(b, pos, dir, hits);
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
    S = m + 2; NC = S * S;
    stepv[0] = S; stepv[1] = -S; stepv[2] = 1; stepv[3] = -1;
    u8 b[256];
    for (int i = 0; i < NC; i++) { b[i] = 1; init_[i] = 1; }
    for (int r = 1; r <= m; r++) for (int c = 1; c <= m; c++) { b[r * S + c] = 4; init_[r * S + c] = 4; }
    if (argc > 2) { dumpF = fopen(argv[2], "w"); dumpMin = argc > 3 ? atoi(argv[3]) : 0; }
    t0 = now();
    dfs(b, 1 * S + 1, 0, 0);
    printf("DONE m=%d nodes=%lld leaves=%lld leavesBR=%lld compatible=%lld bestAny=%d bestBR=%d bestCompatible=%d time=%.1fs\n",
           m, nodes, leaves, leavesBR, okCount, bestAny, bestBR, bestOK, now() - t0);
    printf("histogram of compatible scores (top 15):\n");
    int shown = 0;
    for (int h = 4095; h >= 0 && shown < 15; h--) if (histOK[h]) { printf("  c=%d : %d\n", h, histOK[h]); shown++; }
    return 0;
}
