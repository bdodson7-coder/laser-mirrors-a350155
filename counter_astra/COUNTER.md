# A350155 · What a folded two-track counter can store

**No improvement to either reference formula.** I found a geometric restriction on a class of counter circuits that allows arbitrary folds, crossing empty wires, and arbitrary initial mirror states. A genuinely interleaved ladder in this class has only linear running time. A ladder competitive with the 2022 score must be almost completely nested. This is a theorem about the support of the mirrors, not an upper bound on unrestricted A350155.

The [OEIS entry](https://oeis.org/A350155) gives the reflection rule and credits the improved patterns to Kamenetsky and Butin. I use the two formulas supplied in the task as the comparison, without claiming they are the current best at each size. The existing two-way ring identity in [the earlier project note](../family_astra/FAMILY_ASTRA.md) motivated the one-layer experiment below.

## 1. Paired tracks in arbitrary order

Let n be even. Partition the n rows into pairs and independently do the same for the columns. List the n groups in an alternating chain G0, ..., G(n−1), starting with either axis. Each group consists of two physical lines, in any positions. Tile i has the four possible mirrors at intersections of Gi and G(i+1). Use any subset of these sites, in either orientation. Everything outside the n−1 tiles must be empty. In particular, a crossing of two wires does not have to be a mirror.

A cut i is the interface between tiles i and i+1. On each of the two lines of G(i+1), the four possible sites occur in the same order. Write A for Gi and B for G(i+2), reading the physical line from left to right or top to bottom. There are six words.

| Order | Geometry | Arrows from the two ends to the two middle sites |
|---|---|---|
| ABBA | nested forward | both from tile i into tile i+1 |
| BAAB | nested backward | both from tile i+1 into tile i |
| ABAB or BABA | interleaved | one each way |
| AABB or BBAA | separated | both stay in their own tiles |

Count maximal consecutive runs of ABBA and separately maximal consecutive runs of BAAB. Write their lengths as r and the longest length as L, with L=0 if there are none.

**Theorem.** For any boundary launch, the number H of mirror hits satisfies

    H ≤ 6420 [ n−1 + 2 Σ_runs (2^r − 1) ].

Consequences follow directly.

* The sum is at most 2^(n−2)−1 by merging runs. Base greater than 2 is impossible in this model. Bounded L gives O(n), and L ≤ (1−δ)n gives O(n 2^((1−δ)n)).
* For n ≥ 24, beating the even reference requires **L ≥ n−12**. Otherwise every run has length at most n−13. Since n−2 ≤ 2(n−13), convexity gives a sum at most 2(2^(n−13)−1). The bound becomes 6420(n−5) + (25680/8192) 2^n, strictly below 3.25·2^n − 2n − 6 at n=24 and thereafter. Thus at most ten cuts can lie outside one nested run.
* The theorem covers a chain occupying an even square, including unused slots. Padding by one empty line on each axis preserves the score. It does not cover arbitrary dense end gadgets, additional cross-links, or a junction of several chains. In particular the restriction does not follow just from having at most four mirrors per line.

### Proof

Count visits V at **all potential sites**, even those left empty. On a side of a site count crossings in both directions. Counts agree across a gap between consecutive sites because all intervening cells are empty. Any outward side with no further site on its line has at most two crossings, from the initial entry and final exit in total.

For any horizontal side and any vertical side of a site, let x and y be those counts. Then

    V ≤ 2(x+y) + 1.

At an empty site V=x+y. At a mirror a visit avoiding both chosen sides requires a particular orientation. The orientations alternate, so at most one more visit avoids the two sides than uses them. This elementary inequality also appears in the [project's general bound](../theory_opus/THEOREM.md).

Draw the arrows in the table from positions 1 to 2 and 4 to 3 on each four-site line. At each site choose, on each axis, the side toward the nearer end of that line. This side is either exposed to the boundary or supplied by an incoming arrow. On the two-site lines at the ends of the chain choose the exterior side, with no arrow. Each site has at most one incident arrow per axis. A source has V ≤ 5. With a single parent p we have V ≤ 2V(p)+5.

**Why dependencies cannot snake back.** A path alternates between axes, so after crossing from tile i to i+1 it must use cut i+1 next if it continues. A same-tile arrow on that cut changes one group index but preserves the index which made its tail a middle site on the preceding cut. Its head is now middle on both axes and cannot continue. The same reasoning in reverse shows a same-tile arrow can occur only first or last. In particular there are no directed cycles. Any path ending at a site with an outgoing arrow consists of possibly one initial same-tile step from a source, then motion in a fixed direction. The value before that motion is at most 15.

**Why interleaving kills accumulated traffic.** Orient the chain along such a path. Suppose three successive crossings lead through sites

    (a,b) → (b,c) → (c,d) → (d,e)

in four successive tiles, where each letter is an index 0 or 1 in its group. Suppose the first cut is interleaved, and the final site has an outgoing arrow. Write a prime for the other index. The following uses only which sites are at the ends of each line.

1. The site z=(b,c′) is an end on the first cut because c was a middle index on an interleaved cut. It is also an end on the second cut because b is an end index there. Thus V(z) ≤ 5. Its arrow goes to w=(c′,d), by using the other copy of the second cut.
2. The site u=(d,e′) is an end on the fourth cut just as (d,e) is. On the third cut there are two possibilities. For forward nesting w feeds u, so V(w) ≤ 15 and V(u) ≤ 35. The middle neighbor of (d,e) is u. For interleaving u feeds w, so u is a source and V(w) ≤ 21. The middle neighbor of (d,e) is then w.
3. Apply the local inequality at (d,e) using the side toward that middle neighbor and the exposed side on the fourth cut. Thus **V(d,e) ≤ 75**, independently of the traffic three steps earlier.

[local_check.py](local_check.py) verifies the indicated adjacencies for all 48 possible four-cut and path combinations, including same-tile outgoing arrows. The proof only needs the two cases above.

**Summing.** At a site with an outgoing arrow, follow its unique ancestry and consider the t moving steps after any initial same-tile step. If t ≥ 3, omit the last two steps and let ℓ be the number of trailing forward-nested cuts in this shortened path. If there was an interleaved cut in it, the last such cut gives V ≤ 75 three crossings after its start, with ℓ steps remaining. Otherwise the whole path has at most ℓ+2 steps. With ℓ=0 for shorter paths, the inequality V(child)+5 ≤ 2(V(parent)+5) gives in every case

    V ≤ 320 · 2^ℓ.

For each direction and each tile, ℓ is at most the length of the nested run ending two steps before that tile in that direction. Each run of length r contributes at most Σ(k=1..r)(2^k−1) ≤ 2(2^r−1) above the baseline of one. There are four sites per tile. Summing V over sites with outgoing arrows gives at most 4·320 [n−1 + 2 Σ_runs (2^r−1)]. For all remaining sites use V ≤ 5 + 2 Σ_parents V. Each parent is used at most twice. Adding the original sum, multiplying it by at most five and adding 5·4(n−1) proves the stated bound. Hits are at most visits. ∎

## 2. A non-ring carry and return wire

For n=2m pair rows and columns i with i+m, then list row pair 0, column pair 0, row pair 1, column pair 1, and so on. All cuts are ABAB. The following 2×2 arrays specify the mirror types in the four quadrants at each pair of indices. B means backslash, S means slash.

    diagonal (i,i)       subdiagonal (i,i−1), i>0
         B B                        B B
         B S                        . .

Enter downward in column 0. The laser hits (0,0), (0,m), then for i=1 through m−1 it hits (i,m+i−1), (i,m+i). Two bottom mirrors (2m−1,2m−1), (2m−1,m−1) turn it back. For i=m−1 down to 1 it hits (i,i), (i,i−1). Finally the two initially hit mirrors have flipped and send it out the top at column m. Thus this explicit wire takes **4m+2** hits, with m=floor(n/2) after optional empty padding. It demonstrates linear order is attainable in the fully interleaved case. It does not implement exponential counting.

A separate simple restriction applies even to dense gadgets. In a traversal, the hit parity of each row equals the parity of horizontal endpoints on that row, since every internal horizontal segment pairs two hits. The column version uses vertical endpoints. A restoring traversal must therefore have the same endpoint parities as the first. Four distinct vertical ports all on one face cannot implement a main transfer and a disjoint restoring transfer. With diagonal vertical transfers the two top columns must be the two bottom columns.

## 3. One reversible doubling step and the search for better seeds

Use a rectangular core with top-left, top-right, bottom-left, bottom-right ports numbered 0,1,2,3. In initial state I the main transfer P goes 0→3 and leaves J. From J either R (2→1) or S (1→2) restores I. Each letter also denotes its hit count. Add just two rows with mirrors above and below the ports, then transpose the whole rectangle. The row patterns, with dots between the two mirrors, are B B above and B S below. Transposition preserves mirror types.

Before transposition, enter horizontally at top left. The first mirror sends the beam into P. The bottom pair sends it into R. The top pair sends it into P again, and the final bottom-right mirror sends it out. The resets use only the other diagonal pair of added mirrors, once each, with a single inner reset. Transposition swaps the reset labels. Hence

    P′ = 2P + R + 6,    R′ = S + 2,    S′ = R + 2.

Two steps add two to each dimension and give P″=4P+2R+S+20. Thus W=3P+2R+S+24 quadruples every two steps and P after k double steps is P+(4^k−1)W/3−4k. The step spends two new parallel tracks per bit, alternating axes. This implementation reproduces the reference geometry after two steps. It is a control for the construction search, not a new high-scoring family.

### Exhaustive restricted search

[probe.c](probe.c) allows arbitrary (n−2)×n cores, any aligned pair of port columns, and the four added switches above. The first core entry is 0 and the last exit is 3. The three core calls may have unrelated intermediate states. The two intermediate exits must be on different faces, in either order and at either endpoint. After each exit the next entry is the other port on that face. These are the eight possible orders for using both connecting pairs once. The two exterior resets must each use just one inner traversal and restore the board. The search does not claim to cover other exterior circuits.

The depth-first search branches into all three cell types on first use. Unseen cells may remain empty. It derives the first two exits as it goes, checks the third, tracks flip parity by cell, checks one reset, then replays from the restored assignment and checks the other reset. This visits all assignments relevant to those traces. Counts in the logs refer to successful partial assignments, not distinct full boards.

| n | Three-pass traces | Both resets | Max P before reset requirement | Max W with resets | Reference W |
|---|---:|---:|---:|---:|---:|
| [4](search4.txt) | 20 | 16 | 34 | 144 | 156 |
| [5](search5.txt) | 1,837 | 117 | 96 | 336 | 336 |
| [6](search6.txt) | 2,230,826 | 3,120 | 190 | 624 | 624 |

The maxima rule out an eventual improvement from this particular seed search. At 5 and 6 even the unconditioned maximum P is no larger than the reference. Larger seeds remain open.

## 4. Direct verification

[Python generator and simulator](counter.py) and [verification log](verified.txt). Downward entry is at (0,0). The counter exits downward at the last column. The snake exits upward in column floor(n/2). A backslash sends (dr,dc) to (dc,dr), a slash to (−dc,−dr), and the mirror flips after reflection. Empty cells are skipped in the hit count. A reverse launch must undo each flip **before** reflection. Complementing every mirror on the final board lets the same forward simulator do that. The verifier checks the entire reversed hit sequence and the recovered board, not just the total.

| n | Interleaved wire | Doubling counter | 2022 formula | Counter minus formula |
|---|---:|---:|---:|---:|
| 7 | 14 | 428 | 428 | 0 |
| 8 | 18 | 810 | 810 | 0 |
| 9 | 18 | 1,768 | 1,768 | 0 |
| 10 | 22 | 3,302 | 3,302 | 0 |
| 11 | 22 | 7,140 | 7,140 | 0 |
| 12 | 26 | 13,282 | 13,282 | 0 |
| 13 | 26 | 28,640 | 28,640 | 0 |
| 14 | 30 | 53,214 | 53,214 | 0 |
| 15 | 30 | 114,652 | 114,652 | 0 |

The 3×5 and 4×6 seeds in the generator have signatures (42,6,6) and (88,8,8). One layer makes the square signatures (96,8,8) and (190,10,10). The recurrence gives exactly 7·2^(n−1)−2n−6 for odd n ≥ 5, and 13·2^(n−2)−2n−6 for even n ≥ 6. The generator uses a separate 4×4 reference seed for n=4.

Run in this directory with standard Python, without optimization so assertions execute.

~~~powershell
python -B counter.py --through 15
python -B counter.py --board 9
python -B counter.py --board 8 --snake
python -B local_check.py
~~~

Optional rerun of the single-thread Windows search using MinGW. The second argument limits runtime in seconds. Only logs ending in “complete” certify exhaustion.

~~~powershell
$env:Path = "C:\msys64\ucrt64\bin;" + $env:Path
$env:TEMP = $PWD.Path
$env:TMP = $PWD.Path
gcc.exe -O3 -Wall -o probe.exe probe.c
foreach ($n in 4..6) { .\probe.exe $n 95 }
~~~

**Where to try next.** To escape the proof, let a carry line reach a fifth potential site, or couple two chains at a junction. A fifth site creates a center with no adjacent exposed endpoint on that line. The dependency argument and the four-cut traffic bound no longer apply. That is a specific opening to test, not evidence that a faster gadget exists.

