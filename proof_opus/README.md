# proof_opus: sound Branch-and-Bound for A350155. How far do flow bounds go?

Date: 2026-12-17. Machine: Ryzen 5 3600, Java 17, Python 3.13 + SciPy/HiGHS. All Java runs use MIN_PRIORITY threads, at most 3. Astra's jobs were running at the same time.

## Verdict (whiteboard version)

* **The bound is sound.** It never undercut the truth in 184,992 exact checks on 4x4. It never undercut along the 18, 49, 120, 233 and 472 trajectories either.
* **It proves the small cases.** OpusBnB proves 18, 49 and 120 for n = 3, 4, 5. Starting one below the optimum, it finds the optimum and then proves nothing beats it. n=5 takes 15 s on 3 threads. Plain DFS is actually faster there (2.3 s on 1 thread), because each bound test costs about 15 µs.
* **Pruning is weak: 7x on n=4, 12x on n=5, about 8x on n=6, about 5x on n=7.** Projected n=6 proof: about 2 days on 3 threads. Projected 7x7 proof: **650 to 4,000 single-thread years. Not feasible.**
* **This whole family of bounds is used up.** I took every per-cell counting fact (Astra's R ≤ L + 2U + e is one of them) and solved them together exactly as an LP, with exit conditioning and parity. That LP reaches only 8.8x on 4x4, against 6.9x for my cheap version. No cleverer use of per-cell inequalities will fix this.
* **Astra's chronological rectangles (Wind) are about 17x stronger than my bound on 5x5.** Wind projects to about 1.5 single-core years on 7x7, so about 6 months on 3 threads if the estimate holds. That is the best route we have. It is still about 10 to 50 times short of a comfortable proof.
* **Single biggest bottleneck: these bounds lose the global time order of the path.** A bound only counts how often each region is visited, not in what order. Evidence: fix the whole 472 board, so nothing is unknown, and the strongest relaxation I could build still says **545**. That relaxation is Astra's pinwheel tiling with exact per-tile automata, *optimal* directed port charges and exit conditioning. Plain per-cell counting says 583. Even complete knowledge of the board leaves a 15 to 23% gap, so tuning charges (Astra's Round 3 plan) cannot get below that floor. The next gain needs constraints on the *order* in which neighbouring regions hand the beam to each other.
* **Memoization cannot help, and here is a proof.** The dynamics are reversible. Run backwards from a node (position, direction, current board on visited cells), and the beam retraces the whole history back to the entry, because it never touches an unvisited cell. So every node of the lazy tree has exactly one history: there are no transpositions to cache.

## The bound U(state) and its proof

**State.** The beam is about to enter cell P moving in direction d. Visited cells have known *current* values. Unvisited cells are unknown. h hits have been made so far.

**Per-cell fact.** Fix any completion of the board. Look only at the future trajectory. For a cell X, let U, R, D, L be the number of future crossings of its four sides. For the current cell P, add 1 on the side the beam is arriving through (the "stub"). At a mirror, every hit pairs one vertical port with one horizontal port. Let a, b, c, d count turns between UR, RD, DL and LU, in either direction. Then

    U = a + d,  R = a + b,  D = b + c,  L = c + d,  hits = U + D = L + R.

'\' turns are a + c and '/' turns are b + d. The mirror flips on every hit, so the two classes alternate in time. Put k = (b + d) − (a + c). Then k ∈ {−1, 0} if X is currently '\', k ∈ {0, 1} if currently '/', and k ∈ [−1, 1] if unknown. Identities such as R − L = 2a − 2d + k = 2b − 2c − k, together with a ≤ U and b ≤ D, give eight inequalities:

    R ≤ L + 2U + kmax    R ≤ L + 2D − kmin    L ≤ R + 2U − kmin    L ≤ R + 2D + kmax
    U ≤ D + 2L − kmin    U ≤ D + 2R + kmax    D ≤ U + 2L + kmax    D ≤ U + 2R − kmin

Known mirrors also satisfy R, L ≤ U + D and U, D ≤ L + R. An empty cell has U = D and L = R. An unknown cell is either empty or a mirror, so it gets the eight inequalities with k ∈ [−1, 1], plus U ≤ max(D, L + R) and the matching rotations. Any boundary side has 0 future crossings, except the exit side, which has exactly 1.

**Propagation (sound by induction).** Fix an exit edge E. Start with caps of 0 on boundary edges, 1 on E, and ∞ elsewhere. Repeatedly lower each port cap to the right-hand side of any inequality above, evaluated at the current caps. Every right-hand side is non-decreasing in the caps. So if all caps are at least the true counts before an update, they still are after it. Run to a fixpoint (at most 64 passes). Then

    B(E) = Σ over non-empty cells of min(capU + capD, capL + capR)

This is at least the true future hit count whenever the true exit is E, because hits at a mirror = U + D = L + R. Each hit switches the beam between vertical and horizontal travel. So the future hit count is odd exactly when the starting and exit orientations differ, and B(E) can be rounded down to that parity. A negative cap means exit E is impossible.

**U(state) = max over E of B(E).** Prune when h + U ≤ incumbent. Every completion does exit. The dynamics are reversible and the entry state has no predecessor inside the grid, so the path cannot cycle. Therefore the true exit is among the E considered, and U is never below the truth.

This is the same family of per-cell inequalities as Astra's Flow bound. I implemented it independently. It runs to a fixpoint instead of 4 sweeps and uses all 8 inequalities. At the 7x7 root it gives the same value as Astra (2664 for column 0). On the complete 472 board its minimum slack is 41 (Astra: 45).

## Soundness tests (all passed)

| Test | Result |
|---|---|
| `audit 3`: exact best suffix per exit vs B(E), every decision node | 231 nodes, 1,724 checks, 0 violations |
| `audit 4`: same | 24,845 nodes, 184,992 checks, 0 violations |
| n=3,4,5 from incumbent opt−1 | finds 18, 49, 120. Each board was re-checked by an independent coordinate simulator |
| n=3,4,5 from incumbent opt | "PROVED no board exceeds" 18 / 49 / 120 |
| 233 trajectory (6x6), bound at every step | unknown-future min slack 100, all-known 26, true-exit-only 26. Never negative |
| 472 trajectory (7x7), bound at every step | unknown-future min slack 219, all-known 41, true-exit-only 40. Never negative |
| Python LP bound (`lp_state.py 3/4`) vs exact subtree max at every node | 0 violations on 231 + 24,845 nodes |

## Benchmarks

Nodes are decision nodes (first visits to an unassigned cell), counted the same way for the plain and pruned trees.

| n | plain nodes | OpusBnB nodes (inc = opt) | node ratio | wall clock |
|---|---:|---:|---:|---|
| 3 | 231 | 63 | 3.7x | 0.02 s |
| 4 | 24,845 | 3,588 | 6.9x | 0.08 s (plain 0.003 s) |
| 5 | 32,341,134 | 2,681,891 | 12.1x | 13 to 15 s on 3 threads (plain 2.25 s on 1 thread) |
| 6 (est., 110 s, 2 threads) | 1.94e11 ± 0.23e11 | 2.33e10 ± 0.28e10 | 8.4x | ≈ 2 days on 3 threads (projected) |
| 7 (est., 110 s, 2 threads, inc = 472) | 2.22e16 ± 0.86e16 | 4.2e15 ± 2.5e15 | 5.2x | 650 to 4,000 single-thread years |

The estimator was checked on 5x5. It predicted 2.61e6 pruned and 3.03e7 plain nodes, against the real 2.68e6 and 3.23e7.

**Ceiling of the per-cell family on 4x4** (Python, exact LPs):

| bound | decision nodes | ratio |
|---|---:|---:|
| plain | 24,845 | 1x |
| LP of all per-cell constraints, no exit conditioning | 4,780 | 5.2x |
| OpusBnB fixpoint bound (exit conditioning + parity) | 3,588 | 6.9x |
| LP of all per-cell constraints with exit conditioning + parity (the family's best) | 2,826 | 8.8x |
| Astra's Wind (chronological 3x4 rectangles), 5x5 for comparison | ≈ 154k vs 32.3M on 5x5 | ≈ 210x on 5x5 |

The Wind entry converts Astra's call count to decision nodes. Astra reports 462,996 calls for "verify 120", and calls run about 3 times decision nodes.

## Relaxation-gap experiments (why every flow bound stalls)

Root LP over the whole board, maximised over all boards (`lp_root.py`). True values are 6, 18, 49, 120, 233 and at least 472:

| n | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|
| LP | 7.1 | 28.8 | 111 | 321 | 1039 | 2767 |
| IP | 6 | 26 | 102 | 306 | 958 | 2658 |

The LP grows about 3x per size while the truth grows about 2x per size. Integrality does not help.

**Window automata** (`window_lp.py`): each k x k tile is replaced by its exact finite automaton. The beam enters, runs inside with flips, and leaves. Tiles are coupled by directed port flows. This LP is the best possible Lagrangian "charges" bound for that tiling. A single tile covering the whole board is exact (18 and 49 come out exactly, which checks the code).

| complete board, all cells known | 1x1 | 2x2 | 3x3 | 4x4 | pinwheel 3x4 (Astra) | + exit conditioning |
|---|---:|---:|---:|---:|---:|---:|
| 4x4 board scoring 49 | 60 | 60 | 59.6 | 49 (whole board) | | |
| 7x7 board scoring 472 | 583 | 583 | 583 | 583 | 583 | 545 (1x1 with exit conditioning: 561) |

At the 5x5 root, all cells unknown, the window LP does help: pinwheel 210 vs 1x1 LP 321 for column 0. That is because a tile keeps each unknown cell one fixed type, while a per-cell bound lets an unknown cell act as empty and as a mirror at once. This is why Wind beats per-cell bounds so clearly. But once the board is known, windows recover essentially nothing. The remaining slack is about which neighbouring region hands the beam back, and when, which no local table and no price vector can express.

## Files

* `OpusBnB.java`: solver. Modes: `plain n`, `prove n inc [threads] [maxSec]`, `audit n`, `traj board.txt`, `estimate n inc seconds [threads]`.
* `Plain.java`: minimal unbounded lazy DFS (tree sizes).
* `lp_root.py`: root LP/IP. `lp_fixed.py`: LP with a fixed board. `lp_state.py`: LP-from-state bound with exhaustive soundness check. `lp_bnb.py` and `lp_bnb_exit.py`: Python B&B with LP bounds.
* `window_lp.py`, `pinwheel.py`, `exitfloor.py`, `wtest.py`, `diag472.py`: window-automaton experiments.
* `witnesses/`: copies of the witness boards (3 to 7), each re-scored by my own simulator.
* `est6.txt`, `est7.txt`, `exitlp.txt`: raw logs.

## Reproduce

```
cd proof_opus
javac OpusBnB.java
java OpusBnB audit 4
java OpusBnB traj witnesses/board6.txt
java OpusBnB traj witnesses/board7.txt
java OpusBnB prove 5 119 3     # finds 120
java OpusBnB prove 5 120 3     # proves no board > 120
java OpusBnB estimate 7 472 110 2
python window_lp.py; python pinwheel.py; python exitfloor.py
```
