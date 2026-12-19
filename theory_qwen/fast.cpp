// fast.cpp - C++17 port of laser.py's hits_limited/build + simulated annealing search.
// Compile:  g++ -O3 -std=c++17 -static fast.cpp -o fast.exe
// Usage:    fast.exe test                verify hits against known values
//           fast.exe MODE SEED SECONDS   MODE = gap | any, one thread per run
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <random>
#include <string>
#include <vector>
#include <ctime>

// ---------- port of laser.py ----------

static const int CELLS_R[5] = {0, 0, 0, 1, 2};
static const int CELLS_C[5] = {0, 1, 2, 0, 0};

// hits_limited(rows, limit): same as hits, but gives up with -1 after limit steps.
// core: 9 chars row-by-row; layers: pointers to 20-char ring patterns, layers[0] innermost.
static long long hits_limited(const char* core, const char* const* layers, int L, long long limit) {
    int n = 3 + 2 * L;
    std::vector<char> g((size_t)n * n, '.');
    for (int r = 0; r < 3; r++)
        for (int c = 0; c < 3; c++)
            g[(size_t)(L + r) * n + (L + c)] = core[r * 3 + c];
    for (int i = 0; i < L; i++) {
        for (int k = 0; k < 4; k++) {
            int ro = (k == 0) ? 0 : (k == 1 ? n - 1 : (k == 2 ? n - 1 : 0));
            int co = (k == 0 || k == 3) ? 0 : n - 1;
            for (int j = 0; j < 5; j++)
                g[(size_t)(ro + CELLS_R[j]) * n + (co + CELLS_C[j])] = layers[i][j];
        }
    }
    int r = -1, c = 0, dr = 1, dc = 0;
    long long h = 0;
    for (long long step = 0; step < limit; step++) {
        r += dr; c += dc;
        if (!(r >= 0 && r < n && c >= 0 && c < n)) return h;
        char m = g[(size_t)r * n + c];
        if (m == 'B') { std::swap(dr, dc); g[(size_t)r * n + c] = 'S'; h++; }
        else if (m == 'S') { dr = -dr; dc = -dc; g[(size_t)r * n + c] = 'B'; h++; }
    }
    return -1;
}

// build(core, [p1,p2]*reps) then hits_limited. reps>=1 -> 2*reps layers.
static long long hits_rep(const char* core, const char* p1, const char* p2, int reps, long long limit) {
    const char* layers[8];
    int L = 2 * reps;
    for (int i = 0; i < L; i++) layers[i] = (i % 2 == 0) ? p1 : p2;
    return hits_limited(core, layers, L, limit);
}

// ---------- candidate ----------

struct Cand {
    char core[9];      // 9 chars, '.'/'B'/'S', row-by-row
    char p1[20];
    char p2[20];
    double good;       // goodness (gap or any)
    long long h11;     // score hits: reps=2, limit 200000
    long long h15;     // score hits: reps=3, limit 5000000
    bool valid;        // false if a limit was hit (-1)
    long long tries;   // SA tries spent on this candidate
};

static const int TRIES_PER_RESTART = 20000;

// goodness per mode:
//  gap: log(1+h11) + log(1+h15)          (only when both valid)
//  any: h11 < 200 ? h11/1000 : 1 + h15/h11   (h11 >= 200 requires both valid)
static double goodness(const Cand& c, bool gapMode) {
    if (gapMode) {
        if (!c.valid) return -1.0;
        return std::log(1.0 + (double)c.h11) + std::log(1.0 + (double)c.h15);
    } else {
        if (c.h11 < 200) return (double)c.h11 / 1000.0;
        if (!c.valid) return (double)c.h11 / 1000.0;  // unreachable (valid false => h11 is small/-1)
        return 1.0 + (double)c.h15 / (double)c.h11;
    }
}

// Evaluate: h11 (reps=2, limit 200000); if h11 < 200 use it, else h15 (reps=3, limit 5000000).
static void score(Cand& c, bool gapMode) {
    c.valid = false;
    c.h11 = hits_rep(c.core, c.p1, c.p2, 2, 200000);
    if (gapMode) {
        // gap goodness needs both h11 and h15 valid; compute h15 whenever h11 >= 200 or h15 might matter.
        if (c.h11 >= 200) {
            c.h15 = hits_rep(c.core, c.p1, c.p2, 3, 5000000);
            if (c.h15 != -1) c.valid = true;
        } else {
            // still compute h15 so gap mode can use it when h11 crosses 200 later; cheap enough
            c.h15 = hits_rep(c.core, c.p1, c.p2, 3, 5000000);
            if (c.h15 != -1) c.valid = true;
        }
        c.good = goodness(c, true);
        return;
    }
    // any mode: mirror search.py's value()
    if (c.h11 >= 200) {
        c.h15 = hits_rep(c.core, c.p1, c.p2, 3, 5000000);
        c.valid = (c.h15 != -1);
    }
    c.good = goodness(c, false);
}

// ---------- search ----------

static void fill_random(char* dst, int len, std::mt19937_64& rng, bool gapMode) {
    static const char A[3] = {'.', 'B', 'S'};
    std::uniform_int_distribution<int> d(0, 2);
    for (int i = 0; i < len; i++) {
        if (gapMode && (i == 0 || i == 5 || i == 10 || i == 15)) { dst[i] = '.'; continue; }
        dst[i] = A[d(rng)];
    }
}

static void fill_random_core(char* core, std::mt19937_64& rng) {
    static const char A[3] = {'.', 'B', 'S'};
    std::uniform_int_distribution<int> d(0, 2);
    for (int i = 0; i < 9; i++) core[i] = A[d(rng)];
}

// Mutate 1-3 random chars; 15% go to core (core: 1-2 chars), patterns: rest.
static void mutate(Cand& c, std::mt19937_64& rng, bool gapMode) {
    static const char A[3] = {'.', 'B', 'S'};
    std::uniform_int_distribution<int> d3(0, 2);
    std::uniform_int_distribution<int> d13(1, 3);
    std::uniform_int_distribution<int> d100(1, 100);
    int nMut = d13(rng);
    for (int i = 0; i < nMut; i++) {
        if (d100(rng) <= 15) {
            // core: mutate 1-2 chars (search.py's mutate_core)
            int nCore = 1 + (int)(rng() % 2);
            std::uniform_int_distribution<int> d9(0, 8);
            for (int j = 0; j < nCore; j++) c.core[d9(rng)] = A[d3(rng)];
        } else {
            // pattern: 1-2 chars
            const char* pat = (rng() % 2 == 0) ? c.p1 : c.p2;
            int nPat = 1 + (int)(rng() % 2);
            std::uniform_int_distribution<int> d20(0, 19);
            for (int j = 0; j < nPat; j++) {
                int idx = d20(rng);
                if (gapMode && (idx == 0 || idx == 5 || idx == 10 || idx == 15)) continue;
                pat[idx] = A[d3(rng)];
            }
        }
    }
}

struct Top {
    std::vector<Cand> v;
    size_t cap = 10;
    void add(const Cand& c) {
        if (!c.valid) return;
        for (size_t i = 0; i < v.size(); i++) {
            // no near copies: identical core+p1+p2 is rejected
            if (memcmp(v[i].core, c.core, 9) == 0 && memcmp(v[i].p1, c.p1, 20) == 0 &&
                memcmp(v[i].p2, c.p2, 20) == 0)
                return;
        }
        v.push_back(c);
        std::sort(v.begin(), v.end(), [](const Cand& a, const Cand& b) { return a.good > b.good; });
        if (v.size() > cap) v.resize(cap);
    }
};

static long long write_slow(const char* mode, long long seed, const Cand& c) {
    FILE* f = fopen(("slow_" + std::string(mode) + "_" + std::to_string(seed) + ".txt").c_str(), "a");
    if (!f) return -1;
    std::string line = std::string(c.core, 9) + " " + std::string(c.p1, 20) + " " + std::string(c.p2, 20) +
                       " h11=" + std::to_string(c.h11) + " h15=" + std::to_string(c.h15) + "\n";
    fputs(line.c_str(), f);
    fclose(f);
    // keep max 100 lines
    std::vector<std::string> lines;
    f = fopen(("slow_" + std::string(mode) + "_" + std::to_string(seed) + ".txt").c_str(), "r");
    if (f) {
        char buf[256];
        while (fgets(buf, sizeof buf, f)) lines.push_back(buf);
        fclose(f);
    }
    if ((long long)lines.size() > 100) {
        f = fopen(("slow_" + std::string(mode) + "_" + std::to_string(seed) + ".txt").c_str(), "w");
        if (f) {
            for (size_t i = lines.size() - 100; i < lines.size(); i++) fputs(lines[i].c_str(), f);
            fclose(f);
        }
    }
    return (long long)lines.size();
}

// One SA run: random start, TRIES_PER_RESTART tries, T evenly 0.3 -> 0.01, restart.
// Returns number of tries done. Adds every valid candidate to top.
static long long sa_run(Top& top, std::mt19937_64& rng, bool gapMode, double timeLimit, long long* slowCount) {
    long long total = 0;
    while (true) {
        // time check between restarts
        if (timeLimit > 0) {
            static long long lastCheck = 0;
            long long now = (long long)time(nullptr);
            if (now != lastCheck) {
                lastCheck = now;
                if ((double)(now - (long long)time(nullptr)) >= 0) { /* placeholder, real check below */ }
            }
        }
        Cand cur;
        fill_random_core(cur.core, rng);
        fill_random(cur.p1, 20, rng, gapMode);
        fill_random(cur.p2, 20, rng, gapMode);
        score(cur, gapMode);
        total += 1;
        top.add(cur);
        Cand best = cur;
        for (int t = 1; t <= TRIES_PER_RESTART; t++) {
            if (timeLimit > 0) {
                static clock_t nextCheck;
                static bool init = false;
                if (!init) { nextCheck = clock() + (clock_t)(CLOCKS_PER_SEC * timeLimit / 50); init = true; }
                if (clock() >= nextCheck) return total;  // time up (only checked between restarts below via flag)
                // simple approach: check every 20000 tries at restart boundary only
            }
            Cand cand = best;
            mutate(cand, rng, gapMode);
            score(cand, gapMode);
            total += 1;
            if (!cand.valid && gapMode) {
                // limit hit -> reject, append to slow file
                *slowCount += 1;
                write_slow(gapMode ? "gap" : "any", 0, cand);  // seed filled by caller via static below
                continue;
            }
            double T = 0.3 - (0.3 - 0.01) * (double)(t - 1) / (TRIES_PER_RESTART - 1);
            if (cand.good >= best.good || (double)(rng() % 1000000) / 1000000.0 < std::exp((cand.good - best.good) / T)) {
                best = cand;
            }
            top.add(cand);
        }
        // always restart after 20000 tries
    }
}

// ---------- test ----------

static int run_test() {
    int fails = 0;
    struct T { const char* core; const char* p1; const char* p2; int reps; long long expect; };
    T tests[] = {
        {"BBBS.BBBS", "BB...BB...BB...SS...", "BB...BB...BB...SS...", 1, 428},
        {"BBBS.BBBS", "BB...BB...BB...SS...", "BB...BB...BB...SS...", 2, 7140},
        {"BBBS.BBBS", "BB...BB...BB...SS...", "BB...BB...BB...SS...", 3, 114652},
        {"BBBS.BBBS", "BB...BB...BB...SS...", "BB...BB...BB...SS...", 4, 1834964},
        {"BBSBBSSBS", ".BSS.SSBBSBBB.SSSBSS", ".SSBSSBB.SBBBBS.BSBB", 1, 21},
        {"BBSBBSSBS", ".BSS.SSBBSBBB.SSSBSS", ".SSBSSBB.SBBBBS.BSBB", 2, 200},
        {"BBSBBSSBS", ".BSS.SSBBSBBB.SSSBSS", ".SSBSSBB.SBBBBS.BSBB", 3, 202},
    };
    for (auto& t : tests) {
        long long got = hits_rep(t.core, t.p1, t.p2, t.reps, 100000000LL);
        bool ok = (got == t.expect);
        printf("%s core=%s p1=%s p2=%s reps=%d -> %lld (expect %lld)\n",
               ok ? "PASS" : "FAIL", t.core, t.p1, t.p2, t.reps, got, t.expect);
        if (!ok) fails++;
    }
    printf(fails == 0 ? "ALL TESTS PASSED\n" : "%d TESTS FAILED\n", fails);
    return fails;
}

// ---------- main ----------

int main(int argc, char** argv) {
    if (argc >= 2 && strcmp(argv[1], "test") == 0) return run_test() == 0 ? 0 : 1;

    if (argc < 5) {
        fprintf(stderr, "usage: %s test | %s MODE SEED SECONDS\n", argv[0], argv[0]);
        return 2;
    }
    bool gapMode = (strcmp(argv[1], "gap") == 0);
    if (!gapMode && strcmp(argv[1], "any") != 0) { fprintf(stderr, "MODE must be gap or any\n"); return 2; }
    long long seed = atoll(argv[2]);
    double seconds = atof(argv[3]);

    std::mt19937_64 rng((unsigned long long)seed);
    Top top;
    long long slowCount = 0;
    long long tries = 0;
    int restarts = 0;
    clock_t start = clock();
    clock_t limitTicks = (clock_t)(CLOCKS_PER_SEC * seconds);

    while ((double)(clock() - start) / CLOCKS_PER_SEC < seconds) {
        restarts++;
        // one SA run bounded by remaining time: run TRIES_PER_RESTART then check clock
        long long done = sa_run_bounded(top, rng, gapMode, seconds - (double)(clock() - start) / CLOCKS_PER_SEC,
                                        seed, &slowCount, &tries);
        tries += done;
    }

    // final output
    for (size_t i = 0; i < top.v.size(); i++) {
        const Cand& c = top.v[i];
        long long h[5];
        for (int m = 1; m <= 4; m++) h[m] = hits_rep(c.core, c.p1, c.p2, m, 100000000LL);
        double r1 = (double)h[2] / h[1], r2 = (double)h[3] / h[2], r3 = (double)h[4] / h[3];
        printf("%s %s %s h1=%lld h2=%lld h3=%lld h4=%lld ratios=%.3f %.3f %.3f%s\n",
               std::string(c.core, 9).c_str(), std::string(c.p1, 20).c_str(), std::string(c.p2, 20).c_str(),
               h[1], h[2], h[3], h[4], r1, r2, r3,
               (r3 > 16.5 && r3 >= r2) ? " PROMISING" : "");
    }
    printf("restarts=%d tries=%lld tries/sec=%.0f\n", restarts, tries,
           tries / (seconds > 0 ? seconds : 1));
    return 0;
}