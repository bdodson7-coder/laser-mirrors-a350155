// Generalised midpoint-rooted R180∘T-palindromic frame search with an arbitrary 2-state
// interface given on the command line.
// usage: palgen m t nodeLimit outFile maxCalls  PASS...    where PASS = s:side:k:s2:side:k
//   (k may be an integer, negative = from the far end, or 'c' = centre). The first pass is the main pass.
// Every pass must be mapped to a pass of the interface by R180∘T (swap S0/S1); the main
// pass must be self-symmetric.  The outer board must realize every pass at the same labels.
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <ctime>
#include <vector>
#include <windows.h>
typedef unsigned char u8;
static int m, t, N, P;
static int stepv[4];
static long long nodes = 0, accepted = 0, leavesQ = 0, nodeLimit = 0;
static int maxCalls = 40, maxSteps = 5000;
static double t0;
static inline int idx(int r, int c) { return (r + 1) * P + (c + 1); }
static int partnerOf[1024];
struct Pass { int s, s2; int inCellCore, inDirCore, outCellCore, outDirCore; int inCellOuter, inDirOuter, exitPosOuter, exitDirOuter; char name[24]; };
static std::vector<Pass> passes;
static int npass;
static FILE* outF;
static int midPass;
static int symG = 0; // 0 R180, 1 LR, 2 UD
static inline u8 partnerVal(u8 v) { if (v != 2 && v != 3) return v; return symG == 0 ? (v ^ 1) : v; }
static inline int gdir(int d) { if (symG == 0) return d ^ 1; if (symG == 1) return d >= 2 ? (d ^ 1) : d; return d < 2 ? (d ^ 1) : d; }
static inline u8 flipv(u8 v) { return (v == 2 || v == 3) ? (v ^ 1) : v; }
static double now() { return (double)clock() / CLOCKS_PER_SEC; }

static int kpos(const char* k, int n) { if (k[0] == 'c') return (n - 1) / 2; int v = atoi(k); return ((v % n) + n) % n; }
// port in: cell + inward dir ; port out: cell + outward dir (board of size n, offset o)
static void portIn(char side, const char* k, int n, int o, int* cell, int* dir) {
    int kk = kpos(k, n);
    if (side == 'T') { *cell = idx(o, o + kk); *dir = 0; }
    else if (side == 'B') { *cell = idx(o + n - 1, o + kk); *dir = 1; }
    else if (side == 'L') { *cell = idx(o + kk, o); *dir = 2; }
    else { *cell = idx(o + kk, o + n - 1); *dir = 3; }
}
static void portOut(char side, const char* k, int n, int o, int* cell, int* dir) {
    int kk = kpos(k, n);
    if (side == 'T') { *cell = idx(o, o + kk); *dir = 1; }
    else if (side == 'B') { *cell = idx(o + n - 1, o + kk); *dir = 0; }
    else if (side == 'L') { *cell = idx(o + kk, o); *dir = 3; }
    else { *cell = idx(o + kk, o + n - 1); *dir = 2; }
}

struct Rec { int c[8]; int hits; };
typedef void (*Cont)(u8* cur, u8* X, int s, int pos, int dir, Rec rc, void* ctx);

static void simLazy(u8* curIn, u8* XIn, int s, int pos, int dir, Rec rc, Cont k, void* ctx, int steps) {
    u8 cur[1024], X[1024];
    memcpy(cur, curIn, P * P); memcpy(X, XIn, P * P);
    for (;;) {
        nodes++;
        if (nodeLimit && nodes > nodeLimit) return;
        if ((nodes & ((1LL << 28) - 1)) == 0) { printf("   ... nodes=%.3e accepted=%lld leavesQ=%lld t=%.0fs\n", (double)nodes, accepted, leavesQ, now() - t0); fflush(stdout); }
        u8 v = cur[pos];
        if (v == 1) { k(cur, X, s, pos, dir, rc, ctx); return; }
        if (v == 5) {
            int tot = 0; for (int i = 0; i < npass; i++) tot += rc.c[i];
            if (tot >= maxCalls) return;
            int found = -1;
            for (int i = 0; i < npass; i++) if (passes[i].s == s && passes[i].inCellCore == pos && passes[i].inDirCore == dir) { found = i; break; }
            if (found < 0) return;
            Pass& p = passes[found];
            s = p.s2; rc.c[found]++; dir = p.outDirCore; pos = p.outCellCore + stepv[dir];
            continue;
        }
        if (v == 4) {
            int q = partnerOf[pos];
            static const u8 ch[3] = {0, 2, 3};
            for (int kk = 0; kk < 3; kk++) {
                u8 c2 = ch[kk];
                cur[pos] = c2; X[pos] = c2;
                u8 oldq = cur[q], oldXq = X[q];
                if (q != pos && X[q] == 4) { X[q] = partnerVal(c2); cur[q] = partnerVal(c2); }
                simLazy(cur, X, s, pos, dir, rc, k, ctx, steps);
                cur[q] = oldq; X[q] = oldXq;
            }
            return;
        }
        if (v >= 2) { dir ^= (v == 2 ? 2 : 3); cur[pos] ^= 1; rc.hits++; }
        pos += stepv[dir];
        if (++steps > maxSteps) return;
    }
}

struct Ctx { u8 R0[1024]; u8 R1[1024]; int stage; Rec recs[8]; };

static void finish(u8* X, Ctx* c) {
    accepted++;
    fprintf(outF, "DESIGN mid=%s", passes[midPass].name);
    for (int i = 0; i < npass; i++) {
        fprintf(outF, "  %s''=", passes[i].name);
        for (int j = 0; j < npass; j++) fprintf(outF, "%d%s+", c->recs[i].c[j], passes[j].name);
        fprintf(outF, "%d", c->recs[i].hits);
    }
    fprintf(outF, "\n");
    for (int r = 0; r < N; r++) { for (int cc = 0; cc < N; cc++) { int i = idx(r, cc); u8 v = c->R0[i] == 4 ? X[i] : c->R0[i]; fputc(v == 5 ? 'o' : v == 2 ? '\\' : v == 3 ? '/' : v == 4 ? '?' : '.', outF); } fputc('\n', outF); }
    fflush(outF);
    if (accepted <= 30 || c->recs[0].c[0] > (1 << (2 * t))) {
        printf("[%.0fs] DESIGN mid=%s M''=", now() - t0, passes[midPass].name);
        for (int j = 0; j < npass; j++) printf("%d%s+", c->recs[0].c[j], passes[j].name);
        printf("%d", c->recs[0].hits);
        for (int i = 1; i < npass; i++) { printf("  %s''=", passes[i].name); for (int j = 0; j < npass; j++) printf("%d%s+", c->recs[i].c[j], passes[j].name); printf("%d", c->recs[i].hits); }
        printf("\n"); fflush(stdout);
    }
}

static void afterReset(u8* cur, u8* X, int s, int pos, int dir, Rec rc, void* vctx);
static void runStage(u8* X, Ctx* c) {
    if (c->stage == npass) { finish(X, c); return; }
    Pass& p = passes[c->stage];
    u8 start[1024];
    for (int i = 0; i < P * P; i++) { u8 a = (p.s == 1) ? c->R1[i] : c->R0[i]; start[i] = (a == 4) ? X[i] : a; }
    Rec z; memset(&z, 0, sizeof z);
    simLazy(start, X, p.s, p.inCellOuter, p.inDirOuter, z, afterReset, c, 0);
}
static void afterReset(u8* cur, u8* X, int s, int pos, int dir, Rec rc, void* vctx) {
    Ctx* c = (Ctx*)vctx;
    Pass& p = passes[c->stage];
    if (s != p.s2 || pos != p.exitPosOuter || dir != p.exitDirOuter) return;
    for (int r = 0; r < N; r++) for (int cc = 0; cc < N; cc++) {
        int i = idx(r, cc); u8 v = cur[i]; if (v == 5) continue;
        u8 a = (p.s2 == 1) ? c->R1[i] : c->R0[i];
        u8 want = (a == 4) ? X[i] : a;
        if (v != want) return;
    }
    Ctx c2 = *c; c2.recs[c->stage] = rc; c2.stage = c->stage + 1;
    runStage(X, &c2);
}

static void afterHalf(u8* cur, u8* X, int s, int pos, int dir, Rec rc, void* vctx) {
    Pass& M = passes[0];
    if (pos != M.exitPosOuter || dir != M.exitDirOuter || s != M.s2) return;
    leavesQ++;
    Rec full; memset(&full, 0, sizeof full);
    // backward half: image of forward-half calls under R180∘T. Map pass i -> image index img[i].
    extern int img[8];
    for (int i = 0; i < npass; i++) { full.c[i] += rc.c[i]; full.c[img[i]] += rc.c[i]; }
    full.c[midPass]++;
    full.hits = 2 * rc.hits;
    if (full.c[0] < 4) return;
    Ctx* c = new Ctx;
    memcpy(c->R1, cur, P * P);
    memcpy(c->R0, cur, P * P);
    for (int r = 0; r < N; r++) for (int cc = 0; cc < N; cc++) {
        int i = idx(r, cc); if (cur[i] == 5) continue;
        u8 pv = cur[partnerOf[i]]; c->R0[i] = (pv == 4) ? 4 : partnerVal(pv);
    }
    c->recs[0] = full; c->stage = 1;
    runStage(X, c);
    delete c;
}
int img[8];

int main(int argc, char** argv) {
    SetPriorityClass(GetCurrentProcess(), IDLE_PRIORITY_CLASS);
    m = atoi(argv[1]); t = atoi(argv[2]); nodeLimit = atoll(argv[3]); outF = fopen(argv[4], "w"); maxCalls = atoi(argv[5]);
    N = m + 2 * t; P = N + 2;
    stepv[0] = P; stepv[1] = -P; stepv[2] = 1; stepv[3] = -1;
    struct Raw { int s, s2; char si; char ki[8]; char so; char ko[8]; };
    std::vector<Raw> raws;
    symG = (strcmp(argv[6], "LR") == 0) ? 1 : (strcmp(argv[6], "UD") == 0) ? 2 : 0;
    for (int a = 7; a < argc; a++) {
        Raw rw; char buf[64]; strncpy(buf, argv[a], 63); buf[63] = 0;
        char* tok[6]; int nt = 0; char* p = strtok(buf, ":"); while (p && nt < 6) { tok[nt++] = p; p = strtok(0, ":"); }
        rw.s = atoi(tok[0]); rw.si = tok[1][0]; strcpy(rw.ki, tok[2]); rw.s2 = atoi(tok[3]); rw.so = tok[4][0]; strcpy(rw.ko, tok[5]);
        raws.push_back(rw);
        Pass ps; ps.s = rw.s; ps.s2 = rw.s2;
        portIn(rw.si, rw.ki, m, t, &ps.inCellCore, &ps.inDirCore);
        portOut(rw.so, rw.ko, m, t, &ps.outCellCore, &ps.outDirCore);
        portIn(rw.si, rw.ki, N, 0, &ps.inCellOuter, &ps.inDirOuter);
        int oc, od; portOut(rw.so, rw.ko, N, 0, &oc, &od);
        ps.exitPosOuter = oc + stepv[od]; ps.exitDirOuter = od;
        snprintf(ps.name, 24, "%s%d%c%s", a == 7 ? "M" : "R", rw.s, rw.si, rw.ki);
        passes.push_back(ps);
    }
    npass = (int)passes.size();
    // R180∘T image of each pass: entry' = R180(reverse of exit), exit' = R180(reverse of entry), states swapped.
    // In core coordinates: R180 maps cell (r,c) -> (m-1-r, m-1-c) and dir d -> d^1 (down<->up, right<->left).
    // reverse of exit (cell, outward dir) = (cell, inward dir = dir^1); R180 -> (R180 cell, dir^1^1 = dir).
    for (int i = 0; i < npass; i++) {
        Pass& a = passes[i];
        auto gcell = [&](int cell) { int r = cell / P - 1, c = cell % P - 1; int M2 = 2 * t + m - 1;
            if (symG == 0) return idx(M2 - r, M2 - c); if (symG == 1) return idx(r, M2 - c); return idx(M2 - r, c); };
        int inC = gcell(a.outCellCore), inD = gdir(a.outDirCore ^ 1);
        int outC = gcell(a.inCellCore), outD = gdir(a.inDirCore ^ 1);
        int s = 1 - a.s2, s2 = 1 - a.s;
        img[i] = -1;
        for (int j = 0; j < npass; j++) {
            Pass& b = passes[j];
            if (b.s == s && b.s2 == s2 && b.inCellCore == inC && b.inDirCore == inD && b.outCellCore == outC && b.outDirCore == outD) img[i] = j;
        }
        if (img[i] < 0) { printf("interface not R180-T invariant at pass %d (%s)\n", i, a.name); return 1; }
    }
    if (img[0] != 0) { printf("main pass not self-symmetric\n"); return 1; }
    u8 X[1024], cur[1024];
    for (int i = 0; i < P * P; i++) X[i] = 1;
    for (int r = 0; r < N; r++) for (int c = 0; c < N; c++) X[idx(r, c)] = 4;
    for (int r = t; r < t + m; r++) for (int c = t; c < t + m; c++) X[idx(r, c)] = 5;
    for (int r = 0; r < N; r++) for (int c = 0; c < N; c++) partnerOf[idx(r, c)] = symG == 0 ? idx(N - 1 - r, N - 1 - c) : symG == 1 ? idx(r, N - 1 - c) : idx(N - 1 - r, c);
    t0 = now();
    for (midPass = 0; midPass < npass; midPass++) {
        if (img[midPass] != midPass) continue;
        memcpy(cur, X, P * P);
        Rec z; memset(&z, 0, sizeof z);
        Pass& mp = passes[midPass];
        int dir = mp.outDirCore, pos = mp.outCellCore + stepv[dir];
        long long n0 = nodes;
        simLazy(cur, X, mp.s2, pos, dir, z, afterHalf, 0, 0);
        printf("mid=%s done: nodes=%lld accepted=%lld leavesQ=%lld t=%.1fs\n", mp.name, nodes - n0, accepted, leavesQ, now() - t0); fflush(stdout);
    }
    printf("DONE nodes=%lld accepted=%lld time=%.1fs limit_hit=%d\n", nodes, accepted, now() - t0, (int)(nodeLimit && nodes > nodeLimit));
    fclose(outF);
}
