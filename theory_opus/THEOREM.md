# Single-exponential upper bounds for OEIS A350155 (laser and flipping mirrors)

Opus #5, theory sub-agent. Workspace `projects/laser-mirrors/theory_opus/`. Date 2026-12-17.

## Results

The OEIS entry, last edited 10 Oct 2022, gives only the lower bound a(n) ≥ 3·2ⁿ − 6. Its "Improved patterns" link gives 7·2ⁿ⁻¹ − 2n − 6 (odd n) and 13·2ⁿ⁻² − 2n − 6 (even n). The entry has no upper bound. I checked the OEIS page only, not the wider literature.

| | Statement (valid for **every** n ≥ 1) | Base α | Proof type |
|---|---|---|---|
| **Theorem A** | a(n) ≤ (5·3ⁿ − 2n² − 4n − 7)/2, with equality at n = 1 | 3 | Elementary, about one page |
| **Theorem B** | a(n) ≤ 4 + 2⌈n/2⌉² + 7.036·(3+2√6)^⌈n/2⌉ ≤ 22.0·2.81052ⁿ | √(3+2√6) = 2.810512… | An exact certificate with 81 potentials in ℚ(√6) |
| **Theorem B′** | a(n) ≤ 4 + 2⌈n/2⌉² + 6.963·8^⌈n/2⌉ ≤ 21.9·2.82843ⁿ | 2√2 | An integer certificate with 81 potentials (Appendix A) |
| **Theorem C** | a(n) ≤ 13 + 8⌈n/3⌉² + 21.537·19.773^⌈n/3⌉ ≤ **165.3·2.70411ⁿ** | 19.773^(1/3) = 2.704109… | An integer certificate with 19,683 potentials |

**Corollary.** 2 ≤ liminf a(n)^(1/n) ≤ limsup a(n)^(1/n) ≤ 2.70411.

**Sharpness of each method.** For each method I also worked out how far it can go.

* Per-cell reasoning stops at **base 3**. Theorem A reaches base 3. In the other direction, an explicit flow satisfies every single-cell constraint and grows by exactly 3 per antidiagonal. So no staircase inequality derived from single cells can have a factor below 3; this family includes Astra's R ≤ L + 2U + e and all 8 per-cell inequalities. That part is proved (Section 5). For the exact per-cell LP with board boundaries, growth like 3ⁿ/√n is only numerical evidence, for n ≤ 14.
* 2×2 block automata have limit **exactly** 3 + 2√6. This is the spectral radius of the cycle matrix M₂ = [[3,12],[2,3]].
* 3×3 block automata have limit **γ₃ ∈ [ρ(M₃), 19.773]**. Here M₃ = [[3,18,46],[2,9,18],[2,2,3]] has characteristic polynomial x³ − 15x² − 101x + 131 and ρ(M₃) = 19.77292875… So the best 3×3 base lies in [2.704106, 2.704109], and Theorem C is optimal for 3×3 blocks to 6 digits.

**Answer to "what growth does Astra's 2D recurrence give?"**

* **One corner.** The cap at the far corner grows like **9ⁿ/√n**, which is (1+√4)²ⁿ and not (1+√2)²ⁿ.
* **All four corners, minimum taken.** The total grows like **3ⁿ/√n**, numerically for n ≤ 28.
* **Elementary staircase-cut version.** It proves **O(3ⁿ)** for all n; that is Theorem A.
* **Blocks.** Beating base 3 needs blocks. With blocks the base falls to 2.8105 (2×2) and 2.7041 (3×3).

Every certificate is checked by an independent script with its own simulator, in exact integer or ℚ(√6) arithmetic. Every inequality of the global argument was also re-checked on 365 real trajectories, which include the 18, 49, 120, 233 and 472 record boards.

---

## 0. Model and notation

The board is an n×n grid of cells (i, j), where i is the row counted from the top and j is the column. Each cell is empty, `\` or `/`. The beam enters through the top side of cell (0, c), moving down. Any other entry side reduces to this one by rotating the board; a quarter-turn swaps `\` and `/`, so the result is still a board. At a mirror the direction (dr, dc) becomes (dc, dr) for `\` and (−dc, −dr) for `/`, and then the mirror flips. a(n) is the maximum number of hits over all boards and all entry columns.

Every trajectory is finite. The motion is reversible, and the entry state has no in-grid predecessor.

Write the trajectory as visits v₁, …, v_V, where V counts every cell visit, including visits to empty cells. The beam crosses the cell sides e₀, e₁, …, e_V. Here e₀ is the entry edge, e_V is the exit edge, and the others are internal. For a cell X and one of its sides s, N_X(s) is the number of indices t with e_t = s, counted in both directions. Every visit to X enters through one side and leaves through another, so

  visits(X) = ½ Σ_s N_X(s),   hits = Σ_{X mirror} visits(X) ≤ V,   V − 1 = Σ_{internal edges} N.

**Lemma 0 (monotonicity).** a(n) ≤ a(n+1). More generally, padding a board with empty rows or columns on any side does not change the number of hits.

*Proof.* Inside the original square the path is identical. Once it leaves the original square it is in empty padding cells. There it moves straight outward and exits without hitting anything. ∎

## 1. The single-cell lemma and Theorem A (base 3)

**Lemma 1 (alternation).** Let X be any cell and let {P, Q} be two adjacent sides of X, for example {L, U}. Then

  visits(X) ≤ 2(N_X(P) + N_X(Q)) + ε,

where ε ≤ 1. Moreover ε = 1 only if X is a mirror whose initial orientation pairs the two opposite sides P̄ and Q̄.

*Proof.* Suppose X is empty. Every visit goes straight through and uses either both vertical sides or both horizontal sides, so it uses P or Q. Hence visits(X) ≤ N(P) + N(Q).

Suppose X is a mirror. Every visit uses one vertical side and one horizontal side. `\` pairs {U,R} and {D,L}. `/` pairs {U,L} and {D,R}. The visits that avoid both P and Q are exactly the {P̄, Q̄}-visits, and all of them have the same type τ, the type that pairs P̄ with Q̄. Each visit of the other type τ′ uses exactly one of P and Q. The mirror flips on every visit, so the types alternate in time and #τ ≤ #τ′ + 1. The +1 is needed only if the first visit has type τ. Therefore

* #(visits avoiding P and Q) ≤ #τ ≤ #τ′ + 1 ≤ N(P) + N(Q) + ε, and
* #(visits touching P or Q) ≤ N(P) + N(Q).

Adding the two gives the lemma. ∎

Astra's inequalities R ≤ L + 2U + e and D ≤ U + 2L + e are a vertex form of the same fact. Adding them gives R + D ≤ 3(L + U) + 2e. That sum is equivalent to Lemma 1 for {L, U}, because R + D = 2·visits − (L + U).

**Lemma 2 (staircase cuts).** Let A_k = {(i,j) : i + j = k} for 0 ≤ k ≤ 2n−2. Let C_k (1 ≤ k ≤ 2n−2) be the total number of crossings of the internal edges between A_{k−1} and A_k, and set C₀ = C_{2n−1} = 0. Let β_k and β′_k be the board-boundary crossings on the top/left sides and on the bottom/right sides of cells in A_k. Then

  C_{k+1} + β′_k ≤ 3(C_k + β_k) + 2|A_k|,   C_k + β_k ≤ 3(C_{k+1} + β′_k) + 2|A_k|.

*Proof.* For a cell of A_k, the left and top sides lie on the cut to A_{k−1} or on the top/left boundary. The right and bottom sides lie on the cut to A_{k+1} or on the bottom/right boundary. Sum visits(X) = ½ Σ_s N_X(s) over A_k:

  Σ_{A_k} visits = ½[(C_k + β_k) + (C_{k+1} + β′_k)].

By Lemma 1 with {P,Q} = {L,U}, Σ_{A_k} visits ≤ 2(C_k + β_k) + |A_k|. Rearranging gives the first inequality. The pair {R,D} gives the second. ∎

**Theorem A.** For every n ≥ 1, a(n) ≤ V ≤ (5·3ⁿ − 2n² − 4n − 7)/2.

*Proof.* Put T_k = C_k + β_k. Lemma 2 gives T_{k+1} ≤ 3T_k + 2|A_k| + β_{k+1}, with T₀ = β₀. For k ≤ n−1 we have |A_j| = j + 1 for all j < k, so

  C_k ≤ T_k ≤ Σ_{j≤k} 3^{k−j} β_j + 2 Σ_{j<k} 3^{k−1−j}(j+1) ≤ b_TL·3^k + (3^{k+1} − 2k − 3)/2,

where b_TL = Σ β_j is the number of boundary crossings on the top/left sides.

The board rotated by 180° maps A_k to A_{2n−2−k}, keeps every mirror type, and turns the trajectory into a trajectory. Applying the same bound to it gives, for n ≤ k ≤ 2n−2 and k′ = 2n−1−k,

  C_k ≤ b_BR·3^{k′} + (3^{k′+1} − 2k′ − 3)/2.

There are exactly two boundary crossings, the entry and the exit, so b_TL + b_BR = 2. Every internal edge lies on exactly one cut, so V = 1 + Σ_{k=1}^{2n−2} C_k. Hence

  V ≤ 1 + 2·(3ⁿ − 3)/2 + Σ_{k=1}^{n−1}(3^{k+1} − 2k − 3) = (5·3ⁿ − 2n² − 4n − 7)/2. ∎

`percell_bound.py` checks the following.

* Lemma 1 and Lemma 2 hold in all four orientations for every board and entry with n ≤ 3. That is all 59,049 pairs for n = 3.
* They also hold on the five record boards and on 2,800 random boards with 4 ≤ n ≤ 10.
* The exact maximum of the Theorem A bound over entry and exit positions equals the closed form for n = 1..15.

## 2. Block automata with free returns

Fix a block size k. A *k-block* is a k×k square of cells. Its state is its contents, s ∈ {empty, `\`, `/`}^{k²}, which gives 3^{k²} states. Its 4k ports are of two kinds.

* *Inputs*: T_j is the top side of column j, and L_i is the left side of row i.
* *Outputs*: R_i and B_j.

The *position* of a port is j for T_j and B_j, and i for L_i and R_i.

A *transition* e = (s, p) ↦ (s′, q, h) is one visit. The beam enters through port p in state s and runs inside the block with the usual rule. It must leave, by reversibility, and it leaves through port q in state s′ after h hits. Fix weights w = (w₀, …, w_{k−1}) > 0, the same for rows and columns. Let out_w(e) be the sum of w_pos over the output ports among {p, q}, and in_w(e) the same sum over the input ports.

**Definition (certificate).** A *γ-certificate* is a function ψ on block states such that

  out_w(e) − γ·in_w(e) ≤ ψ(s′) − ψ(s)  for every transition e.

Its spread is E = max ψ − min ψ. A *hits certificate* is a pair (θ, χ) with h(e) − θ ≤ χ(s′) − χ(s) for every transition, and its spread is H = max χ − min χ.

For a block B in an actual trajectory, put Out(B) = Σ_i w_i N(R_i) + Σ_j w_j N(B_j) and In(B) = Σ_i w_i N(L_i) + Σ_j w_j N(T_j). Define Out′ and In′ the same way with the roles turned by a half-turn:

* Out′(B) = Σ_i w_i N(L_{k−1−i}) + Σ_j w_j N(T_{k−1−j}),
* In′(B) = Σ_i w_i N(R_{k−1−i}) + Σ_j w_j N(B_{k−1−j}).

**Lemma 3 (block lemma).** If a γ-certificate and a hits certificate exist, then for every board, every trajectory and every k-block B:

  Out(B) ≤ γ·In(B) + E,   Out′(B) ≤ γ·In′(B) + E,   hits(B) ≤ θ·visits(B) + H.

*Proof.* The state of B changes only while the beam is inside B. Each visit to B starts and ends at a port of B, because the trajectory starts and ends outside the board. So the successive visits to B form a walk in the automaton, starting at B's initial state. Summing the certificate inequality along the walk telescopes to Out − γ·In ≤ ψ(end) − ψ(start) ≤ E. The hits certificate works the same way.

For the primed inequality, apply the first one to the board rotated by 180°. That rotation maps `\` to `\` and `/` to `/`, the dynamics commute with it, the certificate covers every state, and the rotated block's R_i, B_j, L_i, T_j are B's L_{k−1−i}, T_{k−1−j}, R_{k−1−i}, B_{k−1−j}. ∎

**Theorem 6 (block sweep).** Suppose certificates (γ > 1, w, E, θ, H) exist for k-blocks. Then for every n ≥ 1, with m = ⌈n/k⌉,

  a(n) ≤ θ + H·m² + (θ/w_min)·γ^m·( 2w_max/(γ−1) + 2Eγ/(γ−1)³ ).

*Proof.* Pad the board with empty cells to N = km (Lemma 0). Tile it into m² blocks B_{I,J}, which lie on block antidiagonals K = I + J ∈ [0, 2m−2]. Antidiagonal K holds n_K = min(K+1, 2m−1−K) blocks.

1. *Top-left sweep.* Let Φ_K = Σ_{I+J=K} Out(B_{I,J}). Each right or bottom port of a block on antidiagonal K−1 is the left or top port, at the same position, of at most one block on antidiagonal K. So Σ_{I+J=K} In ≤ Φ_{K−1} + β_K, where β_K is the weighted crossing count of the top/left board boundary next to antidiagonal K. Lemma 3 gives Φ_K ≤ γ(Φ_{K−1} + β_K) + E·n_K.
2. *Bottom-right sweep.* Symmetrically Φ′_K = Σ Out′ satisfies Φ′_K ≤ γ(Φ′_{K+1} + β′_K) + E·n_K.
3. *Cuts.* Let X_K count the crossings of the internal edges between antidiagonals K and K+1. Those edges are output ports of antidiagonal K and primed-output ports of antidiagonal K+1, so X_K ≤ min(Φ_K, Φ′_{K+1})/w_min.
4. *Unrolling.* The recursions give Φ_K ≤ γ^{K+1}·b_TL + E·S(K) for K ≤ m−1, where S(K) = Σ_{j≤K} γ^{K−j}(j+1) ≤ γ^{K+2}/(γ−1)². The mirrored bound holds for Φ′. Use the top-left bound for K ≤ m−2 and the bottom-right bound otherwise:

  Σ_K X_K ≤ (1/w_min)[(b_TL + b_BR)·γ^m/(γ−1) + 2E·γ^{m+1}/(γ−1)³],  where b_TL + b_BR ≤ 2w_max.

5. *Hits.* Every hit happens in one block during one visit, and Σ_B visits(B) = 1 + Σ_K X_K. Lemma 3 gives hits ≤ θ(1 + Σ_K X_K) + H·m². ∎

The uniform forms such as 165.3·2.70411ⁿ follow from two facts: γ^m ≤ γ^{(n+k−1)/k} = γ^{(k−1)/k}·αⁿ with α = γ^{1/k}, and max_n (θ + H⌈n/k⌉²)/αⁿ (see `final_constants.py`).

### The certificates

`make_certificates.py` and `tight_k3.py` compute these. `verify_certificates.py` checks them independently: it rebuilds every transition with its own complex-number simulator and checks every inequality exactly.

| k | γ | weights w | spread E | θ (hits/visit) | H | Transitions checked |
|---|---|---|---|---|---|---|
| 1 | 3 | (1) | 2 | 1 | 0 | 12 (this is Lemma 1 again) |
| 2 | **3 + 2√6** exactly | (√6, 1) | 12 + 4√6, from spread(φ) = (4/5)(1+√6) | 4 | 2 | 648, in exact ℚ(√6) arithmetic |
| 2 | 8 | (5, 2) | 44 (scale w_min = 2) | 4 | 2 | 648 (Appendix A) |
| 3 | 19773/1000 | (10⁷, 4806424, 1765514), the Perron vector of M₃ | 311103796 | 13 | 8 | 236,196 |
| 3 | 791/40 | (100000, 48065, 17655), from the LP | 101785797/20 | 13 | 8 | 236,196 |

E and H are in the units of the stated integer weights. Only the ratios E/w_min and w_max/w_min enter Theorem 6.

The hits certificates are optimal. θ = 1, 4 and 13 are the LP optima, that is, the largest mean number of hits per block visit over all automaton cycles. χ comes from Bellman–Ford started at zero, which gives the least valid potential. Every valid χ′ satisfies χ′(s′) − χ′(s) ≥ the weight of any walk from s to s′, so H is the smallest spread possible for that θ. For n ≤ 3 a single 3×3 block already gives a(n) ≤ θ + H = 21, against a(3) = 18. For n = 2 a single 2×2 block gives 4 + 2 = 6, which is tight.

Plugging these into Theorem 6 gives Theorems B, B′ and C. `final_constants.py` computes the constants in exact rationals, rounding up.

## 3. Optimality of the block constants (cycle matrices)

A γ-certificate with weights (u for rows, v for columns) can exist only if every automaton cycle satisfies Σ_out weights ≤ γ·Σ_in weights. The potentials cancel around a cycle. Transposing the block swaps T↔L and R↔B and keeps mirror types, so it turns a cycle into a cycle. Adding a cycle to its transpose gives an inequality in s = u + v, by position:

  Σ_j s_j·out_j ≤ γ Σ_j s_j·in_j.

`critical_cycles.py` replays the following cycles with an independent simulator. It checks that each cycle returns to its start state and that each transposed cycle has the transposed port counts.

* **2×2.**
  * Cycle A starts at state `/\` over `\/` and enters R0, B1, R1. Its only input is T1, and its outputs by position are (2, 3).
  * Cycle C starts at `\.` over `\/` and enters B1 eight times. Its only input is L0, and its outputs are (3, 12).

  So M₂ = [[3,12],[2,3]] and M₂s ≤ γs with s > 0. By Collatz–Wielandt this forces γ ≥ ρ(M₂) = 3 + 2√6. The ℚ(√6) certificate attains this value, so **3 + 2√6 is exactly the 2×2 limit.**
* **3×3.** Three cycles of length 4, 15 and 34, together with their transposes, have one input each, at position 2, 1 and 0. Their outputs by position are (2,2,3), (2,9,18) and (3,18,46). So M₃ = [[3,18,46],[2,9,18],[2,2,3]]. Its characteristic polynomial is x³ − 15x² − 101x + 131, whose largest root is 19.7729287… That root is bracketed exactly by a sign change of the polynomial. Every 3×3 certificate therefore has γ ≥ 19.7729287, and ours has γ = 19.773.

The bases of the method are 3 (cells), 2.81051 (2×2) and 2.70411 (3×3). They shrink slowly. Larger blocks should give smaller bases, but 4×4 has 3¹⁶ ≈ 4.3·10⁷ states and 6.9·10⁸ transitions, which is beyond the "no heavy CPU" brief. The structure suggests that **4×4 needs only 4 binding cycle families**, so guessing them and Perron weights would reduce the 4×4 certificate to a single Bellman–Ford check. That is the natural next step.

One shape fails outright. **Full-width strips (rows as blocks) are useless.** A top input can drive horizontal traffic along the whole row, following the 1D recurrence r ≤ ℓ + 2t + 1, so a row's amplification grows linearly in n. The LP finds λ = 1 only with degenerate weights. Square blocks are the right shape.

## 4. Numerical check against the known values (n = 1..15)

`global_bound.py` produces this table. The Theorem A, 2×2 and 3×3 columns give the exact bound of each argument, maximised over every entry column and every exit edge. All bounds are rigorous. A single block is best for n = 2 and 3. Theorem A is best for n = 1 and for 4 ≤ n ≤ 15.

| n | a(n) known / lower | Thm A | 2×2 exact | 3×3 | best |
|---|---|---|---|---|---|
| 1 | =1 | **1** | 6 | 21 | 1 (tight) |
| 2 | =6 | 11 | **6** | 21 | 6 (tight) |
| 3 | =18 | 49 | 341 | **21** | 21 |
| 4 | =49 | 175 | 341 | 7538 | 175 |
| 5 | =120 | 569 | 3300 | 7538 | 569 |
| 6 | =233 | 1771 | 3300 | 7538 | 1771 |
| 7 | ≥472 | 5401 | 27130 | 164908 | 5401 |
| 8 | ≥810 | 16319 | 27130 | 164908 | 16319 |
| 9 | ≥1768 | 49105 | 215970 | 164908 | 49105 |
| 10 | ≥3302 | 147499 | 215970 | 3289589 | 147499 |
| 11 | ≥7140 | 442721 | 1708368 | 3289589 | 442721 |
| 12 | ≥13282 | 1328431 | 1708368 | 3289589 | 1328431 |
| 13 | ≥28640 | 3985609 | 13497684 | 65091200 | 3985609 |
| 14 | ≥53214 | 11957195 | 13497684 | 65091200 | 11957195 |
| 15 | ≥114652 | 35872009 | 106622298 | 65091200 | 35872009 |

Lower bounds for n ≥ 10 come from the Kamenetsky–Butin formula. Because their constants are larger, the closed forms of the block bounds drop below Theorem A only from **n ≥ 32** (2×2 exact), **n ≥ 36** (2×2, γ = 8) and **n ≥ 38** (3×3). For n = 7 the search-based ceilings (Astra 720, per-entry flow 2664) are far stronger. These theorems are about growth for all n, not 7×7 ceilings.

## 5. Growth of Astra's recurrence and of per-cell methods (question 1)

`recurrence_growth.py` computes all of the following.

* **One corner.** R ≤ L + 2U + 1 and D ≤ U + 2L + 1, propagated from the top-left, make each cap a weighted sum of monotone lattice paths, with weight 2 per turn. Pairs of turns therefore weigh 4, and the far-corner cap is Σ_r C(n−1,r)²·4^r ~ 9ⁿ/√n, which is (1+√4)²ⁿ. Numerically cap·√n/9ⁿ is 0.966, 0.982, 0.990, 0.994 and 0.995 at n = 5, 10, 20, 40 and 80.
* **Four corners.** Taking the minimum of the four sweeps localises the caps in both diagonal directions. Total/3ⁿ is 7.18, 4.75, 3.56 and 3.06 at n = 5, 10, 20 and 28, which is about 16·3ⁿ/√n. The full 8-inequality fixpoint gives the same totals for n ≥ 10.
* **Exact per-cell LP (numerical).** This LP uses every single-cell fact on an all-mirror board: alternation |#/ − #\| ≤ 1, consistent edges, one entry and one exit. Its optimum for n = 2..14 is 7.1, 28, 109, 303, 1018, 2586, 8564, 21181, 71133, 174328, 594740, 1451435 and 5015197. The ratio LP(n+2)/LP(n) rises toward 9: it is 8.33 at n = 11 and 8.43 at n = 12. That fits base 3 and plausibly 3ⁿ/√n. This is evidence for n ≤ 14, not a proof.
* **No staircase inequality from single cells can have a factor below 3 (proved).** Fix A > 0. Give every edge between antidiagonals k−1 and k the crossing count A·3^k. In each cell of antidiagonal k put a = A·3^k visits of type {U,R}, a of type {D,L}, 2a of type {D,R} and none of type {U,L}. Then:
  * N(U) = N(L) = a and N(R) = N(D) = 3a, so neighbouring cells agree on every shared edge.
  * The `\` visits ({U,R}, {D,L}) and the `/` visits ({U,L}, {D,R}) both number 2a, so alternation holds with difference 0. Lemma 1 holds for every pair of sides, with equality for {L,U}.
  * Each cut is 3 times the previous one.

  Alternation is the only constraint on the visit counts of a single mirror cell, so a single cell can realise each of these count vectors (for integer a). Cells of one antidiagonal share no sides, so their constraints are independent. Now suppose some inequality C_{k+1} + β′_k ≤ λ(C_k + β_k) + μ|A_k| follows from the single-cell constraints of A_k. Restrict the flow to A_k and count its two end edges as boundary crossings. That gives C_k + β_k = 2(k+1)a and C_{k+1} + β′_k = 6(k+1)a. Letting A → ∞ forces λ ≥ 3. This covers Lemma 2, Astra's R ≤ L + 2U + e and D ≤ U + 2L + e, and every other per-antidiagonal combination of single-cell facts.

So base 3 is the limit of staircase arguments built from single cells, and Theorem A reaches it. To go below 3 you need multi-cell structure. Here that means block automata, whose bases are 2.8105 and then 2.7041.

## 6. The "545 wall" on 7×7 (question 3)

Opus's earlier experiment is the context. On the complete 472 board, the best relaxation, the pinwheel 3×4 tile automata with optimal directed port charges and exit conditioning, still gives 545.

**Proposition (LP-duality floor).** Fix a tiling and a state. Consider any bound that adds independent per-tile maxima over free-return walks and couples the tiles only through linear charges on seam ports, with any exit conditioning. Every such bound is at least the tile-flow LP optimum, and the optimal charges attain it. This is weak and strong LP duality; each tile's walk set is the flow polytope of its automaton.

Wind, Gale, Bolt, Hollow, Dual and Opus's window LP all belong to this class. So **at that leaf, 545 is a hard floor for the whole "local tables + seam charges" class**. Re-tuning charges, adding finer tilings or adding parity cannot break it.

What can break it is a constraint on the **joint order** of events in at least two tiles. The 545 flow consists of individually realisable tile walks whose port totals match; only their interleaving in time is impossible. The options:

1. **Exact coupling of two tiles.** This is a larger tile, with an exponential state space (3²⁴ for two 3×4 tiles).
2. **Pairwise seam synchronisation**, i.e. Sherali–Adams level 2 on the tile graph. It uses product-automaton marginals per adjacent pair and costs |S_A|·|S_B| per seam. That is cheap for 2×2 or 2×3 tiles (81² or 729²) and impossible for 3×4 tiles (531441²). This is the only polynomial, provably sound route I can see. Its strength on the 472 leaf is an open experiment.
3. **Connectivity (subtour) cuts are useless here.** The pinwheel's five tiles are all mutually adjacent, so a flow that touches all tiles satisfies every cut. Astra's Round-4 Link, which uses the first crossing, is a first small step outside the charge class.
4. **Time-expanded flows** are exact on fixed boards but grow linearly with the trajectory length, which is itself ~2ⁿ.

The asymptotic picture suggests why the wall exists; this part is a heuristic, not a theorem.

* For a fixed block size k, the block sweep cannot prove a base below ρ(M_k)^{1/k} (Section 3). That is 3, then 2.81, then 2.70.
* The best known boards grow like 2ⁿ, and the true base lies somewhere in [2, 2.70411].
* If the true base is below the method's base, the relative slack of a fixed-size local method **grows exponentially in n**. The 15% gap at n = 7 (545 against 472) would then be the small-n face of that gap, and **no fixed-size local mechanism could be asymptotically tight**.

For 7×7, a polynomial pairwise scheme might lower 545 somewhat. I see no route to large further pruning factors without growing the tile automata exponentially. For n = 7, faster exhaustive search is the more realistic path to an optimality proof.

## 7. Open problems

* Certify 4×4 blocks. Guessing the 4 binding cycle families gives the weights; then one Bellman–Ford pass over 6.9·10⁸ transitions certifies, which needs about 6 GB and a C or Java implementation.
* Determine lim_k ρ(M_k)^{1/k}. Is it 2?
* Find a non-local but polynomial argument, such as seam synchronisation, that goes below 2.70411.
* Prove a(n)^{1/n} → 2, which would make the Kamenetsky–Butin construction asymptotically optimal.

## Reproduce

Run these from `theory_opus/` with Python 3.13, numpy and scipy. Every step is light. A full run takes about 2 minutes on one core; the slowest steps are the two 3×3 LPs, at about 30 s each.

```
python run_all.py              # runs everything below in order, writing logs/<script>.txt

python percell_bound.py        # Lemmas 1-2 checks + Theorem A table (exact max = closed form)
python make_certificates.py    # certificates k=1,2 (incl. exact Q(sqrt6)) and k=3 at 791/40
python tight_k3.py             # k=3 certificate at gamma=19.773 with Perron weights of M3
python verify_certificates.py  # independent exact verification of every certificate
python critical_cycles.py      # cycle matrices M2, M3 (optimality of the block constants)
python global_bound.py         # assembly checks on 365 trajectories + the n=1..15 table
python final_constants.py      # exact constants of Theorems B, B', C
python recurrence_growth.py    # growth of Astra's recurrence, 4-corner min, per-cell LP
```

`logs/` holds the outputs of the last full run, and every script there exited with code 0. `certificates/` holds the JSON certificates, with `summary.json` listing their parameters. Potentials are integers, or ℚ(√6) pairs for the exact 2×2 certificate.

## Appendix A — the 2×2 certificate for γ = 8 (Theorem B′)

Weights are w = (5, 2), for position 0 and position 1. The condition, with integers, is

  out_w(e) − 8·in_w(e) ≤ ψ(s′) − ψ(s).

In the table below, the row is the top row of the block (cells (0,0)(0,1)) and the column is the bottom row ((1,0)(1,1)). The spread is E = 44. All 648 transitions satisfy the condition, and 218 of them hold with equality.

| top \ bottom | `..` | `.\` | `./` | `\.` | `\\` | `\/` | `/.` | `/\` | `//` |
|---|---|---|---|---|---|---|---|---|---|
| `..` | 0 | 4 | 0 | 7 | 15 | 11 | 0 | 4 | 0 |
| `.\` | 7 | 15 | 11 | 14 | 26 | 22 | 7 | 15 | 11 |
| `./` | 0 | 4 | 0 | 7 | 15 | 11 | 0 | 4 | 0 |
| `\.` | 10 | 14 | 10 | 21 | 37 | 33 | 14 | 26 | 22 |
| `\\` | 21 | 37 | 33 | 32 | 44 | 40 | 25 | 33 | 29 |
| `\/` | 14 | 26 | 22 | 25 | 33 | 29 | 18 | 22 | 18 |
| `/.` | 0 | 4 | 0 | 7 | 15 | 11 | 0 | 4 | 0 |
| `/\` | 7 | 15 | 11 | 14 | 26 | 22 | 7 | 15 | 11 |
| `//` | 0 | 4 | 0 | 7 | 15 | 11 | 0 | 4 | 0 |

Worked example: cycle A from `/\` over `\/`.

1. Enter R0, exit T1: 5 − 16 = −11 = ψ(`//`,`\/`) − ψ(`/\`,`\/`) = 11 − 22.
2. Enter B1, exit R1: 2 + 2 = 4 = 15 − 11.
3. Enter R1, exit R0: 2 + 5 = 7 = 22 − 15.

The cycle sums to 0, so its ratio is exactly 8.

The hits certificate is θ = 4 and H = 2. With one block (n = 2) it gives a(2) ≤ θ + H = 6, which is tight.
