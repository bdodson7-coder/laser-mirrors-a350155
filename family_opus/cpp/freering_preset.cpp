// "Free outer frame" search: an abstract core with the 2022 interface (M,B,C) inside a frame
// of thickness t; the frame does NOT have to reproduce the interface (it is the outermost layer).
// For every entry port of the outer board, exhaustive lazy DFS over frame cells; at each exit
// record the call vector (a=#M, b=#B, c=#C, h=frame hits).  Reports the Pareto-best designs.
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <ctime>
#include <map>
#include <tuple>
#include <windows.h>
typedef unsigned char u8;
static int m, t, N, P;
static int stepv[4];
static long long nodes = 0, nodeLimit = 0;
static int maxCalls = 60, maxSteps = 20000;
static int portM_in, portM_out, portB_in, portB_out, portC_in, portC_out;
static double t0;
static inline int idx(int r, int c) { return (r + 1) * P + (c + 1); }
static double now() { return (double)clock() / CLOCKS_PER_SEC; }
struct Best { int a, b, c, h; u8 board[1024]; int entry, edir; };
static std::map<int, Best> bestByA;   // keyed by a: best (b+c, h)
static u8 init_[1024];
static int curEntry, curEdir;
static void record(int a, int b, int c, int h) {
    auto it = bestByA.find(a);
    bool better = false;
    if (it == bestByA.end()) better = true;
    else {
        Best& B = it->second;
        // compare value with M large: then b+c (resets ~ 2n), then h
        if (b + c > B.b + B.c || (b + c == B.b + B.c && h > B.h)) better = true;
    }
    if (better) {
        Best B; B.a = a; B.b = b; B.c = c; B.h = h; memcpy(B.board, init_, P * P); B.entry = curEntry; B.edir = curEdir;
        bestByA[a] = B;
        printf("[%.0fs] a=%d M + %d B + %d C + %d  (entry cell %d dir %d)\n", now() - t0, a, b, c, h, curEntry, curEdir);
        fflush(stdout);
    }
}
static void dfs(const u8* bin, int s, int pos, int dir, int a, int b, int c, int h, int steps) {
    u8 bd[1024];
    memcpy(bd, bin, P * P);
    for (;;) {
        nodes++;
        if (nodeLimit && nodes > nodeLimit) return;
        if ((nodes & ((1LL << 29) - 1)) == 0) { printf("   ... nodes=%.3e t=%.0fs\n", (double)nodes, now() - t0); fflush(stdout); }
        u8 v = bd[pos];
        if (v == 1) { record(a, b, c, h); return; }
        if (v == 5) {
            if (a + b + c >= maxCalls) return;
            if (s == 0 && pos == portM_in && dir == 0) { s = 1; a++; dir = 0; pos = portM_out + stepv[0]; continue; }
            if (s == 1 && pos == portB_in && dir == 1) { s = 0; b++; dir = 1; pos = portB_out + stepv[1]; continue; }
            if (s == 1 && pos == portC_in && dir == 0) { s = 0; c++; dir = 0; pos = portC_out + stepv[0]; continue; }
            return;
        }
        if (v == 4) {
            static const u8 ch[3] = {0, 2, 3};
            for (int k = 0; k < 3; k++) { bd[pos] = ch[k]; init_[pos] = ch[k]; dfs(bd, s, pos, dir, a, b, c, h, steps); }
            init_[pos] = 4;
            return;
        }
        if (v >= 2) { dir ^= (v == 2 ? 2 : 3); bd[pos] ^= 1; h++; }
        pos += stepv[dir];
        if (++steps > maxSteps) return;
    }
}
int main(int argc, char** argv) {
    SetPriorityClass(GetCurrentProcess(), IDLE_PRIORITY_CLASS);
    m = atoi(argv[1]); t = atoi(argv[2]); nodeLimit = argc > 3 ? atoll(argv[3]) : 0; maxCalls = argc > 4 ? atoi(argv[4]) : 60;
    N = m + 2 * t; P = N + 2;
    stepv[0] = P; stepv[1] = -P; stepv[2] = 1; stepv[3] = -1;
    u8 b0[1024];
    for (int i = 0; i < P * P; i++) b0[i] = 1;
    for (int r = 0; r < N; r++) for (int c = 0; c < N; c++) b0[idx(r, c)] = 4;
    for (int r = t; r < t + m; r++) for (int c = t; c < t + m; c++) b0[idx(r, c)] = 5;
    if (argc > 5 && atoi(argv[5]) == 1) {
        // preset inner ring (thickness-1 ring at offset t-1) to the 2022 ring
        int o = t - 1, n = m + 2;
        for (int r = 0; r < n; r++) for (int c = 0; c < n; c++) if (r == 0 || r == n - 1 || c == 0 || c == n - 1) b0[idx(r + o, c + o)] = 0;
        int bs[6][2] = {{0, 0}, {0, 1}, {0, n - 2}, {0, n - 1}, {n - 1, 0}, {n - 1, 1}};
        for (auto& q : bs) b0[idx(q[0] + o, q[1] + o)] = 2;
        b0[idx(n - 1 + o, n - 2 + o)] = 3; b0[idx(n - 1 + o, n - 1 + o)] = 3;
    }
    portM_in = idx(t, t); portM_out = idx(t + m - 1, t + m - 1);
    portB_in = idx(t + m - 1, t); portB_out = idx(t, t + m - 1);
    portC_in = idx(t, t + m - 1); portC_out = idx(t + m - 1, t);
    t0 = now();
    // all entry ports (4N), core starts in S0
    for (int side = 0; side < 4; side++) for (int k = 0; k < N; k++) {
        int pos, dir;
        if (side == 0) { pos = idx(0, k); dir = 0; } else if (side == 1) { pos = idx(N - 1, k); dir = 1; }
        else if (side == 2) { pos = idx(k, 0); dir = 2; } else { pos = idx(k, N - 1); dir = 3; }
        memcpy(init_, b0, P * P);
        curEntry = pos; curEdir = dir;
        dfs(b0, 0, pos, dir, 0, 0, 0, 0, 0);
    }
    printf("DONE nodes=%lld time=%.1fs limit_hit=%d\n", nodes, now() - t0, (int)(nodeLimit && nodes > nodeLimit));
    for (auto& kv : bestByA) {
        Best& B = kv.second;
        printf("a=%d: %dM + %dB + %dC + %d  entry=(%d,%d) dir=%d\n", B.a, B.a, B.b, B.c, B.h, B.entry / P - 1, B.entry % P - 1, B.edir);
        for (int r = 0; r < N; r++) { for (int c = 0; c < N; c++) { u8 v = B.board[idx(r, c)]; putchar(v == 5 ? 'o' : v == 2 ? '\\' : v == 3 ? '/' : v == 4 ? '?' : '.'); } putchar('\n'); }
    }
}
