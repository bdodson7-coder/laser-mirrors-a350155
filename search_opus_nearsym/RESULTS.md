# Results: Nearly-Symmetric Midpoint Search, 7x7 (Opus #2, 2026-12-17/18)

All counts below come from the exact, duplicate-free engine `NsFast2`. The prune is WLOG hF >= hB with
minF=190, so every near-symmetric board with 381 or more hits in each completed class is covered.
Entry convention: the beam enters the **top of column 0, moving down** (col=0), following OEIS A350155.

## New best asymmetric 7x7 board: 394 (previous asymmetric best: 380)

```
V
\\/\\.\
/.//\\/
\/\\\\\
././\\.
\\\/\//
\.\\\//
\\\\/./
```
* Verified with col=0: `LaserSearch.refSim` = **394** (`VerifyRef.java`), independent Python sim = **394** (`verify.py`).
* The board has exactly 1 broken pair relative to a UD palindrome, at hit t=202. Its distances to the other classes are
  TR 14 and AT 15, and it has no LR or R180 midpoint state. It has no exact palindrome midpoint, so it is genuinely asymmetric.
* Found by the UD k=1 search. File: `best_asym_7x7_394.txt`.

## Search coverage (7x7)

| class | k | status | leaves | time (1 Idle thread) | best near-symmetric (two-sided) valid | boards >= 381 |
|---|---|---|---|---|---|---|
| R180 | 1 | **exhaustive, done** | 6.2e9 | 16 min | 304 | none |
| UD (c0=0..3) | 1 | **exhaustive, done** | 6.4e10 | 2.1 h | **394** | 394 (asymmetric) |
| R180 | 2 | **exhaustive, done** | 5.5e10 | 2.05 h | 428* | 428*, 382* |
| UD (c0=0..3) | 2 | running (2 Idle threads, 12 h cap), resumable | est. about 2e11 | about 10 h | see `logs/ud2.log`, `out/ud_k2.txt` | |

\* Both are **exact R180 palindromes**: the published 428 board, and a 382 board that is a palindrome at t=191. The search reached
them through a different center crossing, where the configuration happens to show 2 broken pairs. `classify.py` flags them.
They are not asymmetric.

**Conclusion so far:** near-symmetric midpoints with k <= 1 (UD and R180) and k = 2 (R180) do **not** beat 472.
UD k=2 is the remaining open case and is in progress.

## Why k=2 is the relevant budget (calibration on known optima)
* 4x4: the asymmetric optimum 49 appears first at k=3 (UD-even). k <= 2 gives only 46. Exhaustive.
* 6x6: the asymmetric optimum 233 appears first at k=2. k <= 1 gives only 202. Exhaustive, 15 s.
* 8x8: the record 810 is 2 broken pairs from an LR palindrome at t=405, exactly half of 810.
* In these optima the breaks are touched within about 30 hits of the midpoint, so the halves diverge early. Symmetrizing them
  yields tiny boards (36-66 hits). Editing long palindromes, including 472, therefore cannot reach this structure.
* Only a tiny number of B phases ever run: 96 in R180 k=1, 1019 in UD k=1, 3660 in R180 k=2. After a break, F reaching
  190 or more hits is extremely rare, which is why exhaustive search, not sampling, is required.

## Negative results
* NRPA on the same lazy tree (`NsNrpa.java`) reaches only 173 on 6x6 k=2, where the true optimum is 233.

## Bug note for other agents
`records/pal_search2/TimePin.java` `build()` rotates with `ed=(ed+1)%4`. For the rotation (r,c)->(c,N-1-r), the
correct update is `ed=(ed+3)%4`. The bug only shows when the entry port is not already top/down. Its sanity check
compares totals, not the rebuilt board, so it can print a wrong canonical board. NearSym uses the corrected version
and re-simulates every board.

## Resume UD k=2 if interrupted
Find the last `nextIdx` in `logs/ud2.log`, then run:
`powershell -File chain.ps1 ud2b "-DminF=190 -Dsplit=9 NsFast2 7 UD 2 2 43200 0,1,2,3 381 out/ud_k2.txt <nextIdx>"`
Task order is a fixed shuffle (seed 7), so a partial run covers a uniform random sample of the subtrees.
