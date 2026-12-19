// Midpoint-rooted search for R180∘T-palindromic frames of thickness t around an abstract
// core with the Kamenetsky-Butin 2022 interface:
//   M : (S0, T0 down)            -> (S1, exit bottom of col m-1 going down)
//   B : (S1, bottom col 0 up)    -> (S0, exit top of col m-1 going up)
//   C : (S1, top col m-1 down)   -> (S0, exit bottom of col 0 going down)
// The outer N=m+2t board must realize M'', B'', C'' at the same labels.
// The M'' trajectory is required to be invariant under R180 + time reversal; its middle event
// is a core call (M, B or C).  Only the forward half is simulated; every frame decision fixes
// the cell and its R180 partner (flipped).  B'' and C'' are then checked with lazy decisions.
// Reports each accepted design with its call matrix and ring hits.
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <ctime>
#include <vector>
#include <string>
#include <windows.h>
typedef unsigned char u8;
static int m, t, N, P;           // P = padded width N+2
static int stepv[4];
static long long nodes = 0, accepted = 0, leavesQ = 0;
static long long nodeLimit = 0;
static int maxCalls = 40, maxSteps = 5000;
static double t0;
// cell codes: 0 '.', 2 '\\', 3 '/', 4 undecided, 1 outside, 5 core
static inline int idx(int r, int c) { return (r + 1) * P + (c + 1); }
static int partnerOf[512];
static int coreR0, coreC0;
// core interface in board coords
static int portM_in, portM_out, portB_in, portB_out, portC_in, portC_out; // cell indices
static int dirM_in = 0, dirM_out = 0, dirB_in = 1, dirB_out = 1, dirC_in = 0, dirC_out = 0;
static int outerPin, outerQ, outerBin, outerBout, outerCin, outerCout; // outer: entry cell / exit (cell beyond)
static double tlast = 0;

struct Rec { int cM, cB, cC, hits; };

static double now() { return (double)clock() / CLOCKS_PER_SEC; }

static FILE* outF;
static int midCall;
static int freeMode = 0;

static void printBoard(const u8* X, FILE* f) {
    for (int r = 0; r < N; r++) {
        for (int c = 0; c < N; c++) {
            u8 v = X[idx(r, c)];
            fputc(v == 5 ? 'o' : v == 2 ? '\\' : v == 3 ? '/' : v == 4 ? '?' : '.', f);
        }
        fputc('\n', f);
    }
}

// generic simulation with lazy decisions for "reset" passes.  cur = current board, X = midpoint
// config (decisions).  When a cell is undecided (4) in cur, it is also undecided in X; deciding
// sets cur and X for the cell and its partner (partner gets flipped value).
// Returns via callback.
typedef void (*Cont)(u8* cur, u8* X, int s, int pos, int dir, Rec rc, void* ctx);

static inline u8 flipv(u8 v) { return (v == 2 || v == 3) ? (v ^ 1) : v; }

static void simLazy(u8* curIn, u8* XIn, int s, int pos, int dir, Rec rc, Cont k, void* ctx, int steps) {
    u8 cur[512], X[512];
    memcpy(cur, curIn, P * P); memcpy(X, XIn, P * P);
    for (;;) {
        nodes++;
        if (nodeLimit && nodes > nodeLimit) return;
        if ((nodes & ((1LL << 27) - 1)) == 0) {
            printf("   ... nodes=%.3e accepted=%lld leavesQ=%lld t=%.0fs\n", (double)nodes, accepted, leavesQ, now() - t0);
            fflush(stdout);
        }
        u8 v = cur[pos];
        if (v == 1) { k(cur, X, s, pos, dir, rc, ctx); return; }
        if (v == 5) {
            // core entry
            if (rc.cM + rc.cB + rc.cC >= maxCalls) return;
            if (s == 0 && pos == portM_in && dir == dirM_in) { s = 1; rc.cM++; pos = portM_out + stepv[dirM_out]; dir = dirM_out; continue; }
            if (s == 1 && pos == portB_in && dir == dirB_in) { s = 0; rc.cB++; pos = portB_out + stepv[dirB_out]; dir = dirB_out; continue; }
            if (s == 1 && pos == portC_in && dir == dirC_in) { s = 0; rc.cC++; pos = portC_out + stepv[dirC_out]; dir = dirC_out; continue; }
            return; // forbidden entry
        }
        if (v == 4) {
            int q = partnerOf[pos];
            static const u8 ch[3] = {0, 2, 3};
            for (int kk = 0; kk < 3; kk++) {
                u8 c2 = ch[kk];
                cur[pos] = c2; X[pos] = c2;
                // partner: if undecided in X, set it (its cur value is also undecided -> set)
                u8 oldq = cur[q], oldXq = X[q];
                if (X[q] == 4) { X[q] = flipv(c2); cur[q] = flipv(c2); }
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

// ---- reset checks ----
struct ResetCtx { u8* R0; u8* R1; int wantExitPos; int wantExitDir; int stage; Rec mrec; Rec brec; int mid; };

static void finishDesign(u8* X, u8* R0, Rec mr, Rec br, Rec cr);

static void afterC(u8* cur, u8* X, int s, int pos, int dir, Rec rc, void* vctx) {
    ResetCtx* ctx = (ResetCtx*)vctx;
    if (s != 0 || pos != outerCout || dir != dirC_out) return;
    // final ring must equal R0 on all frame cells: R0(c) = flip(R1(partner c)) using X for undecided
    for (int r = 0; r < N; r++) for (int c = 0; c < N; c++) {
        int i = idx(r, c); u8 v = cur[i];
        if (v == 5) continue;
        // compute R0 at i from the *current* X (cells decided during resets are untouched by M'' so R0=X there)
        u8 want = ctx->R0[i] == 4 ? X[i] : ctx->R0[i];
        if (v != want) return;
    }
    finishDesign(X, ctx->R0, ctx->mrec, ctx->brec, rc);
}

static void afterB(u8* cur, u8* X, int s, int pos, int dir, Rec rc, void* vctx) {
    ResetCtx* ctx = (ResetCtx*)vctx;
    if (s != 0 || pos != outerBout || dir != dirB_out) return;
    for (int r = 0; r < N; r++) for (int c = 0; c < N; c++) {
        int i = idx(r, c); u8 v = cur[i];
        if (v == 5) continue;
        u8 want = ctx->R0[i] == 4 ? X[i] : ctx->R0[i];
        if (v != want) return;
    }
    // now C'' from (S1, R1) with the X decisions made so far
    u8 start[512];
    for (int i = 0; i < P * P; i++) { u8 a = ctx->R1[i]; start[i] = (a == 4) ? X[i] : a; }
    ResetCtx c2 = *ctx; c2.brec = rc;
    Rec z = {0, 0, 0, 0};
    simLazy(start, X, 1, outerCin, dirC_in, z, afterC, &c2, 0);
}

static void finishDesign(u8* X, u8* R0, Rec mr, Rec br, Rec cr) {
    accepted++;
    // R0 full (with X for untouched cells)
    u8 full[512];
    for (int i = 0; i < P * P; i++) full[i] = (R0[i] == 4) ? X[i] : R0[i];
    fprintf(outF, "DESIGN mid=%c  M''= %dM + %dB + %dC + %d   B''= %dM + %dB + %dC + %d   C''= %dM + %dB + %dC + %d\n",
            "MBC"[midCall], mr.cM, mr.cB, mr.cC, mr.hits, br.cM, br.cB, br.cC, br.hits, cr.cM, cr.cB, cr.cC, cr.hits);
    printBoard(full, outF);
    fflush(outF);
    if (accepted <= 50 || mr.cM > 16) {
        printf("[%.0fs] DESIGN mid=%c M''=%dM+%dB+%dC+%d  B''=%dM+%dB+%dC+%d  C''=%dM+%dB+%dC+%d\n", now() - t0,
               "MBC"[midCall], mr.cM, mr.cB, mr.cC, mr.hits, br.cM, br.cB, br.cC, br.hits, cr.cM, cr.cB, cr.cC, cr.hits);
        fflush(stdout);
    }
}

// forward-half leaf of M''
static int bestA = 0; static int bestBC = 0, bestH = 0;
static void afterMhalf(u8* cur, u8* X, int s, int pos, int dir, Rec rc, void* vctx) {
    if (freeMode) {
        if (s != 1) return;
        Rec mr; mr.cM = 2 * rc.cM; mr.cB = 2 * rc.cB; mr.cC = 2 * rc.cC; mr.hits = 2 * rc.hits;
        if (midCall == 0) mr.cM++; else if (midCall == 1) mr.cB++; else mr.cC++;
        if (mr.cM > bestA || (mr.cM == bestA && (mr.cB + mr.cC > bestBC || (mr.cB + mr.cC == bestBC && mr.hits > bestH)))) {
            bestA = mr.cM; bestBC = mr.cB + mr.cC; bestH = mr.hits;
            printf("[%.0fs] FREE mid=%c a=%d: %dM + %dB + %dC + %d  exit pos=%d dir=%d\n", now() - t0, "MBC"[midCall], mr.cM, mr.cM, mr.cB, mr.cC, mr.hits, pos, dir);
            fprintf(outF, "FREE mid=%c %dM + %dB + %dC + %d\n", "MBC"[midCall], mr.cM, mr.cB, mr.cC, mr.hits);
            u8 full[512]; for (int i = 0; i < P * P; i++) { u8 pv = cur[partnerOf[i]]; full[i] = (cur[i] == 5 || cur[i] == 1) ? cur[i] : (pv == 4 ? X[i] : flipv(pv)); }
            printBoard(full, outF); fflush(outF); fflush(stdout);
        }
        return;
    }
    if (pos != outerQ || dir != 0) return;
    if (s != 1) return;
    leavesQ++;
    // full M'' record: forward x2 + middle
    Rec mr; mr.cM = 2 * rc.cM; mr.cB = 2 * rc.cB; mr.cC = 2 * rc.cC; mr.hits = 2 * rc.hits;
    if (midCall == 0) mr.cM++; else if (midCall == 1) mr.cB++; else mr.cC++;
    if (mr.cM < 4) return;
    // R1 = cur (end of M''), R0 = flip(R1 at partner); undecided stay undecided (=X later)
    u8 R1[512], R0[512];
    memcpy(R1, cur, P * P);
    for (int i = 0; i < P * P; i++) R0[i] = R1[i];
    for (int r = 0; r < N; r++) for (int c = 0; c < N; c++) {
        int i = idx(r, c);
        if (cur[i] == 5) continue;
        u8 pv = cur[partnerOf[i]];
        R0[i] = (pv == 4) ? 4 : flipv(pv);
    }
    // B'' from (S1, R1): start board = R1 (undecided where undecided)
    ResetCtx ctx; ctx.R0 = R0; ctx.R1 = R1; ctx.mrec = mr; ctx.mid = midCall;
    Rec z = {0, 0, 0, 0};
    u8 start[512]; memcpy(start, R1, P * P);
    simLazy(start, X, 1, outerBin, dirB_in, z, afterB, &ctx, 0);
}

int main(int argc, char** argv) {
    SetPriorityClass(GetCurrentProcess(), IDLE_PRIORITY_CLASS);
    m = atoi(argv[1]); t = atoi(argv[2]);
    nodeLimit = argc > 3 ? atoll(argv[3]) : 0;
    const char* outName = argc > 4 ? argv[4] : "palframe_out.txt";
    maxCalls = argc > 5 ? atoi(argv[5]) : 40;
    freeMode = argc > 6 ? atoi(argv[6]) : 0;
    outF = fopen(outName, "w");
    N = m + 2 * t; P = N + 2;
    stepv[0] = P; stepv[1] = -P; stepv[2] = 1; stepv[3] = -1;
    u8 X[512], cur[512];
    for (int i = 0; i < P * P; i++) { X[i] = 1; }
    for (int r = 0; r < N; r++) for (int c = 0; c < N; c++) X[idx(r, c)] = 4;
    for (int r = t; r < t + m; r++) for (int c = t; c < t + m; c++) X[idx(r, c)] = 5;
    for (int r = 0; r < N; r++) for (int c = 0; c < N; c++) partnerOf[idx(r, c)] = idx(N - 1 - r, N - 1 - c);
    portM_in = idx(t, t); portM_out = idx(t + m - 1, t + m - 1);
    portB_in = idx(t + m - 1, t); portB_out = idx(t, t + m - 1);
    portC_in = idx(t, t + m - 1); portC_out = idx(t + m - 1, t);
    outerPin = idx(0, 0); outerQ = idx(N, N - 1) ; // exit cell beyond board: (N, N-1)
    outerBin = idx(N - 1, 0); outerBout = idx(-1, N - 1);
    outerCin = idx(0, N - 1); outerCout = idx(N, 0);
    t0 = now();
    for (midCall = 0; midCall < 3; midCall++) {
        memcpy(cur, X, P * P);
        Rec z = {0, 0, 0, 0};
        int pos, dir, s;
        if (midCall == 0) { s = 1; dir = dirM_out; pos = portM_out + stepv[dir]; }
        else if (midCall == 1) { s = 0; dir = dirB_out; pos = portB_out + stepv[dir]; }
        else { s = 0; dir = dirC_out; pos = portC_out + stepv[dir]; }
        long long n0 = nodes;
        simLazy(cur, X, s, pos, dir, z, afterMhalf, 0, 0);
        printf("mid=%c done: nodes=%lld accepted(total)=%lld leavesQ=%lld t=%.1fs\n", "MBC"[midCall], nodes - n0, accepted, leavesQ, now() - t0);
        fflush(stdout);
    }
    printf("DONE m=%d t=%d nodes=%lld accepted=%lld time=%.1fs\n", m, t, nodes, accepted, now() - t0);
    fclose(outF);
}
