# FAMILY.md: infinite families for OEIS A350155 (family_opus)

## 0. Bottom line

**No infinite family that beats the Kamenetsky–Butin (2022) construction was found.**
The best formula that is proved for all n is still the 2022 one:

    f(n) = 7·2^(n-1) - 2n - 6     (n odd,  n >= 3)
    f(n) = 13·2^(n-2) - 2n - 6    (n even, n >= 4)
    with f(n+2) = 4 f(n) + 6n + 14

Best boards this project has for the requested range, checked by `verify_family.py`
on two independent simulators:

| n  | 2022 score f(n) | best known here | verdict |
|----|----------------:|----------------:|---------|
| 7  |   428 | **472** (`records/board_7x7_472_raw.txt`) | beats 2022 by 44, but it is a single board, not a family |
| 8  |   810 |   810 | equal to 2022 |
| 9  |  1768 |  1768 | equal to 2022 |
| 10 |  3302 |  3302 | equal to 2022 |
| 11 |  7140 |  7140 | equal to 2022 |
| 12 | 13282 | 13282 | equal to 2022 |

What this folder does contain:

* **A clean generator** (`family.py`) and **two independently written simulators**
  (`sim.py`, `sim_indep.py`). `verify_family.py` checks every board and score in sections 0–2.
  The search results in section 4 come with their programs and logs.
* **A proof of the 2022 closed form for every n**, with a machine-checked ring lemma that
  treats the core as a black box (section 2, `ring_lemma.py`).
* **An exact criterion** that any new core must meet to beat the 2022 family (section 3).
* **Rigidity results** (section 4). Across many exhaustively searched design spaces, the
  2022 ring and core come out optimal or unique.
* **Why 120, 233 and 472 cannot seed a family** (section 5). After their long run, every
  pass is short and nothing resets them. Every ring and frame tried around them falls far
  below 2022.

---

## 1. Files (all in `family_opus/`)

| file | content |
|------|---------|
| `family.py` | generator: `ring2022(core)`, `kb2022(n)`, `kb2022_formula(n)`, record boards, `best_known(n)` |
| `sim.py` | simulator #1: string grid, `(dr, dc)` direction vectors |
| `sim_indep.py` | simulator #2, sharing no code with #1: flat bytearray, direction indices, lookup tables |
| `verify_family.py` | checks every board and score claim; output saved in `verify_family.log` |
| `ring_lemma.py` | machine check of the ring lemma with a black-box core (section 2) |
| `cpp/*.cpp`, `cpp/*.log`, `cpp/*.txt` | exhaustive C++ searches (section 4) and their logs |
| `scan/*.py`, `scan/*.log` | abstract ring and frame designers (section 4) and their logs |
| `trace_ring.py`, `ring.py`, `ring_designer.py`, `core_search.cpp`, `compat5.txt`, ... | tools from the earlier Opus run, reused here |

Reproduce: `python verify_family.py` (under a second) and `python ring_lemma.py`.

---

## 2. The 2022 family, with a proof of its closed form for all n

### 2.1 Interface

Fix an m×m board K (the *core*) in its initial state S0. K **satisfies I(c, rB, rC)** if all
three of the following hold.

* **M.** From S0, a beam entering the top of column 0 moving down makes `c` hits and leaves
  through the bottom of column m-1, moving down. Call the resulting state S1.
* **B.** From S1, a beam entering the bottom of column 0 moving up makes `rB` hits and leaves
  through the top of column m-1. Afterwards the board is exactly S0 again.
* **C.** From S1, a beam entering the top of column m-1 moving down makes `rC` hits and leaves
  through the bottom of column 0. Afterwards the board is exactly S0 again.

### 2.2 Ring

`ring2022(K)` is the (m+2)×(m+2) board with K in the middle. Writing N = m+2, it has
`\` at (0,0), (0,1), (0,N-2), (0,N-1), (N-1,0), (N-1,1) and `/` at (N-1,N-2), (N-1,N-1).
Every other ring cell is empty.

### 2.3 Ring lemma

> If K (m ≥ 2) satisfies I(c, rB, rC), then ring2022(K) satisfies
> **I(4c + 2rB + rC + 20, rB + 4, rC + 4).**

*Proof.* Follow the beam through the wrapped board. Ring cells are simulated exactly. The core
is a black box that may be entered only as (S0, top of col 0) = M, (S1, bottom of col 0) = B
or (S1, top of col m-1) = C.

Notation: `T[j]` is ring cell (0, j) and `B[j]` is ring cell (N-1, j). Negative j counts from
the right, so `T[-1]` = (0, N-1) and `B[-2]` = (N-1, N-2). Bold letters are complete core
passes.

    M' : T[0] T[1] M B[-2] B[1] B T[-2] T[1] M B[-2] B[-1]   T[-1] T[-2] C B[1] B[0]   T[0] T[1] M B[-2] B[1] B T[-2] T[1] M B[-2] B[-1]
         = 4 M + 2 B + 1 C + 20 ring hits; leaves through the bottom of column N-1
    B' : B[0] B[1] B T[-2] T[-1]      = 1 B + 4 ring hits; leaves through the top of column N-1
    C' : T[-1] T[-2] C B[1] B[0]      = 1 C + 4 ring hits; leaves through the bottom of column 0

The trace checks four things.

1. Each core entry is a controlled one, and the core state goes S0 → S1 → S0 → … in step
   with the passes. After M' the core is in S1.
2. M' leaves through the bottom of column N-1, which is the M-condition for the big board.
   Call its final state S1'.
3. Started from S1', B' leaves through the top of column N-1, and C' leaves through the bottom
   of column 0. After either one, all 8 ring mirrors and the core (back in S0) are exactly
   as they started.
4. The hit counts are the ones stated above.

Only the 8 cells at ring positions 0, 1, N-2 and N-1 hold mirrors, and every core pass begins
and ends on ring row 0 or row N-1. Between two events the beam therefore travels in a straight
line through empty cells. The size m changes only the lengths of these straight runs. It never
changes which cell comes next or how many hits occur, so the event sequence is the same for
every m ≥ 2.

`ring_lemma.py` performs exactly this black-box trace for m = 2…60. It confirms that the
sequences are identical, and it would raise `UncontrolledPass` if the core were ever entered
any other way. It never is. ∎

The structure is "2L + bridge". L = `T[0] T[1] M … M B[-2] B[-1]` (2 M, 1 B, 8 ring hits) runs
twice, and the bridge `T[-1] T[-2] C B[1] B[0]` resets the core between the two runs. The 120
and 472 records have the same overall shape (section 5).

### 2.4 Theorem (2022 family)

Define kb2022(n) as `SEED3` (odd n) or `SEED4` (even n), wrapped by `ring2022` until it is n×n.
Then kb2022(n) satisfies I(p(n), 2n-2, 2n-2) for all n ≥ 3, where

    p(n) = 7·2^(n-1) - 2n - 6  (n odd),    p(n) = 13·2^(n-2) - 2n - 6  (n even).

In particular kb2022(n) scores p(n) from the top of column 0, so a(n) ≥ p(n).

*Proof.*

* **Base cases**, by direct simulation (`verify_family.py`): SEED3 satisfies I(16, 4, 4) and
  SEED4 satisfies I(38, 6, 6).
* **Step.** The lemma gives rB(n+2) = rB(n) + 4. Starting from 4 (n = 3) or 6 (n = 4), this
  gives rB(n) = 2n - 2, and likewise rC(n) = 2n - 2. Then
  `p(n+2) = 4p(n) + 2(2n-2) + (2n-2) + 20 = 4p(n) + 6n + 14`.
* **Closed forms.** They satisfy this recurrence:
  * odd: 4(7·2^(n-1) - 2n - 6) + 6n + 14 = 7·2^(n+1) - 2n - 10 = 7·2^((n+2)-1) - 2(n+2) - 6;
  * even: 4(13·2^(n-2) - 2n - 6) + 6n + 14 = 13·2^n - 2n - 10 = 13·2^((n+2)-2) - 2(n+2) - 6.

  They also match the base values: p(3) = 28 - 12 = 16 and p(4) = 52 - 14 = 38. ∎

Numerical confirmation (`verify_family.log`): for n = 3…16 the T0 score on both simulators
equals p(n). The full interface (c, rB, rC) = (p(n), 2n-2, 2n-2), including exact state
restoration, holds on the concrete boards. kb2022(7) and kb2022(8) are exactly the published
428 and 810 boards. For n = 7…12, T0 is also the best of the 4n ports.

---

## 3. What a better family would have to do

Iterate the lemma k times from a seed core with interface (c, rB, rC) at size m:

    c_k = A·4^k - 4k - (2rB + rC + 24)/3,     with  3A = 3c + 2rB + rC + 24.

(Check with the 2022 5×5 seed (96, 8, 8): A = 112, c_k = 112·4^k - 4k - 16 = 96, 428, 1768, 7140, …)

So for this ring the **family constant is 3A**. Take two seeds of the same size. The one with
larger 3A wins at every size m + 2k from some small k on, because
c_k - c'_k = (A - A')·4^k - const. The 2022 values are:

| seed size m | 3 | 4 | 5 | 6 | 7 | 8 | 9 |
|---|---|---|---|---|---|---|---|
| 2022 core score c | 16 | 38 | 96 | 190 | 428 | 810 | 1768 |
| 2022 3A           | 84 | 156 | 336 | 624 | 1344 | 2496 | 5376 |

Hence a new odd family through the 2022 ring needs, for example, a 7×7 core with the 2022
interface and 3c + 2rB + rC > 1320. With short resets (rB, rC ≈ 12), that means **c > 428**
for a core that can still be reset. A free board is not enough: 472 has no reset (section 5).

Asymptotically the 2022 family scores about 3.5·2^n (odd n) and 3.25·2^n (even n). The
records sit above both: 233 = 3.64·2^6 and 472 = 3.69·2^7. A construction that doubled per
unit of size, seeded with one of them, would therefore beat 2022 for every n. Sections 4.5
and 5 search for such a doubling and find none.

---

## 4. Searches: the 2022 construction is rigid

Unless marked *inconclusive*, every search below is exhaustive in its space.

### 4.1 Cores with the 2022 interface (`cpp/core2022.cpp`, ranked by 3A)

* **m = 4:** two optimal cores, both (38, 6, 6) with 3A = 156, equal to 2022. One is SEED4;
  the other swaps its two middle rows. (`cpp/c4_dump.txt`)
* **m = 5:** the unique optimum is 3A = 336, the 2022 core (c = 96). 4087 compatible cores,
  3.67·10^7 nodes. (`cpp/c5.log`, `cpp/c5_dump.txt`)
* **m = 6:** complete. 2.73·10^11 nodes, in line with the Knuth estimate of 2.6·10^11
  (`cpp/knuth6.cpp`); 1,010,194 compatible cores. The optimum is 3A = 624, **equal to 2022**,
  reached by 2 cores, both (190, 10, 10). One is the 2022 core; the other swaps its two middle
  rows and gives the same family (810, 3302, …). Next best: 3A = 588.
  (`cpp/c6.log`, `cpp/c6_dump.txt`)
* **m = 7:** about 1.4·10^16 nodes, out of reach on CPU.

### 4.2 One-thick rings around an abstract 2-state core

* `ring_designer.py` (2022 interface, m = 5): exactly one ring, the 2022 ring.
* `scan/joint_designer.py`, `scan/joint_scan.py`: entry P ∈ {T0, T1, Tc}, any exit Q, up to 3
  lazily discovered reset passes, at most 10 core calls. The only self-reproducing design is
  2022, with M' = 4M + 2B + C and ρ = 4. (`scan/joint_scan_10.log`)
* `scan/joint_frame_x.py`: the core may also end in S0. Still only the 2022 ring, in its 8
  orientations.
* `cpp/freering.cpp`: free outermost ring around the abstract 2022 core, all entry ports.
  Max **4M + 2B + C + 20**.
* Structural reason: in a 1-thick ring every side mirror alternates between its two edges on
  successive uses, and a corner is a one-shot gate (it passes the beam once, then ejects it).
  For a core with the 2022 interface this forces the L1 L2 L1 shape: L1 avoids the corners
  and uses B, L2 uses all four corners and uses C. That gives at most 4 M calls per ring. For
  other 2-state interfaces the scans above show the same limit, by search rather than proof.

### 4.3 Two-thick frames

* `cpp/palframe.cpp` (R180∘T-palindromic frames, 2022 interface, t = 2): complete,
  7.0·10^7 nodes, 104 self-reproducing designs. The only one with 16 M calls is 2022∘2022,
  **16M + 10B + 5C + 112**; all the others have 4. (`cpp/pf_5_2.log`, `cpp/pf_5_2.txt`)
* `cpp/palfree.cpp` (same symmetry, any exit): t = 1 max 4M + 2B + C + 20; t = 2 max
  16M + 10B + 5C + 112. (`cpp/pfree_5_1.txt`, `cpp/pfree_5_2.txt`)
* `cpp/palgen.cpp` + `scan/palgen_enum.py`: every R180∘T-invariant 2-state interface with one
  or two self-symmetric resets, m = 5, t = 2. 600 + 570 runs, none above 16 M calls.
  (`scan/palgen_enum_m5_t2_one.log`, `scan/palgen_enum_m5_t2_two.log`)
* `cpp/freering_preset.cpp`: free outer ring around (2022 ring + abstract core), exhaustive,
  396,780 nodes. Max 16M + 10B + 5C + 112.
* `scan/frame_designer.py`, asymmetric frames:
  * L-frames (0,1,0,1): 0 designs.
  * 1.5-frames (1,2,1,2), (2,1,2,1), (1,2,2,1), (2,1,1,2): complete, factor at most 4. The only
    new design, 4M + 3B + 24, grows by +3 in size.
* *Inconclusive:*
  * non-symmetric 2-thick search, `scan/thick2_run.py`: hit its node caps at 2·10^7 and
    4·10^8 with 0 designs;
  * `cpp/freering.cpp` t = 2: stopped at 2.6·10^10 nodes with max 6 M calls (`cpp/fr_5_2.log`);
  * 2-thick L-frames, `scan/jf_L2.py`: 22 of 50 (P,Q) pairs run, 8 complete with 0 designs,
    14 timeouts (`scan/jf_L2.log`).

### 4.4 Free rings around concrete cores (`cpp/ringfree_conc.cpp`: every ring cell free, every entry port)

Sections 4.4–4.6 are reproduced by `cpp/run_ring_checks.sh`, with output in `cpp/ring_checks.log`.

| core | new size | best possible ring | 2022 at that size |
|------|---------:|-------------------:|------------------:|
| 2022 3×3 (16)  | 5  |   96 |   96 |
| 2022 5×5 (96)  | 7  |  428 |  428 |
| 2022 7×7 (428) | 9  | 1768 | 1768 |
| 2022 8×8 (810) | 10 | 3302 | 3302 |
| 120 (OEIS 5×5) | 7  |  282 |  428 |
| 233 (OEIS 6×6) | 8  |  476 |  810 |
| 472 (ours)     | 9  |  784 | 1768 |

At these sizes the 2022 ring is the best single ring around a 2022 core. No single ring
makes a record board competitive.

`cpp/ringcore.cpp` (free core inside fixed 2022 rings) agrees from the other side:

* m = 3: 96 with one ring, 428 with two;
* m = 4: 190 and 810;
* m = 5: 428 with one ring.

The best core is always the 2022 core.

### 4.5 Frames of other shapes around concrete cores (`cpp/ringfree_off.cpp`: core at a fixed offset, every other cell free, every port)

* One-row-one-column frames (N → N+1):
  * around the records: 120 → 170, 233 → 319, 472 → **595** (2022 at 8×8: 810);
  * around 2022 cores: 428 → 501, 810 → 889.

  Nothing of this shape comes near doubling.
* Record core at each of the 9 offsets inside an (N+2)×(N+2) board, all other cells free:
  * 120 → max 316 (7×7);
  * 233 → max 519 (8×8);
  * 472: *not completed*. The (0,0) placement alone ran 53 CPU-minutes, so the job was
    stopped. (`cpp/off2_records.log`)

### 4.6 Self-similar rings (`cpp/paramring.cpp`: one 24-class ring pattern reused at every level, exhaustive over patterns)

* 2022 cores: 3×3 seed with L = 3 → 1768; 5×5 seed with L = 2 → 1768. Both give exactly the 2022 ring.
* 120 in all 8 orientations, L = 2 (9×9): max 386. Its inner 3×3 with L = 3: 311.
* 472's inner 5×5: L = 1 → 472 (its own ring), L = 2 → **305**. Its inner 3×3 with L = 3: 276.

### 4.7 Other interface searches

* `scan/sym_iface_scan.py` (second long pass M2 = g(M1)): only trivial designs.
* `cpp/symcore.cpp` (boards with S1 = g(S0)): best 54.
* `cpp/anyreset.cpp`: over all 5×5 cores and any reset port type, the best c + r is 116, from a
  non-2022 port type that has no self-reproducing ring (4.2). The 2022 type gives 104.
* `scan/reset_bfs.py`: 120, 233 and 472 have no reset sequence of 3 passes or fewer.

---

## 5. Why 120, 233 and 472 do not generalise

Pass decomposition with the core = inner (n-2)×(n-2) block (`trace_ring.py`):

* **472:** the inner 5×5 is entered 21 times, in 12 distinct states. The pass lengths are
  28, 13, 31, 13, 26, 13, 31, 13, 28, then a 3-pass bridge (13, 6, 13), then the same 9
  again, plus 48 ring hits. This is the 2L + bridge shape of section 2.3. Here L makes 9 calls
  in 9 different core states, where the 2022 L makes 3 calls in 2.
* **120:** 17 core passes in 14 states. **233:** 20 passes in 20 states.
* 120 and 472 leave through the bottom of column 0 and finish in **S1 = pUD(S0)**: rows
  reversed, characters kept. That is a UD∘T symmetry. S0 and S1 differ in 12 cells (120) and
  20 cells (472).
* **From S1 every pass is short**: at most 22 hits (120), 27 (233) and 26 (472). No single
  pass, and no sequence of 3 or fewer, returns the board to S0.

These boards are *one-shot*: their long trajectory cannot be run a second time, and a
doubling ring needs exactly that. All the rings and frames in 4.4–4.6 around them stay far
below 2022. The best result was 784 at 9×9, against 1768.

---

## 6. Open directions

* Non-symmetric 2-thick frames and 3-thick frames. The searches were too large: 2.6·10^10
  nodes and more, inconclusive.
* Core interfaces with more than 2 states and a self-reproducing ring. The 12-state pass
  structure inside 472 is the natural template. Section 4.6 shows it does not reproduce
  under one fixed ring pattern.
* 2022-interface cores at m = 7 (about 1.4·10^16 nodes, a GPU job). Sizes m ≤ 6 are settled (4.1).
* Free 2-thick rings around concrete cores. Knuth estimates run from 2·10^15 (around 120)
  to 10^19 (around 810) nodes, so this needs bounding (branch and bound).

The ceiling from `theory_opus/THEOREM.md` is a(n) ≤ 165.3·2.70411^n, so growth faster than
2^n is not ruled out. However, none of the ring or frame families above gets past 4 core
calls per +2 in size.

---

## 7. Reproducibility pitfalls (Windows, Git Bash)

* **Path conversion.** Git Bash rewrites a command-line argument that starts with `/` as a
  Windows path, so board strings starting with `/` arrive mangled. Set
  `MSYS_NO_PATHCONV=1` and `MSYS2_ARG_CONV_EXCL="*"`.
* **Line endings.** Python text files written on Windows end lines in `\r\n`. `read -r` keeps
  the `\r`, and the C++ searches read it as an extra (empty) cell, which wrongly forced one
  ring cell to be empty. Every affected run was repeated after stripping `\r`, and all numbers
  here come from the clean runs. One earlier figure changed: the self-similar maximum for 120
  at L = 2 is 386, not 389.
* **Compiler.** g++ is in `/c/msys64/ucrt64/bin`, which is not on PATH by default.
