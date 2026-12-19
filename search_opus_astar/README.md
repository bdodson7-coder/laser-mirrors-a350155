# search_opus_astar: entry-column audit + Hollow-guided best-first search (7x7, OEIS A350155)

Date: 2026-12-17/18. Every run used Windows Idle priority, `-XX:ActiveProcessorCount=1`, and at most 2 processes at once.
Read-only inputs: `proof_astra/{Flow,Gale,Bolt,Hollow}.java`, copied verbatim to `astra/` (hashes in `astra/SOURCE_SHA256.txt`).

## 1. Were columns 1, 2, 3 covered by the palindrome searches? Yes, all 28 entry ports were.

The palindrome searches (`records/pal_search*/Pal*.java`) are **rooted at the trajectory's time midpoint**,
not at the entry. Each one runs the half-trajectory outward and accepts an exit **anywhere** on the boundary.
The entry port of the full board is the symmetry image of that exit. So the old 472 / 428 / 273 maxima were already
maxima over all 4n = 28 ports. The old code just never printed the column.

`PalCols.java` re-runs all three involution classes exhaustively. It uses an in-place undo DFS and
buckets the best score by the normalized entry column `col = min(k, 6-k)`, where k is the exit's position along its side.
Every best board is rebuilt as a full initial board, rotated so the beam enters at the top moving down, and re-simulated.

| class (7x7) | leaves | col 0 | col 1 | col 2 | col 3 |
|---|---:|---:|---:|---:|---:|
| UD (row reflection + time reversal) | 14,433,996,898 | **472** | 422 | 384 | 358 |
| R180 (180 deg rotation + time reversal) | 830,542,092 | **428** | 360 | 352 | 368 |
| T (transpose + time reversal) | 166,285,604 | **273** | 269 | 271 | 267 |

The UD leaf count matches the earlier PalUD run (14.4G), so this is the same tree.
On 5x5 the same code gives UD 120/114/110, which reproduces the proven a(5)=120.
Boards: `out/palcols7_{UD,R180,T}.txt` (each re-simulated, "resim=... OK").
**Conclusion: no symmetric (palindromic) 7x7 board beats 472 at any entry column. That search space is exhausted.**

## 2. Best-first / beam search ordered by Astra's Hollow bound (`AStar.java`)

* Tree: Astra's lazy tree exactly. The beam enters the top of column s = 0..3 (all 28 ports by symmetry, no pattern symmetry imposed) and branches into empty, `\` or `/` at the first visit to an unknown cell.
* Node: the **initial** board (2 bits per cell) plus the entry column. The state is recovered by replay, which works because the lazy tree has no transpositions.
* Bound: `U = min(Hollow.fast(p,d,0), Hollow.fast(p,d,1))`, Astra's code unchanged. A node is cut only if `hits + U <= 472`, which is sound.
* Order: key = `16*hits + W16*U` (W16 = 16 is A* order on f = hits + U). In `dive` mode, pop the best node, greedily follow the best child down to a leaf or cut, and push the siblings.
* Beam: when the heap reaches 12M nodes, the lowest-key half is dropped. **These runs are not exhaustive.** Each log reports the largest f dropped (`droppedMaxF`).
* Restarts: with `-Dnoise=R`, each episode adds random 0..R key noise. When the beam empties, the next episode starts fresh with a new seed.

Sanity checks:
* n=5 at incumbent 119: both `pure` and `dive` exhaust the tree and find 120 (165,833 expansions each).
* 6x6 ordering test at incumbent 232, 60 s each, 1 core (`out/cmp6_*.log`):

| order | best leaf in 60 s |
|---|---:|
| DFS (same pruning) | 205 |
| A* dive (W16=16) | 209 |
| pure A* | 212 |
| dive W16=4 | 216 |
| **dive W16=8 (hits + U/2)** | **233 = a(6) optimum, found at 52 s** |

7x7 runs (incumbent 472):

| run | order | episodes | wall s | child evals | leaves | nodes dropped (max f dropped) | best leaf |
|---|---|---:|---:|---:|---:|---:|---:|
| s7_dive8 | dive, W16=8, no noise | 1 (beam emptied) | 1,495 | 3.43G | 1.48G | 584M (819) | **407** |
| s7_dive11 | dive, W16=11, no noise | 1 (beam emptied) | 1,253 | 3.33G | 1.37G | 642M (793) | 363 |
| r7_dive8n | dive, W16=8, noise 48, seeds 101.. | 5 | 5,400 | 14.75G | 6.34G | 2.49G (821) | **407** |
| r7_dive10n | dive, W16=10, noise 48, seeds 202.. | 5 | 5,400 | 14.94G | 6.15G | 2.83G (801) | **407** |

**No 7x7 board above 472 was found.** About 15M leaves were scored in total, across all four entry columns.
The best asymmetric board is **407 at entry col 0**. Three independent runs converged on the same board, and one
other 407 board with a different trajectory appeared too. These are far below 472. The searches are beam-truncated:
nodes with f up to 821 were dropped, so none of this is evidence that 472 is optimal.
Every run except the noise-free s7 pair ran its full time. The noise-free beams emptied after about 25 minutes,
which is why the restart mode was added.

Assessment: even at W16=8, the Hollow ordering pulls the beam into one basin (the 407 family) on 7x7.
On 6x6 the same ordering hit the optimum in under a minute, but the 7x7 tree is about 4 orders of magnitude larger
(about 61 trillion nodes under Hollow at 472, by Astra's Frontier estimate), and U at the popped nodes is still 620 to 800.
The bound is not tight enough to steer a beam to a 473+ board. A real chance would need either the exact
search (Astra's projected 65 single-core days with Hollow) or a much tighter bound.

## Verification

`verify.py` is an independent Python simulator. It also tests whether the trajectory is a time-reversal palindrome
under any of the 8 square symmetries. `VerifyRef.java` scores boards with `LaserSearch.refSim`.
Run `python verify.py <file>` and `java -cp "classes;.." VerifyRef <file>`.

All 7x7 leaves scoring 381 or more from all runs are in `out/all_7x7_leaves_ge381.txt` (4 entries, 2 distinct boards):

```
col=0 pySim=407 javaRefSim=407 visits=421 exit=(0,-1) palindromeSym=NONE (asymmetric)   [3 runs]
V      
\\\\.\\
/\\/\\\
.\///\.
\///\//
\//\/\/
\.\////
\\\/.//

col=0 pySim=407 javaRefSim=407 visits=421 exit=(0,-1) palindromeSym=NONE (asymmetric)   [r7_dive8n]
V      
\\.//\\
/\\/\.\
/\\\///
/\/\\\\
.\/\\/.
\/\\///
\\.\\//
```
The 472 witness re-checks at 472 in both simulators and is classified as a palindrome (UD, which `verify.py` labels rot180+refl).

## Files
* `PalCols.java`: per-column exhaustive palindrome audit (`java PalCols 7 UD|R180|T out.txt`); `run_palcols.ps1`
* `AStar.java` + `astra/`: best-first search (`javac -d classes astra/*.java AStar.java`); `run_astar.ps1`
* `out/astar_*.log`: run logs; `out/leaves_*.txt`: all leaves scoring 381 or more; `out/FOUND_*`: any leaf above the incumbent (on 7x7 none exist)
