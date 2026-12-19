# Cycle reset search on 7 by 7 boards

Run from the project directory. The Java search and the neural driver both write the pool. Run them sequentially with no other trainer rewriting it. The dashboard server can stay up. Pick a fresh baseline filename for each independent experiment.

```powershell
javac LaserSearch.java RectResetSearch.java CycleResetSearch.java CycleResetTest.java
java CycleResetTest
.\.venv\Scripts\python.exe nn\test_cyclereset_net.py
Copy-Item data\pool_n7.tsv tmp\cycle_start.tsv
$p = Start-Process java -WindowStyle Hidden -PassThru -ArgumentList '-XX:ActiveProcessorCount=4 -XX:+UseSerialGC -Xmx512m CycleResetSearch 240 4 6472' -RedirectStandardOutput results\cycle_java.log -RedirectStandardError results\cycle_java.err
$p.PriorityClass = 'Idle'
$p.ProcessorAffinity = 63
$p.WaitForExit()
if ($p.ExitCode -ne 0) {throw 'Java search failed'}
.\.venv\Scripts\python.exe -u nn\cyclereset_net.py --gens 6 --samples 1024 --steps 9000 --threads 4 --epochs 4 --batch 64 --seed 6472
java CycleResetSearch --report tmp\cycle_start.tsv
java CycleResetSearch --labels results\cycle_reset_discoveries_7x7.tsv tmp\cycle_discovery_labels.tsv
```

The seed fixes the random streams. Timing, worker scheduling, GPU arithmetic and warm starts can change the results. The network resumes weights from `checkpoints/cyclereset_n7.pt` and uses one CPU training thread and a separate Java pool of up to five low-priority workers. Java search workers set minimum thread priority. The Windows commands above limit CPU affinity to the first six logical processors.

## What counts

* An arrival is indexed by mirror hits, skipping empty cells. Save the mirror-flip parity immediately before each bounce. For arrivals i and j at the same mirror with opposite incoming directions, require that this mirror changed and the parity XOR is a single C4 or C6. The four or six edges join row and column vertices. All active vertices must have degree two. A disconnected union of simple cycles would require at least eight edges.
* L is the longest identical mirror-cell sequence starting at i and j, capped at j-i to keep copies disjoint. Require L at least two. B is j-i-L. Reports use one-based hit indices, zero-based entry columns and row-major masks with bit zero at the upper left.
* Count a nested reset only when its entire maximal span lies inside the first L hits and begins strictly after the parent's first hit. This avoids reusing the parent's exceptional reverse arrival. A dynamic program keeps longest chains for C4 only, C6 only and both types. A mixed chain can have either outer type. The outer6 field specifically requires a C6 enclosing a C4, possibly with intervening levels. Replay length and nesting are descriptive, with no proof of causal amplification.
* Asymmetric means no nontrivial square symmetry of the oriented initial board and no square symmetry mapping the bounce sequence to its reverse. The family key is the lexicographically smallest hit-cell sequence over all eight symmetries and both time directions. This intentionally merges entries with identical bounce paths even when unused cells differ. New means absent from the frozen starting pool under this rule.
* The search alternates hit-focused and cycle-focused annealing. Some edits occur mid-trajectory and are run backward to reconstruct the entry. Closed or very long reverse walks are discarded after 4,096 grid steps. A fast hit filter screens large losses before exact tracing. Retain new asymmetric families at 360+ hits, C6 at 325+, mixed at 280+, plus category records. Each saved result passes LaserSearch.refSim. The journal is cumulative, and the sorted merge keeps the original pool without density truncation.
* The compact transformer sees geometry, six trace channels, separate longest-replay C4 and C6 masks and their neighbors. It infills masked cells with a three-step sampler. The auxiliary head regresses L4, L6, depth and mixed depth. Each generation sends novel board edits to the same Java engine and refreshes the shared pool and dashboard. Raw and boosted maxima may rediscover known paths. Neither training loss nor an isolated generation establishes improvement over unguided search.

## Files

The pool and discovery journal are tab-separated hits, entry column and 49 board characters. The label export adds decimal C4 and C6 masks, L4, L6, depth, mixed depth, asymmetry flag and a readable chain summary. The best report contains multiple boards with category and source fields. The combined report compares the cumulative journal to the chosen snapshot. Per-generation reports use the dashboard step number. The dashboard JSON and history CSV follow the existing project format.

## Measured run on December 17, 2026

Four low-priority workers completed 930,893,568 Java candidate evaluations in 240.001 seconds. The RTX 3060 Ti trained for six generations with 4,798 edited boards after deduplication within each generation. The neural stage spent 31.2 seconds including 43,186,798 candidate evaluations with local improvement. These counters include repeated paths. The combined total was 974,080,366. The neural raw maximum was 374, and generation five recovered the 472 incumbent after improvement. The best newly retained path from the neural stage scored 341. Java contributed 611 new paths and the neural stage added 18.

The frozen starting pool had 28,273 rows and 27,908 distinct paths. All 629 additions were asymmetric and absent from that pool. The final pool had 28,902 rows. Of the new paths, 404 had mixed nesting, including 333 with a C6 wrapping a C4. The remaining mixed paths had C4 outside C6. The mixed depth counts were 324 at depth two, 48 at depth three and 32 at depth four.

| Category | Existing best | Best new |
| --- | ---: | ---: |
| Any path | 472 | 374 |
| Asymmetric | 380 | 374 |
| Asymmetric with C6 | 377 | 374 |
| Asymmetric with mixed nesting | 374 | 351 |

The 374-hit addition has separate C4 and C6 events. The 351-hit path repeats ten hits around a C4. A 313-hit board has the longest new outer C6 replay of 112. The strongest new depth-four mixed path scores 293. Its C6 starts on hits 1 and 191 and replays 94 hits. The C4 replays inside it have lengths 36, 14 and 2. These patterns already existed at the level of cycle types in the starting pool. The discoveries are new paths, with no claim of global novelty or optimality.

The baseline for this specific run is `tmp/cycle_initial_7.tsv`. The independent Python audit below checks all added paths and reported chains against that baseline, including explicit graph connectivity, opposite arrivals, exact replay and containment. The audit takes the labels for only this run's new rows. For subsequent runs, filter cumulative journal rows already in the new baseline before exporting labels.

```powershell
.\.venv\Scripts\python.exe nn\audit_cycles.py tmp\cycle_initial_7.tsv results\cycle_reset_labels_7x7.tsv
```

