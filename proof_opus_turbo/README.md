# Turbo: C++ port of Astra's Round 3 Hollow engine

**New certified ceiling: A(7) <= 710** (was 720). Hollow Summit, 2 idle-priority workers, 167.97 s wall including table setup, 5,051,167,378 nodes, all 7,974 jobs complete, ternary identity PASS for all four entry columns. [Log](summit710_hollow.txt). This tightens Round 3's 720. A parallel GPU port, `../proof_opus_gpu/`, separately reports A(7) <= 600, which supersedes 710. Turbo builds its own tables directly from the Gale recurrence, with no Java table dump, so it can serve as an independent CPU cross-check of GPU node counts at any threshold.

`turbo.cpp` is a line-for-line port of `proof_astra/` Flow + Gale.Table + Bolt + Hollow + Summit (Round 3). It uses the same physical rule, the same packed 3x4 rectangle tables, the same `fast()` cap, the same child order (2, 3, 1) and the same node/cut/leaf/test accounting. Nothing in `proof_astra/` was modified. The Java reference runs used a scratch build of its sources.

## Build and run

Compiler: MSYS2 UCRT64 g++ 15.2 (`C:\msys64\ucrt64\bin`).

```sh
g++ -O3 -march=native -std=c++17 -static -Wa,-muse-unaligned-vector-move -Wl,--stack,536870912 turbo.cpp -o turbo.exe
turbo run 5 hollow 0 0 0 check            # exact 5x5 from zero with incremental-code and cap cross-checks
turbo run 7 hollow 472 0 49840128         # replay Java's timed run to the identical counts
TURBO_DEADLINE=178 turbo summit 7 hollow 710 2   # the 710 ceiling proof
```

The process sets itself to IDLE priority. Summit and exact refuse more than 2 workers.

## Exactness against Java (all identical)

| Check | Java reference | Turbo |
|---|---|---|
| n=3 bolt / hollow from 0 | 18; 128 / 92 nodes | 18; 128 / 92, check mode |
| **n=4** bolt / hollow from 0 | **49**; 7,700 nodes, 1,064 cuts, 4,070 leaves, 3,630 tests | identical, check mode |
| **n=5** bolt from 0 | **120**; 535,692 / 115,925 / 241,204 / 294,488 | identical, check mode |
| **n=5** hollow from 0 | **120**; 404,625 / 83,429 / 186,322 / 218,303 | identical, check mode |
| n=5 bolt / hollow at 120 | 461,034 / 329,967 nodes | identical |
| n=7 Hollow 775 | 169,685,323 / 71,370,631 / 41,752,919 / 127,932,404 | identical |
| n=7 Bolt 775 | 240,596,593 / 101,315,363 / 59,082,367 / 181,514,226 | identical |
| n=7 Java timed prefixes at 472 | hollow 49,840,128 and 270,958,592 nodes; bolt 62,570,496 | identical cuts, leaves and tests at those node counts |
| n=7 Summit 745 (bolt, 2 workers) | per-column nodes, cuts, leaves, jobs in `summit745.txt` | identical in all 4 columns ([log](summit745_bolt.txt)) |
| n=7 Summit 775 (bolt, 1 worker) | 240,603,562 | identical |

**Source provenance.** Flow, Bolt and Summit match the SHA-256 hashes in `proof_astra/round3-sha256.txt`. Hollow.java has no recorded hash. Gale.java no longer matches its Round 3 hash because Round 4 added the optional `link` send/receive lanes. Turbo ports only the non-link table, which those fields do not touch. Turbo reproduces the *Round 3* logs exactly (Summit 745 per column, Bolt 775, Hollow 775, the matched timed prefix). So the ported table behaves exactly like the Round 3 code on those trees. The fresh Hollow 720 and 710 runs here do not depend on the Round 3 Summit 720 log. Soundness of the cap itself still rests on Astra's Round 2/3 argument and audits (JetAudit, HollowAudit).

"check" mode compares the incremental tile codes with fresh encodings and `fast()` with Gale's non-incremental `bound()` at every test, as Java's `-Dcheck=true` does. Bonus: `turbo run 6 bolt 233 0` completed in 5,734,084,167 nodes with no board above 233. That run was given the 233 incumbent, so it is not a from-zero proof. See [checks.txt](checks.txt). Hollow Summit 720 also reproves 720 in 3,089,081,692 nodes and 107.3 s ([log](summit720_hollow.txt)).

## Throughput (same machine, same time, under heavy load from other jobs)

| Run | Java | Turbo | Speedup |
|---|---:|---:|---:|
| 5x5 hollow from 0, median of 5 | 0.0324 s | 0.0172 s | 1.9x |
| 7x7 hollow at 472, 30 s, 1 worker | 9.03 M nodes/s | 16.03 M nodes/s | 1.78x |
| 7x7 Summit 775, 1 worker, search only | ~25.2 s (~9.5 M/s) | 15.0 s (16.0 M/s) | ~1.7x |
| 7x7 ceiling 720, 2 workers | Bolt 175.5 s (Round 3 log) | Hollow 107.3 s | 1.64x wall (Hollow also has 30% fewer nodes) |

All 12 logical CPUs were 30 to 85% busy with other processes during these runs. Absolute rates move by about 20% between runs. The interleaved A/B pairs are the reliable comparison. On a quiet machine Turbo reached about 17.6 to 19 M nodes/s on one worker.

## What made it faster, and what did not

* **Kept:** an int8 bordered grid; precomputed slot offsets and masks per (tiling, cell, port); compile-time board constants (`Engine<N>`), so `sum/scale` is a shift rather than an `idiv`; one 128-byte frame per depth with the eight tile codes in a single AVX2 register; branch-free flips; children copy the frame instead of running an undo pass; a prefetch of tiling 1 before tiling 0 is evaluated.
* **Measured, not kept:** interleaving 2 to 16 independent job searches per thread with prefetch (`LANES>0`) was 5 to 25% slower. It kept identical counts. The cap test costs about 62 ns per test, measured by recording and replaying every cut decision. That cost is spread over cache-resident and DRAM lines, and interleaved lanes evict each other's hot lines. Look-ahead child prefetch, a branchless corridor variant and PGO were also slower or within noise. Large pages need SeLockMemoryPrivilege, which this account lacks.

## Projections (extrapolations, not runs)

* Ceiling cost grew 1.635x per 10 points from 720 (3.09 G nodes) to 710 (5.05 G nodes). At about 30 M nodes/s on 2 workers that implies roughly 4.5 min for 700, 12 min for 680 and about 55 min for 650.
* Full 7x7 proof at 472: Round 3's frontier estimate for Hollow is 60.95 trillion nodes. At 16 M nodes/s per worker that is about 44 worker-days, or about 22 days on 2 workers (about 15 days on 3). A stronger bound, rather than raw speed, is still what makes the full proof practical.
