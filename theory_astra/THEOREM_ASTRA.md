# A350155 — the critical 3×3 base and a uniform bound

**Round 2 theorem.** For every integer $n\ge1$,

$$
\boxed{a(n)\le 35\,\beta^n < 35\,(5865792111/2500000000)^n}.
$$

Here $\beta=2.34631684437518\ldots$ is the unique root in
$I=[2.3463168442,2.3463168444]$ of

$$
\begin{aligned}
P(X)={}&39X^{15}+21X^{14}-93X^{13}-183X^{12}-211X^{11}-26X^{10}\\
       &-1202X^9-132X^8-1898X^7-3X^6-647X^5\\
       &+2939X^4-1090X^3-2268X^2+110X+180 .
\end{aligned}
$$

Thus $\limsup a(n)^{1/n}\le\beta$. The exact optimality statement concerns one specified family of local inequalities. It leaves the actual growth rate open.

**What is sharp.** Use one fixed table of real charges for all translated 3×3 windows, multiplied by $b^{-r-c}$, with a strictly positive aggregate per crossing as in original §3 below and no positive full-window cycle. Allow arbitrary boundary rows, all endpoint pairs and the six single additional sites of original §2 **when both endpoints are mirrors**. This is the feature set in mode 7 of [search.py](search.py). The infimum of admissible $b>1$ is exactly $\beta$. No such table works at or below $\beta$. A change of weights across the board lets us attain $\beta$ itself in the theorem.

### Reproduce the checks

Run with standard Python 3.9+ and assertions enabled in this directory.

~~~powershell
python -B round2.py
~~~

[round2.py](round2.py) verifies the algebraic root, both sides of the threshold, the universal bound and the witness replays. [round2-output.txt](round2-output.txt) records the run. Its inputs are [polynomial.json](polynomial.json), [lower.json](lower.json), [blend.json](blend.json), [sharp.json](sharp.json) and [small.json](small.json). It imports [critical.py](critical.py), [obstruction.py](obstruction.py), [specialize.py](specialize.py) and the unchanged [verify.py](verify.py). No solver or external data are needed.

There is also an independent short route to a strictly smaller base than 2.35.

~~~powershell
python -B verify.py sharp.json
~~~

This checks the single **integer** table at $H=2.3463168444$ using the original verifier. It gives $a(n)\le263000000000\,H^n$. Its large constant illustrates the loss near the threshold. The two-table proof below gives 35 instead. Both proofs test every transition of every clipped rectangle and replay sizes 1–14 in both orientations. The larger witnesses are examples, with no optimality assumption.

## A. Polynomial charges

Use the motion, transposition, coding, window placements and four local inequalities in original §§1–4 below. Write $d=i+j$ for placement depth, including $j=-1,2$ on the perimeter. Write $s$ for physical reference depth, so the window anchor has depth $t=s-d$. For any table $U$, write $U_{ij}(\omega)$ for its charge on a crossing with sampled environment $\omega$. Define

$$
T_x(U,\omega)=\sum_{i,j}x^{i+j}U_{ij}(\omega).
$$

Each record of [polynomial.json](polynomial.json) specifies a key, placement and integer coefficient list in ascending powers. The empty key means a perimeter charge. Negate the stored polynomial and divide by $10^{12}$ to get the table $W(X)$. All missing entries vanish.

The checker proves three facts on $I$.

1. Integer interval evaluation gives opposite signs of $P$ at the endpoints and $P'>0$ throughout.
2. Each internal key separately has identically zero tilted sum at $x=X$. The perimeter sum multiplied by $X$ is $P(X)$ times a polynomial strictly positive on $I$. The checker uses exact polynomial division up to a positive scalar. Thus $T_\beta(W(\beta),\omega)=0$ for every $\omega$, and the same family gives strictly positive aggregate for every $X\in I$ above the root.
3. The local inequalities hold for $W(X)$ throughout $I$. A path picked at the left endpoint supplies each candidate polynomial potential. Every slack is then bounded on the whole interval by integer interval Horner evaluation. For each of the 36 rectangles the checker covers ordinary visits, initial visits, terminal visits and single visits touching both board endpoints.

For speed, polynomial addition uses evaluation at $2^{64}$ followed by balanced digit extraction. A visit has at most $4\cdot9\cdot512+1$ steps with at most seven internal terms per step and two port terms. The largest stored coefficient is 3,022,206. After at most 500 synchronous relaxations from the initial visit bounds, even a difference of two such paths fits the signed digit range. The checker verifies this bound before packing. Candidate selection has no bearing on validity since every final inequality is checked again.

For the single-table alternative, [specialize.py](specialize.py) evaluates $10^{18}W(H)$ and floors each term. [round2.py](round2.py) checks exact reproduction and verifies the rounded result from scratch.

## B. Attaining the critical base with a second table

Write $W=W(\beta)$, $q=9/5$, and let $U$ be the integer charges in [blend.json](blend.json) divided by $10^6$. The second table only needs to satisfy the local upper bounds. The value $q$ controls a correction to the weights and gives no standalone exponential estimate.

The two local checks give a common upper bound matrix indexed by clipped top and left offsets,

$$
A=\begin{pmatrix}258&202&149\\202&129&84\\149&84&10\end{pmatrix}.
$$

Take $T=n-1$. At each window of anchor depth $t=r+c$, use the following weighted table,

$$
\beta^{-t}\big[(1-\lambda_t)W+\lambda_t U\big],\qquad
\lambda_t=\begin{cases}(q/\beta)^{T-t}&t\le T,\\0&t>T.\end{cases}
$$

This is a convex combination before the outer weight. A window uses the same combination throughout its history. Put $L=2.3463168442$, $H=2.3463168444$. By original §5 the total weighted charge for one orientation is at most

$$
M=w^TAw<8478,\qquad w=(L/(L-1),H,H^2)^T.
$$

The $W$ part before correction cancels exactly at every crossing. For $z=s-T$ the remaining contribution is

$$
\beta^{-T}q^{-z}\sum_{i+j\ge z}q^{i+j}(U-W)_{ij}(\omega).
$$

Indeed $t\le T$ is precisely $i+j\ge z$. Let $D_z$ bound this last sum from below for all environments. Apply the minima of original §3 only to retained placements. Each $W$ term is enclosed on $I$ before subtraction. The certified lower bounds, rounded down, are

| $z$ | $\le-1$ | 0 | 1 | 2 | 3 | 4 | $\ge5$ |
|---|---:|---:|---:|---:|---:|---:|---:|
| $D_z$ | 80.28 | 66.84 | −56.05 | −303.47 | −424.62 | −4.01 | 0 |

Under the half-turn, $z$ becomes $-1-z$. Choose the nonnegative member of each pair. For $z\ge0$ the two crossings together contribute at least

$$
\beta^{-T}\big(q^{z+1}D_{-1}+q^{-z}D_z\big)>211\,\beta^{-T}.
$$

This follows by checking $z=0,\ldots,5$, after which only the increasing first term remains. In particular, the negative entries in the table are harmless. Summing over all $V-1$ internal crossings gives

$$
a(n)\le V\le 1+\frac{2M}{211}\beta^{n-1}
\le\frac{1+16956/211}{L}\beta^n<35\beta^n .
$$

This includes the single-cell board. The replay independently accumulates $W$ and $U$ in every physical window and bounds the combined ledger using rational intervals.

## C. Why fixed mode-7 charges stop here

### C1. Exact obstruction at the root

[lower.json](lower.json) contains 97 closed walks, spanning 1,345 visits of the full-window graph, and an integer polynomial multiplier for each walk. A visit number is 12 times the ternary state (row-major, least significant cell first), plus a port in top, left, bottom, right order with increasing coordinates. [obstruction.py](obstruction.py) replays each visit and verifies the state at the next port, including the return to the first state. Each multiplier is positive throughout $I$ or vanishes at $\beta$ by divisibility by $P$.

Count the weighted occurrences of a key at each placement, folding vertical crossings by transposition. The checker verifies that for each key $K$ the counts have the form

$$
N_K(i,j)=c_K\beta^{i+j}
$$

at every allowed placement. The perimeter uses one common key, with $c_\varnothing>0$. The checker verifies separately that the nine pair constants sum to $c_\varnothing$. For each mirror pair and each permitted offset, its three third-code constants sum to that pair constant, by counting at any placement containing the third site.

For any proposed fixed table these counts make the total weighted cycle charge at least $c_\varnothing\delta$, by taking the original §3 minima. Yet every closed walk must have nonpositive charge by telescoping its potential. This rules out $\delta>0$ at $\beta$ even with arbitrary real charges. The proof does not require that one global board realize the walks simultaneously.

### C2. Dilution by empty rows and columns

Here is why the obstruction extends to **every** $1<b<\beta$. First average the cycle collection with its transpose, so horizontal and vertical counts separately have the stated form with equal half constants. Put $p=(b-1)/(\beta-1)$. Retain each of three rows and each of three columns independently with probability $p$. Unretained lines are filled with empty cells.

For a retained line of index $i$, map it to old index $h+N_{<i}$, where $N_{<i}$ counts earlier retained lines of that axis and $h$ is 1 if line zero was omitted and 0 otherwise. This selects a contiguous old block, leaving space for a preceding old line when the new block has a blank prefix. Multiply the cycle weights for this choice by $\beta^{-h_r-h_c}$ in addition to its probability.

Restrict every old closed walk to maximal portions in the selected block. These visits form a closed walk on the block since outside portions leave its state unchanged. Stretch the block into the retained lines. Continue through all inserted empty lines in a straight line, including to and from the new perimeter. The resulting visits form a closed walk in the new 3×3 window. If no column is retained, use straight empty horizontal visits, one for each crossing of the old cut just before column $h_c$ in each retained row, with the old direction. Do the transposed construction for no rows. With neither axis retained there are no visits. All these constructions use only finite nonnegative combinations of cycles.

Consider a horizontal crossing at $(i,j)$, including the two perimeter placements. It requires row $i$ retained. It corresponds to the old cut after column $h_c+N_{\le j}-1$ at old row $h_r+N_{<i}$. Thus, after the weight correction, its unconditioned count for this line choice is proportional to

$$
\mathbf1_{\{i\ \mathrm{retained}\}}\beta^{N_{<i}+N_{\le j}-1}.
$$

The count formula uses the same constant for internal and perimeter cuts, as verified in C1. Its expectation is $(pb/\beta)b^{i+j}$ times that constant. This also works at $j=-1$, with $N_{\le-1}=0$.

For the internal keys, conditioning this weighted count on line choices simply tilts each earlier row and each column through $j$ to retention probability $p\beta/b$. Later lines keep probability $p$. Hence the local retention probabilities relative to the crossing are independent of placement. An internal cut always maps to an internal old cut, by the choice of $h$. Its pair is the old pair with missing endpoints replaced by zeros. When both new endpoints are mirrors, a sampled third cell either survives at the same relative old offset or is empty. The original pair and third-site proportions are independent of placement by C1. Therefore the new key counts again have the required form, now with base $b$. The perimeter constant remains positive and matches the sum of the pair constants. Transposition supplies the vertical case. The contradiction from C1 applies unchanged.

Together with part A this identifies the infimum exactly. The argument is specific to the stated feature set. In particular, 2.25 or 2.20 would require additional information or a different proof.

## D. Search notes and scope

The fixed-table search first gave 2.347. Reusing violated cycles narrowed the threshold. The active linear equations for the charges and for the balancing cycle counts gave polynomial families by interpolation of matrix minors. Their common degree-15 factor suggested the exact root. The proof checks the resulting integer lists directly. To discover $U$, the search maximized the minimum tilted contribution of $U-W$ at a smaller auxiliary base, subject to nonpositive cycles for $U$.

Trial searches also allowed third sites at empty endpoints, perimeter samples, four-cell features, diagonal bands, triangular windows and a combined square/triangle graph. None yielded a stronger verified base. The threshold above does not settle those extensions, larger rectangular windows, longer crossing histories or the optimal growth of the actual game.

---

# Original 2.35 and 2.4 certificates

# Overlapping 3×3 windows give an upper growth base of 2.35 for A350155

**Theorem.** Let $a(n)$ be the largest number of hits in the flipping-mirror problem [OEIS A350155](https://oeis.org/A350155). For every integer $n\ge1$,

$$
 a(n)\le \min\left\{2180(47/20)^n,\ 162(12/5)^n\right\}.
$$

Consequently the published lower bound $3\cdot 2^n-6$ in the OEIS entry gives

$$
 2\le\liminf a(n)^{1/n}\le\limsup a(n)^{1/n}\le 2.35.
$$

The improvement over the [independent 3×3 argument](../theory_opus/THEOREM.md) comes from recording **the same physical crossing in every translated window**. In particular, all windows containing both endpoints see the same pair of mirror states at the instant of crossing. The smaller certificate uses just this pair. The stronger one also samples a third cell. Both estimates concern growth. Their constants are too large to resolve the small boards.

## Exact verification

Run from this directory with standard Python 3.9 or later, with assertions enabled.

~~~powershell
python -B verify.py
~~~

[verify.py](verify.py) needs only [main.json](main.json), [compact.json](compact.json) and [small.json](small.json). It computes the potentials from the integer charges, checks their inequalities, and uses rational arithmetic for all bounds. [verification.txt](verification.txt) records the results.

| Certificate | Base $b$ | Internal rows | Local transitions | Uniform factor |
|---|---:|---:|---:|---:|
| [Main](main.json) | 47/20 | 25 | 270,000 | 2180 |
| [Compact](compact.json) | 12/5 | 8 | 270,000 | 162 |

## 1. The motion and the windows

Index cells from zero, with rows increasing downwards. A beam enters from outside through a cell side. Empty cells transmit it straight. A backslash sends direction $(u,v)$ to $(v,u)$ and a slash sends it to $(-v,-u)$. A mirror flips immediately after reflection. A trajectory entering a finite rectangle exits it. Indeed, the direction and current position determine the previous cell. Undoing its flip, if any, and reflection recovers the unique preceding state. In a finite state space a path starting with no internal predecessor cannot enter a cycle.

Let $V$ count all cell visits, including empty cells. Hits are at most $V$. There are exactly $V-1$ crossings between neighboring board cells, counted with multiplicity. Only these **internal board crossings** receive charges.

Take every nominal 3×3 window with top left corner $(r,c)$, where $-2\le r,c\le n-1$. Its active rectangle is its intersection with the board. Give the window weight $b^{-r-c}$. A crossing contributes in every window containing at least one endpoint. For evaluating nearby cells only, locations outside the board are empty.

## 2. Reading the integer charges

For a horizontal edge, use the left cell as reference and coordinates relative to the window. For a vertical edge, transpose the coordinates first, so the upper cell becomes the reference. This preserves both mirror types. Let $(i,j)$ be the reference coordinates after this convention. Then $0\le i\le2$, and $j$ runs from $-1$ to $2$.

* For $j=-1$ only the right endpoint is in the window. Charge `low[i]`.
* For $j=2$ only the left endpoint is in the window. Charge `high[i]`.
* For $j=0,1$ both endpoints are in the window. Use the following rule.

Sample the cells **after** the departing cell has been updated and **before** the next cell is processed. Code empty, backslash and slash as 0, 1 and 2. For a leftward or upward crossing exchange codes 1 and 2 everywhere in this sample. The endpoint order stays geometric. This convention defines the charge and requires no assumption about frequencies of opposite directions.

Write $p,q$ for the resulting codes of the reference and other endpoint. Add entry $2i+j$ (zero based) of the `internal` row keyed by $[p,q]$. For each offset $(u,v)$ in

$$
 D=\{(-1,0),(-1,1),(1,0),(1,1),(0,-1),(0,2)\},
$$

also add the same entry of the row $[p,q,u,v,z]$, where $z$ is the sampled code at $(i+u,j+v)$. Missing rows are zero. A third cell outside the nominal window has zero coefficient, which the verifier checks explicitly. Thus the charge can always be computed locally.

## 3. Every crossing contributes positively in aggregate

Fix a crossing and let $s$ be the sum of the two board coordinates of its reference cell. For each possible $(i,j)$ there is exactly one window with this placement. It intersects the board since it contains an endpoint. Its weight is $b^{-s}b^{i+j}$, also in the transposed case.

Write $T(K)=\sum_{i=0}^2\sum_{j=0}^1 b^{i+j}K_{2i+j}$ for a six-entry row. Denote the two boundary arrays by $L,H$ and internal rows by their keys. An exact lower bound on the sum of charges times weights for this crossing is $\delta b^{-s}$, where

$$
\delta=\sum_{i=0}^2(b^{i-1}L_i+b^{i+2}H_i)
 +\min_{p,q}\left[T([p,q])+
 \sum_{(u,v)\in D}\min_{z} T([p,q,u,v,z])\right].
$$

The third site at a given offset is the same physical site in every window that samples it. This is why the minimum over $z$ comes **after** summing its row across positions. The checker evaluates all nine pairs and all three possible codes per offset. Both certificates have $\delta>0$.

## 4. Bounding a window over its entire history

Write its active rectangle in nominal coordinates as $[t,d]\times[l,e]\subseteq[0,2]^2$. A visit starts at a port of the active rectangle and ends at the next departure. Enumerate every assignment of the active cells and every incoming port. For each transition from state $S$ to state $S'$ record the sum $g$ of charges strictly inside the rectangle and the entry and exit port charges $x,y$. A port on the nominal window perimeter can be ordinary, with its array charge. A port strictly inside the nominal window perimeter lies on the board boundary and has no ordinary option. Any port is allowed as a board endpoint with charge zero, a relaxation that includes every actual trajectory.

An entry from the board boundary must begin the first visit to this window. An exit across the board boundary must end its last visit. Between visits its state is unchanged. The following inequalities therefore suffice for an upper bound $E$ on the full window charge. Require $0\le f(S)\le E$ for every state and check each row whenever the indicated ordinary ports exist.

| Visit | Required inequality |
|---|---|
| Ordinary entry and exit | $f(S)+x+g+y\le f(S')$ |
| Board entry, ordinary exit | $g+y\le f(S')$ |
| Ordinary entry, board exit | $f(S)+x+g\le E$ |
| Both ports are board endpoints | $g\le E$ |

Indeed $f$ bounds every prefix ending with an ordinary exit by induction. The last two rows cover a final board exit. Zero visits cost zero.

The checker initializes $f$ at zero, raises it for the second row, then relaxes the first row until stationary. It checks both rows explicitly and takes $E$ as the maximum of $f$ and the left sides of the last two rows. All arithmetic here is integral. Across all 36 rectangles this tests $\sum_{h,w=1}^3(4-h)(4-w)3^{hw}2(h+w)=270000$ transitions per certificate.

Let $A_{tl}$ be the maximum $E$ over bottom and right endpoints $d,e$ for fixed $t,l$. The two computed matrices in order of increasing $t,l$ are

~~~text
Main                            Compact
9943719  7202519  4974196       805252  588170  359784
7202519  4754728  3930117       588170  356954  275346
4974196  3930117   339088       359784  275346   33864
~~~

## 5. Summation and the half-turn

Since $t=\max(0,-r)$, the sums of $b^{-r}$ for the three possible $t$ are bounded respectively by $b/(b-1),b,b^2$. Columns obey the same calculation. Put $w=(b/(b-1),b,b^2)^T$ and $M=w^TAw$. Summing the local upper bounds and the crossing lower bounds for the same weighted total gives

$$
 \delta \sum_{\mathrm{crossings}} b^{-s}\le M.
$$

Under a half-turn the trajectory obeys the same rules and each reference depth changes from $s$ to $2n-3-s$. Apply the inequality again and add. For integer $s$, the sum $b^{-s}+b^{-(2n-3-s)}$ is minimized at the two nearest integers to $(2n-3)/2$, giving $(1+b)b^{1-n}$. Thus

$$
 V\le 1+C b^n,\qquad C=\frac{2M}{\delta b(1+b)}.
$$

This also covers $n=1$, with no internal crossing. The exact arithmetic is

| Certificate | $\delta$ | $M$ | $C$ |
|---|---:|---:|---:|
| Main | 17715902639/470000 | 1571254682155003/4860000 | 628501872862001200/288432610865559 |
| Compact | 285929167/7500 | 109829217888/4375 | 5491460894400/34025570873 |

Since $C+1/b$ is at most 2180 and 162 respectively, the claimed uniform estimates follow for every $n\ge1$. ∎

## 6. Regression tests and discovery

The checker replays hit counts 1, 6, 18, 49, 120, 233, 472, 810, 1768, 3302, 7140, 13282, 28640 and 53214. The first six match the OEIS values. Sizes 7–14 are witnesses only. The small boards use `B` for backslash and `S` for slash, with top entry in column zero. Sizes 3–7 are transcriptions from the local [witness directory](../proof_astra/). Larger boards use the Kamenetsky–Butin pattern as implemented in the [ring construction](../family_astra/family.py). All required data are included here.

For each size the checker replays both orientations, independently accumulates the charge in every window from the physical crossings, and checks the local bounds, weighted sums and final visit bound. The finite tests supplement the proof for arbitrary $n$.

[search.py](search.py) and [convert.py](convert.py) are optional discovery tools. An LP searches for charges with positive aggregate and no positive cycle in the full-window state graph. Violating cycles are added as constraints. The auxiliary internal rows have weighted sum zero before rounding. Integer rounding is followed by the independent exact verification above. The search uses NumPy and SciPy and its failure at a given base would not establish optimality.

~~~powershell
python -B search.py 3 1 2.3 2.4
python -B convert.py opt3_1_2.4.json candidate_pair.json
python -B search.py 3 7 2.335 2.345 2.35
python -B convert.py opt3_7_2.35.json candidate_triple.json
python -B verify.py candidate_pair.json candidate_triple.json
~~~

The earlier bases in each command seed the cycle constraints. On the tested installation these commands regenerated both shipped charge tables byte for byte. The upper bound leaves the lower growth base at 2 and does not establish whether a limit exists.

