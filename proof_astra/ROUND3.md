# Round 3 | Flipping mirrors

**A(6) = 233. The certified interval for A(7) is [472, 720].** The upper bound covers every board and edge entry. The 7 by 7 optimum remains open.

| Search | Result | Nodes | Seconds | Evidence |
|---|---|---:|---:|---|
| Bolt 5, initially zero | 120 exact | 535,692 | 0.0539 first, 0.0318 median | [log](bolt5.txt) |
| Dual 5, initially zero | 120 exact | 500,292 | 0.1960 first | [log](dual5.txt) |
| Six, initially zero | 233 exact | 5,928,953,856 | 162.942 | [log](six-proof.txt) |
| Summit, threshold 745 | upper bound 745 | 1,243,080,124 | 55.503 | [log](summit745.txt) |
| Summit, threshold 720 | upper bound 720 | 4,405,703,530 | 175.541 | [log](summit720.txt) |

Single-worker size 5 times exclude table setup. Parallel times include setup, starting at Java class initialization. All searches used idle priority and an affinity mask of 84 limiting execution to three logical processors. Six used three search workers and Summit used two. These are reproducible computational proofs. The logs record totals, with source for rerunning the searches. Counts alone cannot verify the pruning decisions.

## How to reproduce

Use a fresh Windows PowerShell session in this directory with JDK 17 and Python 3. The launcher compiles the local sources only. Run commands sequentially. It sets priority, affinity and temporary directories for that session.

```powershell
.\round3.ps1 audit
.\round3.ps1 small
.\round3.ps1 six
.\round3.ps1 seven
.\round3.ps1 estimate
```

The [launcher](round3.ps1) prints results to the console. The original logs are retained. The audit checks the saved six-proof.txt. Use a separate log for new runs. To regenerate the auxiliary multi-price estimate after compilation use `java "-Dvariant=dual" GaleEstimate 7 8000 12 0 1` with the launcher's memory settings.

## Why the two proofs work

The [Round 2 argument](WIND.md) establishes the rectangle recurrence, rotation, seam signs, exit accounting, and acyclicity. Use the same physical rule throughout. The ray enters through a port, crosses straight on empty cells or turns on a mirror and flips it immediately. Every completion exits by reversibility. A finite walk starting at an exterior entry has no internal predecessor there, so cannot enter a cycle. Rotations and reflection reduce top entries to the first half including the middle. No pattern symmetry is imposed.

**Six.** [Jet](Jet.java) tabulates the first local segment for every pending cell and direction, instead of pooling them for a 3 by 3 tile. The other tiles are free to accept segments in any port order. Exactly one tile must supply the exterior exit. Maximize each local score over all completions of unknown digits and sum for each possible exit tile. Every actual suffix is included. [Six](Six.java) starts at zero on an unassigned board. Only a terminal trajectory can increase the incumbent. Each worker has its own mutable state and sees a monotonically increasing shared incumbent. An older read can only cause extra work.

The search split after eight decisions. All 4,989 subtrees completed. The first 233 occurred 10.612 seconds into this run. Thread scheduling can change the discovery time and tree counts. [Python](verify_six.py) replayed every logged improvement and checked the per-root ternary identities and job totals. The [winning board](six-replay.txt) entered at the top left, exited to the left of row zero, and made 233 hits in 259 cell visits. The supplied witness is used in audits, never as the initial score in Six.

**Seven.** [Gale](Gale.java) keeps the precise source in a 3 by 4 rectangle. At a decision the pending cell is unknown. Delete its two bits from the address and take the componentwise maximum over its three values. This gives 48 times 4^11 packed 32-bit words, 768 MiB. Unknown digits elsewhere use the same maximum recurrence. If the very first segment leaves directly through the exterior, there is no visit to any other tile. Its separate global cap is 36 hits, enumerated over all complete local states and starting ports. Otherwise the first segment reaches a seam and continues under the usual free-return recurrence. This case always has a nonzero packed no-exit component since the tile may stop returning. The center uses the ordinary center correction.

[Bolt](Bolt.java) maintains both tilings by XOR updates at each assignment, flip and undo. Each tile has a no-exit maximum and an exit maximum. Summing all no-exit values and adding the largest exit-minus-no-exit difference implements the same four choices. A zero exit encoding cannot improve a feasible choice since all no-exit encodings are at least the 4096 bias on inactive tiles, and the score range is small. If no exit is possible the only remaining case is a direct exit. Even a spurious larger difference could only weaken the cap. The 775 runs in [Gale](gale-proof775.txt) and [Bolt](bolt775.txt) produced identical 240,596,593 nodes, cuts and leaves.

[Summit](Summit.java) explicitly expands the top eight decisions, counts early terminals, and distributes the remaining 7,974 jobs with an atomic index. The threshold is fixed. Any terminal above it invalidates the proof. A cut requires hits plus an upper bound at most the threshold. Each root satisfies nodes = 3 times (nodes minus cuts minus leaves) plus 1. The [720 run](summit720.txt) completed all roots and all jobs. The earlier timed 765 attempt was inconclusive by itself.

## Additional bounds tested

* [Dual](Dual.java) takes the minimum over the original vector and two alternating perturbations. In local tile order add +2, -2, +2, -2 to all noncentral internal port charges, then reverse the signs for the other vector. Every crossed seam has one endpoint of each sign. On odd boards the center-facing ports alternate 2 and 0 instead of 1 each. A mirror uses exactly one vertical and one horizontal port per hit, earning 2 scaled units. Empty transits earn a nonnegative amount. For a pending center arrival add the weight of its incident port. The reflected tiling preserves vertical versus horizontal. Both tilings and all three vectors were checked. The extra vector lookups slowed size 7 to 3.18 million nodes/s despite reducing the [sampled tree](dual-est7.txt).
* [Hollow](Hollow.java) uses a second table when the center is known empty. All its center charges are zero because the center contributes no hits. The old pending correction, if applied, only adds slack. Unknown or mirrored centers retain Gale's ordinary table. Summit uses just the ordinary table, so its proof is independent of these two experiments.

## Checks and local probe

The [combined audit](round3-audit.txt) includes [JetAudit](JetAudit.java), [DualAudit](DualAudit.java), and the [packed lookup audit](HollowAudit.java). Independent coordinate walks enumerate all 59,049 size 3 and 172,186,884 size 4 top-entry/board pairs, covering 177,147 and 688,747,536 cell visits. For untouched cells the minimum over completions is taken per tile for the actual exit case. This checks whole classes sharing a path. Lazy states and full orientations are checked at each step of the 120, 233 and 472 paths, including exits. The size 5 and 7 witnesses have mirrors at the center. Additional replays replace those centers with empty cells to exercise that conditional table. The [incremental checks](bolt-check.txt) additionally compare packed codes with fresh encodings during DFS.

[Nearby](Nearby.java) exhausted all 3,542,211 boards within four cell edits of [the witness](board7.txt) at its original entry. [No score exceeded 472](nearby.txt). The original lower endpoint is independently confirmed by the Python walk and the archived [reference simulator log](witnesses.txt). No new reference-simulator run was needed for a higher candidate.

## Performance

Size 5 from zero used 181.1 times fewer nodes than the [plain tree](wind5.txt) in Bolt and 193.9 times fewer in Dual. Bolt's median of five was 1.38 times faster than Wind's 0.043856 s. The first runs differ by 3.16 times and are JIT-sensitive. Size 6's completed from-zero count is 3.64 times smaller than the [old estimate with 233 supplied](wind-est6.txt) and 120.9 times smaller than the estimated plain count. These size 6 comparisons mix a completed count with estimates. The earlier 23 minutes was a single-worker forecast.

### Size 7 projections at 472

| Method | Estimated trillion nodes +/- empirical SE | Matched Mnodes/s | Projected single-worker days | Relative speed |
|---|---:|---:|---:|---:|
| [Wind](frontier-wind.txt) | 303.87 +/- 11.35 | 7.881 | 446.3 | 1.00 |
| [Bolt](frontier-bolt.txt) | 86.37 +/- 4.28 | 10.959 | 91.2 | 4.89 |
| [Hollow](frontier-hollow.txt) | 60.95 +/- 2.75 | 10.772 | 65.5 | 6.81 |

[Frontier](Frontier.java) samples only surviving prefixes. Expand all three assignments of each survivor, count all children, and uniformly retain up to 12,000 continuing prefixes without replacement. When thinning, multiply the weight by the pre-sample count divided by 12,000. Conditional expectation preserves the total at each level. The means and standard errors use twelve replicates per method. The earlier sampler carried dead prefixes too and had higher variance. It estimated [342 trillion](priced-est7.txt) for Wind and [68 trillion](hollow-est7.txt) for Hollow. The [matched rates](matched.txt) use separate five-second DFS runs and exclude setup. The table divides sample means by those rates. It does not measure long-run throughput. The implied 21.8 days with three workers assumes perfect scaling. Memory traffic, load, later branches and the short rate samples can change it substantially. No full 7 by 7 optimum run was started.

