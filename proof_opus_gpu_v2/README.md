# proof_opus_gpu_v2 — 7×7 laser-mirror exact proof, RTX 3060 Ti, v2

**Result.** The exact 7×7 proof (threshold 472) took **4 h 58 min** on the RTX 3060 Ti, down from 33–38 h for `proof_opus_gpu`. Two independent gains multiply:

* **Kernel: ≈4.8× faster per node.** The 3-minute run at 472 does **2.23 G nodes/s**, against the baseline's 461.6 M/s. With Astra's tables the tree is node-for-node identical to the baseline's.
* **Tree: ≈0.64× the nodes.** Re-priced seam tables give 0.713× (Frontier estimate at 472, exact-count checked at 680/640/600). The left-right symmetry of the middle-column root gives another 0.895×. Both are zero per-node cost.

| Same GPU, same thresholds | baseline `proof_opus_gpu` | v2, Astra tables, SYM=0 (identical tree) | **v2 production** |
|---|---|---|---|
| n=6 ≤ 233 (proves A(6)=233) | 8.67 s | 2.45 s | **2.45 s** |
| n=7 ≤ 680 | 40.9 s (2.088e10 nodes) | 8.16 s (same 2.088e10) | **4.61 s** (9.27e9) |
| n=7 ≤ 640 | 251.4 s (1.2155e11) | 47.2 s (same 1.2155e11) | **24.5 s** (5.95e10) |
| n=7 ≤ 600 | 22.4 min (6.314e11) | 262 s (same nodes, cuts, leaves) | **140 s** (3.356e11) |
| n=7 = 472, rate (measured, 3–5 min) | 461.6 M/s | 2.219 G/s | **2.231 G/s** |
| n=7 = 472, full proof (projection) | 33–38 h (6.10e13 nodes) | ≈ 7.6 h | **≈ 4.8 h** (3.9e13 nodes; range ≈4.2–5.6 h) |

*Production* means `kernel_v3.cu` with FCACHE=2, SYM=1, block 128 and the tables `tables/n7_313_422` (plain-table seam prices 3,1,3; hollow-table prices 4,2,2). Every run above that completed passed the ternary-tree identity check, `nodes = 3·(nodes−cuts−leaves) − symskips + roots`.

**Soundness** (details below). The search proves n = 4, 5, 6 exactly (49, 120, 233, with independently re-simulated witnesses), reproduces the baseline tree node-for-node wherever the bound is unchanged, and never prunes the 7×7 472 board. Every node of its DFS path has bound ≥ 472, with minimum slack 58. `verify_small.py` runs 22 checks and all pass (`logs/verify_small.txt`).

## Run it

```powershell
# exact 7x7 proof, ~5 h, resumable (checkpoint every 10 min and on Ctrl+C; auto-resumes after a crash)
powershell -ExecutionPolicy Bypass -File .\run_full_7x7_v2.ps1
```
The [completed run](logs/n7_472_full_v2.txt) finished with best score 472. Use a separate log path for new runs. Rerunning the script continues from `ckpt\n7_472_v2.pt`. It runs at BelowNormal priority. The driver sleep-polls the GPU, so the CPU stays essentially idle, but the desktop will feel sluggish because the GPU also drives the display.

* **Done:** the script exits 0 when the search is complete and verified. The last line of `logs\n7_472_full_v2.txt` then shows `"done": true, "best": 472` and `"identity": true`.
* **Better board:** a board above 472 would raise `best` and be printed with an independently re-simulated `"witness"`.
* **Exit codes:** 2 means stopped (checkpoint saved, rerun to resume); 3 means a verification failure, which is never retried.

Other commands, all from this folder with `..\.venv\Scripts\python.exe`:

```text
python verify_small.py                                   # 22 correctness checks (~40 s)
python bnb2.py 6 --init 233                              # A(6) <= 233 in ~2.5 s
python bnb2.py 7 --init 640                              # production config (defaults), ~25 s
python bnb2.py 7 --init 640 --tables ..\proof_opus_gpu\tables\n7 -D SYM=0   # baseline tree, node for node
python bnb2.py 7 --init 472 --time 180                   # the 3-minute benchmark
java -Xmx7g -XX:+UseSerialGC -cp "build/astra;build/dump" TableDump3 7 tables\n7_313_422 3,1,3 4,2,2
                                                         # rebuild the production tables (~10 s); SHA-256 in tables_sha256.txt
java -Xmx3g -cp "build/astra;build/dump" PricedFrontier 7 tables\n7_313_422 472 12000 48     # Frontier estimate
java -Xmx3g -cp "build/astra;build/dump" Audit witness tables\n7_313_422                     # 472 board never pruned
java -Xmx3g -cp "build/astra;build/dump" Audit random tables\n7_313_422 200000 2 3000000      # exhaustive bound audit
```
`build/astra` holds Astra's unmodified sources from `..\proof_astra`, compiled with `javac -d build/astra -sourcepath ..\proof_astra ...`. `build/dump` holds `java/*.java`.

## Projection for the full proof

Nodes ≈ 4.345e13 × 0.895 ≈ **3.89e13**:

* **4.345e13 ± 0.073e13:** `PricedFrontier` at 472 on the production tables (Astra's Frontier estimator, same seed, K = 12000, 48 reps).
* **0.895:** the measured SYM factor, 59.55e9 / 66.53e9 at 640 with the same tables.

At the measured **2.231 G nodes/s** this is **17,400 s ≈ 4.8 h**.

The estimator's calibration on these tables against exact GPU counts is +0.3% at 680, −4.2% at 640 and +1.2% at 600 (`logs/frontier_calib_v2.txt`). On Astra's tables it is −0.3%, +1.6% and +0.7%.

The caveats are the same as the baseline's. The estimator is a sampler, and the calibration covers 680–600, not 472, so a heavy tail deeper in the tree could make the real count larger. The rate was steady at 2.23–2.24 G/s over the 3-minute run, but other GPU use (the desktop) slows it. A ±10% node error and ±5% rate drift give **≈4.2–5.6 h**.

## Why the baseline was slow: profiling

* **The baseline is DRAM-latency bound, not compute bound.**
  * `prof/membench.py`: random 4-byte gathers from tables ≥ 64 MB run at 4.0–4.6 G/s on this card, ~30–35% of peak bandwidth. A 2 MB, L2-resident table gives ~30 G/s.
  * The baseline makes about 7 DRAM accesses per node: 4.06 table loads plus ~3 for its global-memory DFS stack. Every push→pop of the stack misses L2, because L2 turns over in ~25 µs.
  * Adding 4 or 8 dummy random loads per node drops it from 558 M/s to 376 or 294 M/s.
* **Free-table reuse.** 75% of `free[code]` lookups repeat the previous lookup for the same (tiling, tile) slot, because one cell changes per node. Misses per node: 0.742 with a 1-way cache, 0.529 with 2-way, 0.445 with 3-way.
* **Divergence.** The mean corridor (beam walk between decisions) is 3.86 steps per node, but the warp maximum averages 22.7, so SIMT efficiency in the baseline structure is ~17%.

## What changed, with measured effect

Rates are at threshold 472 on Astra's tables unless noted. Every kernel change below preserves the tree. `logs/sweep.txt` has the sweeps. Sweep rates come from 25-second runs, which read 3–6% above 3-minute averages: the 3-minute rate of the final kernel is 2.219 G/s on Astra's tables and 2.231 G/s in production.

| Step | Rate | Notes |
|---|---|---|
| baseline kernel under the v2 driver | 515–558 M/s | 558 with FASTCHILD=0 |
| **shared-memory stack window** (top WIN=4 frames per thread in smem, deeper frames spilled) | 1.20–1.28 G/s | ~0.19 global spills+reloads per node instead of ~3 accesses |
| **packed 7-word frames** (8 tile codes × 24 bit + meta; 8-word aligned in global) | | 3 blocks/SM instead of 2 at block 256 |
| **warp-synchronous loop with straggler threshold** (`kernel_v3.cu`) | 2.2 G/s | see below |
| **free-word register cache**, 2-way LRU per (tiling, tile) slot (FCACHE=2) | 2.29 G/s | FCACHE=0 gives 1.38 G/s; each cached word is the exact table word for the full 24-bit code |
| block 128, exactly one resident wave (6 blocks/SM × 38 SMs = 29,184 threads) | 2.36 G/s | block 256: 2.17–2.26 |
| production tables + SYM | 2.231 G/s (3 min), 0.64× nodes | same per-node rate as Astra's tables (2.219 G/s, 3 min) |

**The warp-synchronous loop.** Each iteration runs four phases in lockstep:
- **A (obtain):** pop a frame and take its next child, or steal a job.
- **B (corridor):** walk the beam to its next decision. The phase ends for the whole warp once ≤ THRESH=6 lanes are still walking. Those stragglers keep their position and continue in the next iteration's B, so a 20-step corridor no longer stalls 31 other lanes.
- **C (leaf):** score finished boards.
- **D (bound + push):** two tilings, ≤ 8 table words.

Warp profile (`prof/kernel_v3_prof.cu`): obtain 10%, corridor 33% (SIMT efficiency 47%), leaf 1%, bound+push 56%. `nvidia-smi dmon` shows SM ~98%, memory controller 34–37%, 188–190 W at 1950 MHz, at the board's power limit (`prof/dmon_v3.txt`).

**Tried and rejected (no gain or worse, all measured):**
- L2 eviction-policy or `.cg` / `L1::no_allocate` load hints (LDMODE 1–4).
- Taking child 0 directly without a pop (FASTCHILD=1). It breaks reconvergence: 882 vs 1203 M/s in v2.
- THRESH 0/4/12 (6–8 is best) and `__syncwarp` hints.
- Skipping tiling 1 when tiling 0 misses the cut by more than T1MAX. At n7/700, T1MAX=40 adds 0.27% nodes and T1MAX=0 adds 22.6%, for no speed gain.

### SYM: left-right symmetry of the middle-column root

For odd n, a frame with `h == 0` whose pending cell is on the middle column has an LR-symmetric partial board. No mirror has been hit, so the beam came straight down the middle column through empty cells. Reflecting left-right swaps `\` ↔ `/` and maps every completion to a completion with the same hit count. The `/` child's subtree is therefore the mirror image of the `\` child's, and SYM=1 skips it.

It saves 10.5–10.8% of nodes: 0.892 at 720/680/640 with Astra's tables and 0.895 at 640 with the new tables. `-D SYM=2` skips the `\` child instead and gives **exactly** the same counts (n5/120, n7/745, n7/720), which checks both the symmetry and the implementation. Skipped children are counted (`symskips`) and enter the identity check.

### Re-priced seams: tighter tables at zero per-node cost

Astra's Round-3 bound splits the board into four 3×4 rectangles plus the center and adds per-rectangle maxima. A beam crossing a seam is charged −p[i] at the right port of one rectangle and +p[i] at the matching bottom port of the next. The charges cancel for every completed crossing, so the bound is sound for **any** integer vector p. Astra hard-coded p = (3,2,2), in half-hit units since scale = 2.

`java/PricedTable2.java` is Astra's `Gale.Table` with the prices as parameters. At (3,2,2) it reproduces Astra's tables byte for byte, with SHA-256 equal to `proof_opus_gpu/tables_sha256.txt`. The plain table (center unknown) and the hollow table (center known empty) are separate files, so they can carry different prices.

Prices were scored by `java/PricedFrontier.java`, Astra's Frontier estimator on the dumped tables; it reproduces the reference 6.095065e13 exactly on Astra's tables. Results as a fraction of Astra's tree at 472 (`logs/price_frontier.txt`, `logs/price_scan.txt`):

| plain / hollow prices | est. nodes at 472 | note |
|---|---|---|
| 3,2,2 / 3,2,2 (Astra) | 1.000 | reference 6.095e13 |
| 3,1,3 / 3,1,3 | 0.806 | best single vector |
| 3,1,3 / 3,2,2 | 0.766–0.774 | |
| **3,1,3 / 4,2,2** | **0.713** | chosen. Plain neighbours 0.75–0.83; hollow neighbours 0.74–0.82 |
| direction-dependent charges (x ≠ y), 10 variants | 0.79–2.42 | all worse than x = y |
| center split cOut ≠ cIn (@0, @2) | 3.1–3.2 | much worse |
| different tables for the reflected tiling, 6 pairs | 0.736–0.846 | all worse than the same tables for both |
| non-local plain prices (2,1,2 / 2,0,2 / 4,2,4 / 6,2,6 …) | 1.14–3.57 | worse |

Exact GPU node counts confirm the reduction, as new/Astra at the same SYM: **0.498 at 680, 0.549 at 640, 0.594 at 600**. The estimator predicted 0.500 / 0.516 / 0.597 at those cutoffs and 0.713 at 472. The gain shrinks at lower thresholds, as the estimator says. Table size, layout and kernel are unchanged, so the cost per node is the same apart from tree-shape effects.

## Soundness argument and checks

1. **Kernel changes never change a decision.** The stack window, packed frames, straggler scheduling, job splitting and register cache only move exact data. The cache keys on the full 24-bit code plus the table selector and returns the exact table word. At a fixed threshold, every cut depends only on the node itself, so the explored tree is scheduling-independent. Checked: identical node, cut and leaf counts to the baseline (SYM=0, Astra's tables) on n4/49, n5/120 Hollow and Bolt, n6/233, n7/745, n7/680, n7/640 and **n7/600: 631,432,338,496 nodes, 202,767,666,172 cuts and 218,187,226,160 leaves, the same as the baseline's 22.4-minute run, in 262 s**.
2. **SYM** is the exact mirror symmetry above. SYM=1 and SYM=2 give equal counts.
3. **Re-priced tables.**
   * **Telescoping cancellation.** The proof holds for any integer charges with matched signs (`PricedTable2` header). The builder is Astra's code with only the constants replaced, and it is byte-identical at Astra's prices.
   * **Witness:** `Audit witness` walks the known 472 board along its DFS path. All 49 decision nodes have h + bound ≥ 472: minimum slack 58 on the new tables, 53 on Astra's. **The 472 board is never pruned.**
   * **Exhaustive audit:** `Audit random` takes 120,634 random deep states, enumerates each subtree exhaustively and compares bound with true max at **86.5 million nodes**. There are **0 violations** on both table sets. The minimum slack on the new tables is 0, so the bound is exactly tight somewhere and never below.
   * **n = 5 with 12 price vectors**, including direction-dependent ones: every one finds 120 when started at 119.
4. **Exactness.** n = 4, 5, 6 from init 0 end at 49 / 120 / 233 with independently re-simulated witnesses, and the n6/233 threshold proof completes. The 7×7 run starts at incumbent 472. Any better leaf raises the incumbent and is re-simulated independently before it is reported, so `done=true, best=472` means **A(7) = 472**.
5. **Checkpoint/resume.** This was tested twice, comparing final counts with the uninterrupted n7/640 run (59,546,907,317 nodes / 20,999,429,799 cuts / 18,698,508,412 leaves):
   * A three-segment run (`logs/resume_test_640.txt`) gives identical counts.
   * Force-killing python mid-run under `run_full_7x7_v2.ps1` (`logs/ps1_test*.txt`) triggers an automatic restart from the last checkpoint, again with identical counts.

   The checkpoint signature covers n, threshold, thread count, defines, roots, the kernel's SHA-256 and the tables (geo.txt hash including prices, plus file sizes). A mismatch refuses to resume. The checkpoint is written to a temp file and then renamed, with retries, because Windows can briefly lock the file.

## Files

* `bnb2.py`: driver.
  * NVRTC compile, exactly one resident wave, adaptive per-launch budget kept well below the WDDM TDR limit, job splitting.
  * Checkpoints, witness re-simulation, identity check, exit codes.
  * `--verify-tables` checks the tables against `tables_sha256.txt`.
* `cudart.py`: NVRTC + driver API via ctypes. Tensors come from torch; no nvcc is needed.
* `kernel_v3.cu`: production kernel.
* `tables/n7_313_422`: production tables, 1.7 GB, SHA-256 in `tables_sha256.txt`.
  * `tables/n7_322` is Astra's default rebuilt; it is identical to `../proof_opus_gpu/tables/n7`.
  * `tables/n5_*` are the n = 5 price-test tables.
* `java/`:
  * `PricedTable.java` and `TableDump2.java`: first, symmetric-price version.
  * `PricedTable2.java` and `TableDump3.java`: general version.
  * `PricedFrontier.java`, `Audit.java`.
* Scripts:
  * `verify_small.py`, `run_full_7x7_v2.ps1`.
  * `price_frontier3.py`: price scoring by estimator.
  * `price_scan.py`: price scoring by exact count at 680.
  * `sweep.py`: kernel-config rate sweeps.
* `prof/`: profiling kernels and scripts (membench, phase timers, cache and window simulations).
  * `kernel_v2_stale.cu` and `kernel_v3_hist.cu` use an older driver interface and are kept for reference only.
* `logs/`: every number above.

`../proof_opus_gpu`, `../proof_astra`, `../results`, `../data` and `../visualizer` were not modified. Astra's sources are compiled into `build/astra`, and the baseline tables are read in place.
