# Nearly-Symmetric Midpoint Search (Opus #2), OEIS A350155 7x7

Goal: find an asymmetric 7x7 board with more than 472 hits, by growing both halves of the trajectory from a
time-reversal midpoint whose configuration is symmetric except for k broken mirror pairs.

## Method

* Time reversal means: reverse the beam and swap every `\` with `/`. A midpoint state (config m, beam state)
  defines a real board. The forward half F runs on m until it exits. The backward half B runs on swap(m),
  starting from the reversed state, until it exits. The initial board is swap(B's final grid). Total hits = hF + hB.
  The board is valid (OEIS rules) iff one end of the path is a corner port. All 8 corner ports are equivalent under
  the dihedral group, and either end can serve as the entry. Boards are normalized to enter at the top of column 0, moving down.
* Classes:
  * **UD**: beam moves down through an EMPTY axis cell (3,c0), c0 = 0..3 (LR symmetry covers 4..6). Pairs
    (r,c) and (6-r,c) hold the same character.
  * **R180**: beam passes through the EMPTY center, moving down or right. Pairs (p, 48-p) hold swapped characters.
* Budget k: up to k pairs may disagree.
* **NsFast2** (main engine) is an exact, duplicate-free lazy DFS. When a beam first touches a pair, both cells are
  assigned symmetrically (3 ways). When a beam first enters a cell that coupling assigned but no beam has used yet,
  it may *retroactively* change that cell to one of the 2 other values (one break), since no history depends on it.
  B is simulated separately once any break exists. With no break, B is the mirror of F (a pure palindrome).
* **Exact prune, WLOG hF >= hB.** Swapping the roles of F and B maps the midpoint (m, down) to (m o s, down) in the
  same class, with the same number of breaks. So the B phase is only run when hF >= minF. With minF=190, every
  near-symmetric board with 381 or more hits is found. Beating 472 needs only minF=237.
* The engine was checked against cases where the answer is known (all exhaustive):
  * 5x5, k=0: 120, the optimum.
  * 4x4, k=3: **49**, the true asymmetric optimum. k <= 2 gives only 46.
  * 6x6, k=2: **233**, the true asymmetric optimum (the OEIS board and a second 233 board). k <= 1 gives only 202.
  * `midscan2.py`: the 6x6 optimum is 2 broken pairs from an LR palindrome at t=119. The 8x8 record (810) is
    2 broken pairs from an LR palindrome at t=405, exactly half of 810. The breaks are touched within the first ~30 hits
    after the midpoint (`breakanat.py`), so the two halves diverge early, and the symmetrized boards are tiny (36-66 hits).
* NRPA over the same tree (`NsNrpa.java`) was tried and is weak. On 6x6 k=2 it reaches only 173 in 30M rollouts,
  while the exhaustive search finds 233 in 15 s. Exhaustive enumeration is the right tool for this landscape.

## Files

* `NearSym.java`: reference exhaustive engine (break declared at first touch), Knuth probe estimator, board builder
  with built-in re-simulation check.
* `NsFast.java`: allocation-free version of NearSym (same tree).
* `NsFast2.java`: retroactive-break, duplicate-free engine, used for all 7x7 production runs.
* `NsNrpa.java`: NRPA over the lazy tree (negative result).
* `midscan.py`, `midscan2.py`, `breakanat.py`: near-symmetry anatomy of known optimal boards.
* `verify.py` (independent Python sim) and `VerifyRef.java` (calls `LaserSearch.refSim`): dual verification.
* `chain.ps1`, `launch.ps1`: run jobs at Idle priority, one thread each.
* `logs/`: run logs. `out/`: result files (boards with 381 or more hits plus summaries).

## Results

See RESULTS.md.
