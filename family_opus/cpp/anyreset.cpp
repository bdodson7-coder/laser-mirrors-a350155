// For every m x m core (lazy DFS from T0, unvisited cells empty), find every single-pass reset
// (S1, any port X) -> S0 and record the best c + r and the best c for each (exit Q, X, Y) type.
// Also records the best "second pass" value (any port, any final state) to see whether two
// expensive passes can follow each other.
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <ctime>
#include <map>
#include <string>
#include <windows.h>
typedef unsigned char u8;
static int m, S, NC;
static int stepv[4];
static u8 init_[256];
static long long nodes = 0, leaves = 0;
static double t0;
static std::map<std::string, std::pair<int, std::string>> bestType;
static int bestSecond = 0, bestSum2 = 0;
static std::string bestSecondB;
static void portName(int pos, char* out) {
    int r = pos / S - 1, c = pos % S - 1;
    if (r < 0) sprintf(out, "T%d", c); else if (r >= m) sprintf(out, "B%d", c);
    else if (c < 0) sprintf(out, "L%d", r); else sprintf(out, "R%d", c == m ? r : r);
}
static std::string boardStr(const u8* s0) {
    std::string b;
    for (int r = 1; r <= m; r++) { for (int c = 1; c <= m; c++) { u8 v = s0[r * S + c]; b += v == 2 ? '\\' : v == 3 ? '/' : '.'; } if (r < m) b += '|'; }
    return b;
}
static void leaf(const u8* fin, int epos, int edir, int hits) {
    leaves++;
    if (hits < 20) return;
    u8 s0[256], s1[256];
    for (int i = 0; i < NC; i++) { s0[i] = init_[i] == 4 ? 0 : init_[i]; s1[i] = fin[i] == 4 ? 0 : fin[i]; }
    char qn[8]; portName(epos, qn);
    for (int side = 0; side < 4; side++) for (int k = 0; k < m; k++) {
        int pos, dir;
        if (side == 0) { pos = 1 * S + 1 + k; dir = 0; } else if (side == 1) { pos = m * S + 1 + k; dir = 1; }
        else if (side == 2) { pos = (1 + k) * S + 1; dir = 2; } else { pos = (1 + k) * S + m; dir = 3; }
        u8 b[256]; memcpy(b, s1, NC);
        int h = 0, p = pos, d = dir;
        while (b[p] != 1) { u8 v = b[p]; if (v >= 2) { d ^= (v == 2 ? 2 : 3); b[p] ^= 1; h++; } p += stepv[d]; }
        if (h > bestSecond || (hits + h > bestSum2)) {
            if (hits + h > bestSum2) { bestSum2 = hits + h; }
            if (h > bestSecond) { bestSecond = h; bestSecondB = boardStr(s0); }
        }
        if (memcmp(b, s0, NC) == 0 && h > 0) {
            char xn[8], yn[8]; const char* sn = "TBLR";
            sprintf(xn, "%c%d", sn[side], k); portName(p, yn);
            std::string key = std::string("Q=") + qn + " X=" + xn + " Y=" + yn;
            auto it = bestType.find(key);
            int val = 3 * hits + 3 * h;  // c + r (x3 for comparability)
            if (it == bestType.end() || hits + h > it->second.first) bestType[key] = std::make_pair(hits + h, boardStr(s0) + " c=" + std::to_string(hits) + " r=" + std::to_string(h));
        }
    }
}
static void dfs(const u8* bin, int pos, int dir, int hits) {
    u8 b[256]; memcpy(b, bin, NC); nodes++;
    for (;;) {
        u8 v = b[pos];
        if (v == 1) { leaf(b, pos, dir, hits); return; }
        if (v == 4) { static const u8 ch[3] = {0, 2, 3}; for (int q = 0; q < 3; q++) { b[pos] = ch[q]; init_[pos] = ch[q]; dfs(b, pos, dir, hits); } init_[pos] = 4; return; }
        if (v >= 2) { dir ^= (v == 2 ? 2 : 3); b[pos] ^= 1; hits++; }
        pos += stepv[dir];
    }
}
int main(int argc, char** argv) {
    SetPriorityClass(GetCurrentProcess(), IDLE_PRIORITY_CLASS);
    m = atoi(argv[1]); S = m + 2; NC = S * S;
    stepv[0] = S; stepv[1] = -S; stepv[2] = 1; stepv[3] = -1;
    u8 b[256];
    for (int i = 0; i < NC; i++) { b[i] = 1; init_[i] = 1; }
    for (int r = 1; r <= m; r++) for (int c = 1; c <= m; c++) { b[r * S + c] = 4; init_[r * S + c] = 4; }
    t0 = (double)clock() / CLOCKS_PER_SEC;
    dfs(b, 1 * S + 1, 0, 0);
    printf("DONE m=%d nodes=%lld leaves=%lld time=%.1fs\n", m, nodes, leaves, (double)clock() / CLOCKS_PER_SEC - t0);
    printf("best second-pass hits (any port, any end state) = %d  (board %s); best c+second = %d\n", bestSecond, bestSecondB.c_str(), bestSum2);
    // top reset types by c+r
    std::multimap<int, std::string> rank;
    for (auto& kv : bestType) rank.insert(std::make_pair(-kv.second.first, kv.first + "  " + kv.second.second));
    int shown = 0;
    for (auto& kv : rank) { printf("  c+r=%d  %s\n", -kv.first, kv.second.c_str()); if (++shown >= 25) break; }
}
