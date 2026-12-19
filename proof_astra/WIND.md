# Bounding the flipping-mirror path with chronological rectangles

**Certified interval for A(7) = [472, 790].** The earlier global ceiling was 2,250. The fast rectangle table alone gives 903, or 902 if the pending ray is fixed precisely at each root. Search with the fast table proves 790 for every entry and board, including asymmetric ones. No board above 472 was found. This pass concentrated on the upper bound.

The 5 by 5 proof found 120 from zero in 539,403 nodes. That is a 179.9-fold reduction from the plain tree. See [Wind.java](Wind.java), [the 790 certificate](wind-proof790.txt), [the exhaustive audit](wind-audit.txt) and [the 5 by 5 benchmark](wind5.txt).

## How the bound works

For 7 by 7, rotate a 3 by 4 rectangle around the center. Also try the reflected tiling. All cells are covered exactly once except the center.

    A A A A B B B
    A A A A B B B
    A A A A B B B
    D D D * B B B
    D D D C C C C
    D D D C C C C
    D D D C C C C

Each rectangle has two outside sides and two open sides. A local state stores every cell's current value as empty, slash or backslash. Reflecting or rotating by an odd number of quarter turns interchanges the mirror labels. Follow a ray through the entire rectangle, flipping mirrors at each hit, until it leaves. The next visit can enter at any open port, in the new state. This preserves the order of visits and the flips inside the rectangle. It relaxes which neighboring rectangle actually sends the beam back, and when.

For each state, maximize the local score in two cases. In the first case the ray never exits the board here and can stop returning at any time. In the second case its last segment goes out through an exterior side. For a free return, maximize over all the open entry ports. For the rectangle containing the pending ray, force the first segment to start at the pending cell and incoming direction, with no fee on that initial arrival. For the fast search on sizes 6 and 7, the first segment may instead start anywhere in that rectangle. This includes the actual start. The precise audit enumerates the specified source as well.

These recurrences terminate. A single segment arriving at the edge of a rectangle must leave it by reversibility of the internal walk. An actual pending start has the same property. More generally, an internal cycle would violate the old corner inequality, since repeating the cycle arbitrarily often would exceed the finite caps from bounded top and left counts. The free-return graph is acyclic for the same reason. Repetition of a cycle would give arbitrarily many open crossings with zero top and left crossings. The old monotone corner sweep in README.md bounds every edge for such a collection of visits. Its proof only uses the alternating mirror counts and still holds across separate visits with the orientation carried forward. The program also rejects a recursive dependency cycle.

### Shared crossings

Use twice the number of hits for odd sizes. An open port going to the center scores +1 per crossing in either direction. Every center visit contributes two such crossings except that a suffix starting at the center needs a single extra +1 for the pending arrival. This pays for every hit at the center, and can overcount if it is empty.

For the top-left rectangle in the diagram, the open right port at row i connects exactly to open bottom port i in the next rectangle's local frame. Charge the former minus p[i] and the latter plus p[i], for either travel direction. With zero-based coordinates use p = (3, 2, 2) on size 7, (2, 2) on size 5 and (2) on size 3. Each completed crossing contributes zero to the global sum. The pending arrival in a suffix gets no seam charge because its previous step is outside that suffix. The prices were selected by testing integer weights on the free-return table. Soundness holds for any matching opposite weights. They discourage a local maximum that would require many more crossings on one side than its neighbor can support. On even sizes use four disjoint equal squares, unit hit weights and zero prices.

The table stores each case as its maximum plus 4096, with zero reserved for impossible. Each update checks packing range. The 7 by 7 table covers 531,441 complete states. For a partial state take the componentwise maximum over the three assignments of one unknown digit, recursively. For each of the four possible exit rectangles sum that rectangle's exit maximum and the other three no-exit maxima. Discard an impossible case. Maximize over the cases, include the pending-center correction, divide by the scale and round down. The true exit is included. Each tiling independently upper-bounds the suffix, so on odd sizes take their minimum.

### From local caps to a global certificate

Search from every top entry through the middle column after rotation and reflection. No symmetry of the board is imposed. Advance deterministic runs, branch three ways at the first unassigned cell, and undo flips on return. Cut only when hits already earned plus the suffix cap cannot exceed the current threshold. Starting at zero gives an exact maximum on completion. With a proposed ceiling T, a completed run with best still T proves the upper bound, even if no board attains T. A timeout provides no certificate. The search resets the working grid before every run. Older logs show done and best, and the current executable also prints a proved flag for nonzero targets.

### Audit

WindAudit.java independently walks the grid using row and column velocities. On sizes 3 and 4 it enumerates every top column, including both halves. Each first visit branches on all three values. At each terminal, untouched cells represent 3^u full boards with exactly the same path. On every step of that path it checks the bound with unseen cells unknown. It also takes, for each tile and the true exit case, the minimum of its table value over all assignments of the u untouched cells. This checks the worst full-board cap across the entire class at once. The tiles are disjoint. Both tilings, the precise source and the fast lookup are checked. Counts must sum to n times 3^(n squared). Rotation handles the other entry sides.

The exhaustive checks cover 59,049 board-entry pairs on size 3 and 172,186,884 on size 4, representing 177,147 and 688,747,536 in-grid steps. Witness replay checks every step and the terminal state with both lazy and complete orientations. The 120, 233 and 472 paths have 131, 259 and 543 in-grid steps. Minimum in-grid slack with the precise source and actual exit rectangle was 2, 14 and 5 respectively. Witness.java calls LaserSearch.refSim and check_witness.py independently traces complex coordinates. See wind-audit.txt and witnesses.txt.

## Measurements and projections

One idle-priority search thread, with affinity limited to two logical CPUs, using Java 17. A node includes its deterministic corridor. Target runs stop exploring any subtree whose cap meets the target. Search times exclude setup and JVM startup.

| Task | Initial threshold | Completed nodes | Seconds | Evidence |
|---|---:|---:|---:|---|
| 5 plain | 0 | 97,023,405 | 2.7024 | wind5.txt |
| 5 empty first | 0 | 2,189,559 | 0.3108 | wind-small.txt |
| 5 mirrors first | 0 | 539,403 | 0.1704 first, 0.0439 median of five | wind5.txt |
| 5 verify incumbent | 120 | 462,996 | 0.0370 | wind5.txt |
| 7 ceiling | 830 | 54,371,953 | 7.8965 | check830.txt |
| 7 ceiling | 815 | 140,629,096 | 23.4227 | priced7.txt |
| 7 ceiling | 790 | 648,128,050 | 108.6056 | ceiling790.txt |

The final unlimited rerun in wind-proof790.txt completed in 99.4195 seconds plus 0.8816 seconds of setup, with the same 648,128,050 nodes, 193,919,645 cuts and 238,165,723 leaves as the first 790 run. Both satisfy the four-root ternary-tree identity.

The 5 by 5 table took 0.0232 seconds to set up in wind5.txt. The first search from zero beats 2.331 seconds by 13.7 times. It uses 179.9 times fewer nodes than plain DFS. With the old empty-first branch order, the bound alone gives a 44.3 times reduction. The earlier 9.43 times figure was for checking the old flow rule at every decision, whereas its 2.331 second timing was for a single depth check. The new search checks at every decision and tries backslash, slash, then empty. The historical run on 790 used a 170 second limit and completed. Its setup took 1.211 seconds. A threshold is a proposed upper limit, never evidence for a lower bound.

For each of sizes 6 and 7, WindEstimate.java used 12 replicates, a sample of up to 8,000 live prefixes per depth, and fixed incumbents 233 and 472. It carries pruned paths along for the plain baseline and never gives their descendants credit in the pruned tree. Uniform resampling without replacement with frontier-size / sample-size weights estimates each total. The pruning rule is independent of order when the incumbent stays fixed.

| Size | Plain nodes, mean +/- SE | Pruned nodes, mean +/- SE | Node ratio | Plain / pruned Mnodes per second | Projected time ratio |
|---|---:|---:|---:|---:|---:|
| 6 | (7.167 +/- 0.097) x 10^11 | (2.160 +/- 0.056) x 10^10 | 33.2 | 26.974 / 15.545 | 19.1 |
| 7 | (5.612 +/- 0.109) x 10^16 | (3.424 +/- 0.195) x 10^14 | 163.9 | 23.791 / 7.245 | 49.9 |

Dividing the sampled node totals by the rates from separate five-second DFS runs gives about 23 minutes on size 6 and 1.50 single-worker years on size 7, compared with 7.38 hours and 74.7 years for the corresponding plain loops. These extrapolations are especially sensitive to the mix of early and late nodes, cache behavior, machine load and how typical the sampled branches are. No completed optimality proof on size 6 or 7 is claimed. See wind-est6.txt, priced-est7.txt, wind-timed6.txt and wind-timed7.txt. On size 7, 3,162 of 8,000 sampled depth-25 prefixes in the first replicate already have total caps at or below 472. The median is still 496. The next missing constraint is which port of the adjacent rectangle can take the next segment, in order.

## Reproduction

Run from this directory in a new PowerShell session. The Java arguments after n are comma-separated gate depth, stride, time in seconds (zero is unlimited) and initial threshold. The 790 command may take a few minutes. Recompiling the reference source into this folder keeps the parent untouched.

```powershell
. .\init.ps1
$env:TMP=$PWD.Path
$env:TEMP=$PWD.Path
javac Flow.java Wind.java WindAudit.java WindEstimate.java
javac -d . ..\LaserSearch.java Witness.java
java Witness
python -B check_witness.py
java WindAudit
java Wind 3 0,1,0,0
java Wind 4 0,1,0,0
java "-DemptyFirst=true" Wind 5 0,1,0,0
java Wind 5 0,1,0,0 0,1,0,0 0,1,0,0 0,1,0,0 0,1,0,0 0,1,0,120 99,1,0,0
java Wind 7 0,1,0,790
java WindEstimate 6 8000 12 0 1
java WindEstimate 7 8000 12 0 1
java Wind 6 0,1,5,233 99,1,5,0
java Wind 7 0,1,5,472 99,1,5,0
```

