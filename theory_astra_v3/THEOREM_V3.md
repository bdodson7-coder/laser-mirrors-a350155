# A350155 — a 14-cell window bound

For every integer $n\ge1$, the maximum number of reflections in [OEIS A350155](https://oeis.org/A350155) satisfies

$$
\boxed{a(n)\le \frac{23421}{1000}\left(\frac{231267407}{100000000}\right)^n
=23.421\,(2.31267407)^n.}
$$

This improves both the base and the factor in the [Round 2 result](../theory_astra/THEOREM_ASTRA.md). Together with the lower construction $3\cdot 2^n-6$ listed by OEIS it gives
$2\le\liminf a(n)^{1/n}\le\limsup a(n)^{1/n}\le2.31267407$.
Whether the growth base is 2 remains open.

## Reproduce the proof

[standalone.py](standalone.py) contains the entire verifier, both integer certificates, the small boards and the optional C++ loop. Copy that file alone into a writable directory and run either command with assertions enabled.

~~~powershell
python -B standalone.py
python -B standalone.py --fast
~~~

The default command uses only the Python 3.9+ standard library. [bundle.py](bundle.py) builds the single file from [verify.py](verify.py), the C++ source and three data files, [primary.json](primary.json), [correction.json](correction.json) and [small.json](small.json). The faster command compiles [four.cpp](four.cpp) with C++17 g++ on PATH for the local enumeration. On this machine append `C:\msys64\ucrt64\bin` to PATH if needed. The [verification transcript](verification.txt) is from the faster command. Neither route needs the numerical search, a GPU, or the previous theorem.

Each table covers **87,421,248** state and incoming-port choices across **98** nonempty clips. Together they require **174,842,496** local checks. Both use integer charges and exact rational summation. The faster loop uses signed 64-bit arithmetic. With $L=10^{14}$ it checks that each input has magnitude at most $L$, each running internal sum at most $1000L$ and each potential at most $10000L$. At most seven charges enter one step and two ports enter a relaxation, so even the additions before the checks fit.

## 1. Windows and their charges

Use zero-based rows and columns. A beam starts at a board edge. An empty cell transmits it. Backslash sends $(u,v)$ to $(v,u)$ and slash to $(-v,-u)$, then the mirror flips. Every visit from a boundary exits a finite shape. The previous cell is determined by the current direction, and undoing its flip and reflection recovers the preceding state uniquely. A state entered from outside has no internal predecessor, so its path cannot enter a cycle.

Let $V$ count all cell visits. There are $V-1$ crossings between board cells, and $a(n)$ is bounded by the maximum possible $V$. Take every translate anchored at $(r,c)$, $-3\le r,c\le n-1$, of the transpose-symmetric template

~~~text
1110
1111
1111
0111
~~~

Only cells marked 1 on the board belong to the window. The two missing corners create extra ports. For samples only, off-board cells are empty.

Charge every crossing in all windows containing at least one endpoint. For vertical crossings transpose the coordinates first. The reference is the geometrically left endpoint, or the upper endpoint before transposition. Write $(i,j)$ for its nominal window coordinates after this convention and $s$ for the sum of its board coordinates. The anchor depth is $t=r+c=s-i-j$.

Each table stores a rational parameter as a string, the template, the transpose flag and integer entries keyed by $[0,i,j,p,r',u,v,k]$. Missing entries are zero.

* For a single endpoint in the template use the perimeter key with final five fields $[-1,-1,0,0,-1]$.
* Otherwise sample just after departure and before arrival, coding empty, backslash and slash as 0, 1 and 2. Exchange 1 and 2 for movement left or up, including on third sites. Use the two endpoint codes $p,r'$ in geometric order. Add the pair entry with $(u,v,k)=(0,0,-1)$ and the third-site entries where $k$ is the code at $(i+u,j+v)$, for offsets
  $(-1,0),(-1,1),(1,0),(1,1),(0,-1),(0,2)$.

The verifier checks support. Every placement occurring in a table corresponds to one translated window at this crossing. All placements sampling an offset see the same physical code.

## 2. Local histories

Intersect the 4 by 4 box with each possible clipping rectangle, then retain the marked cells. Two of the 100 rectangles give no cells. For each remaining set $P$ enumerate every mirror mask, orientation and incident port. The count is $\sum_P3^{|P|}|\partial P|$, with one term per clip and one port per exposed cell side.

A visit from state $S$ to $S'$ has internal sum $g$ and possible ordinary entry and exit charges $x,y$. A port leading within the nominal box but beyond the clipped rectangle cannot be ordinary. Ports leading to an omitted corner within the clip or beyond the nominal box may be ordinary. Allow any port to be a board endpoint at zero charge. This covers every physical case.

Between visits the window state stays fixed. For each mask, start potentials $h,f$ at zero. Raise $f(S')$ to at least $g+y$ whenever ordinary exit is possible. Relax and check both potentials $p=h,f$ on all ordinary visits,

$$
p(S')\ge p(S)+x+g+y.
$$

Thus $h$ bounds a chain of ordinary visits and $f$ also allows a first visit beginning at board entry. Four caps follow by induction,

$$
O=\max h,\quad S_0=\max f,\quad
F=\max\{O,\max(h(S)+x+g)\},\quad
A=\max\{S_0,\max(f(S)+x+g),\max g\}.
$$

Terms with $x$ require an ordinary entry. The last term covers a single visit touching both board endpoints. The caps apply respectively when the window contains neither endpoint, the first, the last, or both. Maximize each over masks and bottom and right clip edges, keeping $\alpha=\max(0,-r)$ and $\gamma=\max(0,-c)$ fixed.

## 3. A positive charge for each pair of opposite crossings

Write $B=2.31267407$, $q=2$, $T=n-2$, and let $W,U$ be the primary and correction tables. Use one fixed weighted combination throughout each window history,

$$
B^{-t}[(1-\lambda_t)W+\lambda_t U],\qquad
\lambda_t=\begin{cases}(q/B)^{T-t}&t\le T,\\0&t>T.\end{cases}
$$

All coefficients are nonnegative. The value 2 is an auxiliary parameter.

For table $K$ let $m(K,b,z)$ be the minimum crossing charge summed over placements $i+j\ge z$ with weights $b^{i+j}$. Compute it by grouping equal final five fields, adding the perimeter sum, then minimizing over the nine pairs. For each pair add the six separate minima over third codes **after** summing each offset across placements. This lower bound covers all environments.

Set $\delta=m(W,B,-1)>0$ and $D_z=m(U-W,q,z)$. The charge for depth $s$ is at least

$$
\delta B^{-s}+B^{-T}q^{-z}D_z,\qquad z=s-T,
$$

since $t\le T$ exactly when $i+j\ge z$. A half-turn sends $s$ to $2n-3-s$, hence $z$ to $1-z$. The two primary weights sum to at least $(1+B)B^{1-n}$ by minimizing at the nearest integers to the midpoint. The pair therefore contributes at least $JB^{1-n}$, where

$$
J=(1+B)\delta+B\min_{1\le z\le7}
\left(q^{-z}D_z+q^{z-1}D_{1-z}\right).
$$

The larger index is at least 1. For $z\ge7$ the first term vanishes and the second increases because $D_{1-z}=D_{-1}>0$. The smallest paired correction has floor $71\,345\,980\,695$ and $\lfloor J\rfloor=165\,000\,011\,233$.

## 4. Four rotations and the factor

Apply the argument at rotations 0, 90, 180 and 270 degrees, swapping mirror types on the odd quarter-turns. These are valid trajectories with the same $V$. Their combined charge is at least $2J B^{1-n}(V-1)$.

For each anchor take the four caps from Section 2. For $n<7$ mix the two cap tables with the actual $\lambda_t$. For $n\ge7$ take their componentwise maximum. Multiply by $B^{-t}$ in both cases. Denote the resulting entries by $o,s_0,f,a$. Charge $o$ to every window and allow surcharges

$$
x=\max(0,s_0-o,a-f),\qquad y=\max(0,f-o)
$$

if it contains the initial or final cell, respectively. These cover all four cases, including coincident endpoints.

Let $M$ bound the sum of $o$ in one orientation. For small $n$ sum over the finite anchor range. For $n\ge7$ use $M=w^\mathsf{T}O_*w$ with $O_*$ the unweighted componentwise maximum of the two ordinary cap matrices and $w=(B/(B-1),B,B^2,B^3)$. This extends nonnegative anchor coordinates by a geometric series.

For an endpoint $(r,c)$ sum its $x$ over anchors $(r-i,c-j)$ for all 14 marked sites $(i,j)$. Sum that allowance over the four rotations of $(0,j)$ and maximize over $0\le j<n$ to get $X$. Define $Y$ likewise for $y$. Every boundary cell is in one of those orbits. For $n\ge7$ the size-7 maxima suffice. Indeed, when the distance to one end of a side is at most 3, holding it fixed as $n$ grows makes every varying coordinate at least 3. Its clipping index remains zero and its weight can only decrease. For $3\le j\le n-4$, all clipping indices are fixed and the sum is a nonnegative linear combination of $B^j$ and $B^{-j}$. Convexity puts the maximum at an endpoint of this interval.

Consequently

$$
a(n)\le V\le 1+\frac{4M+X+Y}{2JB}B^n.
$$

For $n\ge7$ the ceilings of $M,X,Y$ are $3\,664\,310\,743\,686$, $1\,632\,379\,027\,037$, $1\,582\,520\,260\,604$. The verifier bounds the additive 1 by adding $B^{-7}$ to the factor. For sizes 1 through 6 it adds $B^{-n}$ instead. The resulting factors rounded **up** to thousandths are

| $n$ | 1 | 2 | 3 | 4 | 5 | 6 | $\ge 7$ |
|---|---:|---:|---:|---:|---:|---:|---:|
| Upper factor | 14.552 | 13.936 | 13.932 | 14.680 | 15.530 | 16.457 | 23.421 |

This proves the stated bound. The checker also replays 1, 6, 18, 49, 120, 233, 472, 810, 1768, 3302, 7140, 13282, 28640 and 53214 hits in all four orientations. It checks each window's account and the combined inequalities. These 56 replays are regression tests, with no optimality assumption.

## 5. Discovery and independent checks

* **Sol A, [alternative windows](sol_rect/NOTES.md).** Tested 15-cell missing-corner windows, a joint 14/15-cell model and 3 by 5 rectangles. It showed that a fixed integer table can be retested at a lower base without changing its local graph. It verified the sharper 14-cell table at 2.3127.
* **Sol B, [synchronization](sol_sync/NOTES.md).** Perimeter samples and adjacent pairs gave a separate 3 by 3 certificate at 2.346, outside the old 97-cycle feature family. Four-cell interactions and a 14-cell extension did not yield a stronger verified result. Its [Python subset check](sol_sync/four_subset_check.py) counted the full transitions independently and cross-checked caps on smaller clips.
* **Sol C, [global bounds](sol_global/NOTES.md).** Separated ordinary histories from endpoint histories and derived the four-rotation orbit bound. The final implementation applies this method directly to clipped windows with the two charge tables.
* **Coordinator.** Starting with the earlier 2.315 search, [refine.py](refine.py) found the 2.313 table. [rounding.py](rounding.py) and [rebase.py](rebase.py) produced the primary integer certificate at 2.31267407. [optimize.py](optimize.py) searched for a correction by adding violated cycle and paired crossing inequalities. The winning $q=2$ correction has 235 entries alongside 265 primary entries. The [full 4 by 4 trial](deep.log) still had violated cycles at 2.31 when stopped. A [checkpoint](sol_rect/DEEP_CHECKPOINT.md) preserves the cycle constraints. This is a search outcome, with no implication of optimality.

Only the exact certificate and verifier are needed to establish the theorem.
