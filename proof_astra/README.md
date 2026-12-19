> **Round 3** proves **A(6) = 233** and **472 <= A(7) <= 720**. See [the report and reproduction instructions](ROUND3.md), [the independent 6 proof](six-proof.txt), [the 720 proof](summit720.txt) and [the audit](round3-audit.txt). The previous [790 proof](WIND.md) is retained for comparison.

# A350155 • An integer flow bound for flipping mirrors

**Original cell-flow results** — 18, 49 and 120 for sizes 3, 4 and 5. For size 7 the interval is **472 through 2,250**. The upper endpoint follows from a completed deterministic search of 3,969,241 nodes in 11.698 seconds. The attempt at 2,240 ran out of time. The interval includes all entry positions and asymmetric boards. The size 6 search used the supplied 233 witness and was time-limited.

## Whiteboard argument

Take a reachable state just before a cell. Fix any completion of the board and the exit port. Count traversals on each *undirected* grid edge in the remaining trajectory. Boundary counts are zero except for a single exit. Add one incoming stub to the current cell only, even if the beam arrived along an internal edge. A stub is the pending arrival whose previous step lay outside this suffix.

Call a cell's four port counts U, R, D, L in clockwise order, including any stub. At a mirror let a, b, c, d count turns UR, RD, DL, LU in either direction. Then

    U = a + d       R = a + b
    D = b + c       L = c + d

The slash pairs RD and LU. The backslash pairs UR and DL. A flip after every visit makes these two classes alternate. Thus k = b + d − a − c is at most e, where e = 1 for a current slash or an unknown cell, and e = 0 for a current backslash. Consequently

    R − L = 2a − 2d + k ≤ 2U + e
    D − U = 2c − 2d + k ≤ 2L + e.

For an empty cell use R = L and D = U. It also satisfies the weaker unknown-cell inequalities. These formulas are monotone in the input caps. Sweep from the upper left, then rotate the argument through all four corners, interchanging mirror labels on odd rotations. Store the minimum of every independently valid cap. Add the stub when reading the source port and subtract it when writing that port's edge cap. A negative cap rules out the assumed exit.

Every mirror hit uses one vertical and one horizontal port. For each exit E, sum min(capU + capD, capL + capR) over all cells except known empties, including the stub in the local caps. This is B(E). Unknown cells may be empty, which contributes zero hits. **U(state) = max over possible exits E of B(E)**, with zero after exit. Early return of infinity upon seeing one B(E) exceed the remaining budget merely declines to prune.

For the true exit, induction on individual cap updates preserves upper bounds, so the sum and maximum are safe. The current score plus U can be compared with the incumbent. Every completion exits because the deterministic state transition has a unique inverse. Recover the previous cell along the travel direction, undo its flip, then undo its reflection. A boundary entry has no internal predecessor, so a finite-state path from entry cannot repeat. This argument applies to every lazy completion.

The program uses integers only. Starting from boundary edge counts at most 1, a first corner sweep needs at most 13 dependency layers on size 7. The conservative recurrence m(0)=1, m(i+1)=3m(i)+4 allows for the stub and gives m(13)=4,782,967. Thus 10,000,000 is a valid initial cap, and all intermediate values and sums fit signed 32-bit integers. The DFS flip stack has 100,000 slots, well above the computed root bounds. Capacity errors would throw, with no silent truncation.

### Certifying a ceiling

Ceiling.java keeps a bit for every possible exit. A path starting vertically has odd total hits exactly when it exits horizontally, so round a per-exit score cap down to the right parity. Drop the exit for the entire descendant subtree once the cap meets the target or the exit is impossible. Recurse on the first unknown cell's three possible values until no bits remain or the ray exits. No branch is omitted for heuristic reasons. A terminal exceeding the target raises an error. Rotation puts any entry at the top and reflection reduces the starting columns to the first ceil(n/2). Root caps for size 7 were 2664, 2432, 2360, 2345 in that order. See refine7.txt for the successful 2250 search, and ceiling7.txt for the looser ceilings and the 2200 timeout. A timed-out search provides no certificate at its target.

## Validation and timing

One idle-priority Java 17 search thread on a Ryzen 5 3600, process affinity limited to two logical processors. No GPU code was run. Times exclude setup and witness replay. A node is a DFS call including its deterministic corridor. Leaves are actual exits, with cuts counted separately. No symmetry assumption on mirror patterns.

| n | Optimum found from zero | Plain nodes | All-decision bound nodes | Node reduction | Plain seconds | Bound seconds |
|---|---:|---:|---:|---:|---:|---:|
| 3 | 18 | 695 | 254 | 2.74× | 0.00082 | 0.00059 |
| 4 | 49 | 74,537 | 14,252 | 5.23× | 0.00319 | 0.07228 |
| 5 | 120 | 97,023,405 | 10,289,208 | 9.43× | 2.952 | 25.083 |

The small runs include JVM warm-up effects. On size 5, a single check at depth 10 took 2.404 and 2.331 seconds for 81,212,322 nodes (1.19× fewer). Alternating plain runs took 2.729 and 2.726 seconds. See validate.txt and sparse5.txt.

Audit.java uses a separate coordinate-based replay with no pruning. It computed the exact best suffix for every reachable exit at every decision on sizes 3 and 4. All 1,493 and 160,147 exit-specific checks passed. Flow.verify replayed each witness and tested the full bound before *every* cell, both with unseen cells unknown and with all orientations supplied. The size 6 witness scored 233 in 259 cells, with minimum in-grid slack 26 in both modes. Size 7 scored 472 in 543 cells, minimum slack 45 in both modes. Both exit checks returned zero. Boards 3–6 were copied from the project reference simulator, board 7 from the raw 472 record.

## Larger trees and feasibility

The 5-second DFS samples in timed.txt measure throughput. The separate tree estimates in estimate6.txt and estimate7.txt use a fixed incumbent of 233 or 472. Each depth expands all three branches of every sampled live prefix. When the next frontier exceeds 5,000, sample uniformly without replacement and multiply the common weight by frontier size divided by 5,000. Even pruned prefixes continue in the baseline sample with a flag. Conditional expectation preserves each weighted sum, including descendants. Ten replicates give these means and empirical standard errors. They do not certify counts.

| n | Plain nodes ± SE | Bound nodes ± SE | Ratio | 5 s plain nodes | 5 s bound nodes |
|---|---:|---:|---:|---:|---:|
| 6 | (7.18 ± 0.13) × 10¹¹ | (7.80 ± 0.29) × 10¹⁰ | 9.20× | 166,068,224 | 827,392 |
| 7 | (5.46 ± 0.14) × 10¹⁶ | (6.14 ± 0.21) × 10¹⁵ | 8.89× | 167,006,208 | 454,656 |

The size 7 plain estimate corresponds to 3.64 × 10¹⁶ exit leaves under this counting convention. It exceeds the preliminary 2 × 10¹⁶ figure. No left-right duplication of entry columns outside the half-board is included.

* Size 6 plain search projects to about 6 hours. For one check at depth 19, sparse6.txt estimates 5.75 × 10¹¹ nodes and 1.91 × 10⁸ exit evaluations. At 33.2 million nodes/s plus roughly 0.74 microseconds per exit evaluation this is about 4.9 hours. Testing at every decision projects to about 67 hours by exit-evaluation cost or 131 hours by direct node-rate extrapolation.
* Size 7 plain search projects to about 52 single-worker years. A single depth-30 check (sparse7.txt) projects to roughly 42 years. The all-decision version needs an estimated 2.70 × 10¹⁶ exit evaluations, around 825 worker-years at the observed cost per case. Direct node-rate extrapolation gives roughly 2,150 years. Early DFS samples have a different mix of exit cases, so these are scale estimates. Even perfect scaling of the plain search to six cores would still take about 8.6 years. No RTX 3060 Ti speedup is assumed.
* To finish in one day on one worker at 33.4 million nodes/s, budget 2.89 × 10¹² nodes. A free bound would need roughly 18,900× pruning relative to plain enumeration, or another 2,130× beyond the current all-decision tree. At the measured 90,600 nodes/s the latter gap is about 784,000×. There is no uniform multiplier by which it is safe to divide U.
* In the first 5,000-prefix sample at depth 25, only 160 total score caps met 472. Median was 822 and the 99th percentile was 1,563. At depth 30 those were 648 and 1,316, with 864 cuts. By then even reaching the frontier costs about 3 × 10¹² plain nodes. A useful next bound must reject large subtrees earlier. The relaxation loses the chronological ordering of turns across neighboring cells. A joint two-cell or strip reachability table could reject incompatible flows.

## Reproduce

Run in this folder from a fresh PowerShell session. The initialization sets that session's priority and CPU affinity and limits Java to two logical processors. Flow accepts n,firstDepth,period,seconds[,sweeps]. A zero time limit runs to completion. A first depth of 99 disables the bound. Estimate accepts n,frontierSize,replicates,firstDepth,period. Ceiling accepts n,overallSeconds,targets... and prints proved=true only after all roots finish.

```powershell
. .\init.ps1
javac Flow.java Audit.java Estimate.java Ceiling.java
java Audit
java Flow 3,99,1,0 3,0,1,0 4,99,1,0 4,0,1,0 5,99,1,0 5,0,1,0 6 7
java Flow 5,10,99,0 5,99,1,0 5,10,99,0 5,99,1,0
java Flow 6,99,1,5 6,0,1,5 7,99,1,5 7,0,1,5
java Estimate 6 5000 10 0 1
java Estimate 7 5000 10 0 1
java Estimate 6 8000 10 19 99
java Estimate 7 8000 10 30 99
java Ceiling 4 3 49
java Ceiling 7 30 2250
```
