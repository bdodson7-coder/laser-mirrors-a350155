# GPU branch-and-bound for A350155 on the RTX 3060 Ti

**Result.** A CUDA port of Astra's Round 3 *Hollow* search runs at **≈460–510 million nodes/s on 7×7**. On the same machine a single Java Hollow thread does 10.35 M/s, so the GPU is **≈45× one CPU thread**. It reproduces the CPU search tree *node for node* on n = 4, 5, 6 and 7. It proves n = 6 (233) in **8.7 s** and certifies a new 7×7 ceiling, **A(7) ≤ 600**, in 22 minutes. A complete exact 7×7 run (threshold 472) projects to **≈33–38 hours** on this GPU, compared with ≈11 days on 6 ideally scaled CPU cores. **7×7 is feasible on this card.**

Everything is in this folder. `proof_astra/` was only read.

## Toolchain

There is no `nvcc`, CuPy, Numba or Triton in the venv. Torch 2.11+cu128 ships `nvrtc64_120_0.dll`, and the driver provides `nvcuda.dll`. `gpu_bnb.py` compiles `kernel.cu` with NVRTC for `sm_86`, gets a CUBIN, and launches it through the CUDA driver API with ctypes. Buffers are torch tensors. Nothing was installed.

## Design

* **Bound tables.** Astra's own `Gale.Table` builder, compiled from `proof_astra` sources into `build/astra`, dumps the plain and empty-center ("hollow") tables. `java/TableDump.java` writes them to `tables/nN/`. The 7×7 set is 2 × (64 MiB `free` + 768 MiB `any`) = **1,664 MiB** in VRAM. SHA-256 sums are in `tables_sha256.txt`. Astra edited `Gale.java` during this session (a new `link` flag). Re-dumping with the edited builder gave byte-identical tables for every n.
* **Kernel.** One thread runs one persistent iterative DFS. The state is the 8 packed tile codes (two tilings × four 3×4 tiles), the center value, and the cell, port and hit count. Those codes *are* the grid, so a corridor step is register-only, and a flip XORs two codes. A decision pushes a 48-byte snapshot frame, and children are generated on pop in Bolt's order (`\`, `/`, empty), with no undo walk. The bound is a line-by-line port of `Bolt.fast` with `Hollow.use`: exact pending-ray `any` slot for the active tile, `free` for the other three, the center correction, the direct-exit cap, tiling 0, then tiling 1 only if tiling 0 did not cut. The four lookups of a tiling are issued together.
* **Load balancing.** A device job queue starts with only the 4 root entries. When threads would go idle, a `split` kernel makes each busy thread donate the untaken children of its *shallowest* open frame. It goes from 4 roots to 131,072 busy threads in about 10 launches, and the tail drains the same way. Launches are kept near 150 ms by an adaptive node budget, well under the WDDM 2 s watchdog.
* **Incumbent.** A shared `atomicMax` value, only ever stale-low, so it can only prune less. Each thread records its best exit state. The host reverse-simulates the board from it and re-checks it with an independent complex-coordinate walk (the convention of `check_witness.py`).
* **Checkpoint/resume.** Stacks, job queue, counters and incumbent are saved periodically, on Ctrl+C and on exit. The kernel source hash and configuration are stored with them, and a mismatch refuses to resume. Interrupting n = 6 twice and resuming gave exactly the uninterrupted counts.
* **CPU use.** The host thread sleep-polls a CUDA event instead of spinning, so it is almost idle.

## Soundness evidence: identical search trees

With a fixed threshold the pruned tree is deterministic. So for each run below, the GPU must reproduce Java's node, cut and leaf counts exactly. A single wrong cut, missed cut or lost subtree would change them. Java numbers come from Astra's unmodified `Bolt`/`Hollow` classes, run on 1 idle thread.

| n | Bound | Threshold | Nodes | Cuts | Leaves | Java 1 thread | GPU | Match |
|---|---|---:|---:|---:|---:|---:|---:|---|
| 4 | Bolt | 49 | 7,340 | 1,072 | 3,822 | <0.001 s | 0.08 s | exact |
| 5 | Bolt | 120 | 461,034 | 108,592 | 198,765 | 0.026 s | 0.08 s | exact |
| 5 | Hollow | 120 | 329,967 | 76,096 | 143,883 | 0.021 s | 0.08 s | exact |
| 6 | Bolt | 233 | 5,734,084,167 | 1,241,719,537 | 2,581,003,242 | 347.9 s | **8.67 s** | exact |
| 7 | Bolt | 745 | 1,243,075,972 | 501,619,856 | 327,097,460 | 111.7 s | **3.08 s** | exact |
| 7 | Hollow | 745 | 874,209,760 | 352,381,372 | 230,425,136 | 84.8 s | **2.72 s** | exact |

Every completed GPU run also passes the ternary identity nodes = 3·(nodes − cuts − leaves) + roots. Logs: `logs/cpu_ref_*.txt`, `logs/gpu_*.txt`.

The GPU inherits the *mathematical* soundness of the bound from Astra's WIND.md and ROUND3.md arguments and audits. What these runs establish is that the GPU evaluates exactly the same bound and explores exactly the same tree.

### Exact optima from scratch (initial incumbent 0)

| n | Result | Nodes | GPU wall | Witness (independently re-walked) |
|---|---:|---:|---:|---|
| 4 | **49** | 13,130 | 0.04 s | 49 hits |
| 5 | **120** | 1,455,639 | 0.09 s | 120 hits |
| 6 | **233** | 12,990,627,192 | **18.9 s** (689 M/s) | 233 hits |

From zero, the GPU expands more nodes than a CPU run (13.0 B against 5.9 B for Astra's Six). 131k threads search before the incumbent climbs. With the known witness as a threshold it is 5.73 B nodes in 8.7 s.

## New certified 7×7 ceilings (Hollow, all entries, no symmetry assumed)

Each run is complete with no leaf above the threshold, so **A(7) ≤ threshold**.

| Ceiling | Nodes (exact) | GPU wall | Rate | Frontier estimate (12 reps), error vs exact |
|---:|---:|---:|---:|---:|
| 745 | 874,209,760 | 2.7 s | 321 M/s | — |
| 720 | 3,089,078,872 | 6.5 s | 477 M/s | — |
| 700 | 8,189,931,199 | 16.1 s | 509 M/s | 8.26e9 ± 0.27e9 (+0.8%) |
| 680 | 20,884,008,241 | 40.9 s | 511 M/s | — |
| 660 | 51,167,658,922 | 101.0 s | 507 M/s | 5.04e10 ± 0.18e10 (−1.5%) |
| 640 | 121,552,056,757 | 251.4 s | 483 M/s | 1.26e11 ± 0.04e11 (+4.0%) |
| **600** | **631,432,338,496** | **1,342 s (22.4 min)** | 471 M/s | 6.22e11 ± 0.24e11 (−1.5%) |

**Certified: 472 ≤ A(7) ≤ 600**, down from Astra's 720.

## 7×7 throughput and projection

| Measurement | Value |
|---|---|
| GPU, threshold 472, 5 min (`logs/gpu_n7_472_300s.txt`) | 1.391e11 nodes in 301 s = **461.6 M nodes/s** |
| GPU, full-tree averages over completed 680/660/640 runs | 483–511 M nodes/s |
| Java Hollow, 1 thread, threshold 472, 30 s (`logs/cpu_hollow7_472_30s.txt`) | 10.35 M nodes/s |
| Speedup | **≈45× one thread**, ≈15× three ideal threads, ≈7.5× six ideal cores |
| VRAM | 2.24 GiB peak (1.66 GiB tables, 0.31 GiB stacks at 131,072 threads) |
| GPU load | SM ≈99%, memory controller ≈30%, ≈157 W, 61 °C |

The kernel is limited by latency and divergence, not by bandwidth. Experiments that did not help, all kept as flags: issuing both tilings' 8 lookups at once (−6%), taking the first child straight from registers (±noise), and a per-thread register cache of free-table values (−5%, costs occupancy). Thread counts from 65k to 262k and block sizes of 128 and 256 are within ±5%. Below 64k threads it is about 15% slower. Other agents shared the machine during these runs, and a second Python process was also a GPU client during the 600 run. That accounts for some of the spread between 437 and 511 M/s.

**Projection for the exact 7×7 proof (threshold 472).** Astra's Frontier estimator, rerun here with the same seed, gives 6.095e13 ± 0.27e13 Hollow nodes. Its estimates matched the exact GPU counts to within 4% at cutoffs 700, 660, 640 and 600 (`logs/frontier_calibration.txt`). Dividing by 460–510 M/s gives **33–38 hours on the 3060 Ti**. The same tree at the measured 10.35 M/s would take 68 days on 1 CPU thread, 23 days on 3, or 11 days on 6 ideally scaled cores. Intermediate milestones from the same estimator are ≤600 at 6.2e11 nodes (≈21 min), ≤550 at 4.0e12 (≈2.3 h) and ≤500 at 2.6e13 (≈15 h).

Caveats. The estimator is a sampler, so a heavy tail deeper in the tree could make the real count larger; the calibration covers 700 to 600, not 472. The rate is measured, but the 3060 Ti also drives the desktop, so the UI will be sluggish during a run, and other GPU use slows it. Starting from 472 does not risk missing a better board. A leaf above 472 raises the incumbent and is reported as a verified witness, so the final `best` is A(7) exactly.

## Reproduce

```powershell
cd proof_opus_gpu
$A='..\proof_astra'
javac -nowarn -d build\astra $A\Flow.java $A\Gale.java $A\Bolt.java $A\Hollow.java
javac -cp build\astra -d build\dump java\TableDump.java
4,5,6,7 | % { java -Xmx4g -XX:+UseSerialGC -cp "build\astra;build\dump" TableDump $_ tables\n$_ }
$py='..\.venv\Scripts\python.exe'
& $py gpu_bnb.py 5 --init 120              # tree identical to Java Hollow 5 0,120
& $py gpu_bnb.py 6 --init 233              # A(6) <= 233 in ~9 s, tree identical to Java Bolt 6 0,233
& $py gpu_bnb.py 6 --init 0                # A(6) = 233 from scratch in ~19 s
& $py gpu_bnb.py 7 --init 745 --no-hollow  # tree identical to Java Bolt 7 0,745
& $py gpu_bnb.py 7 --init 640              # certifies A(7) <= 640 in ~4 min
.\run_full_7x7.ps1                         # full exact run, resumable (~1.5 days)
```

Java references: `java -cp build\astra Bolt 6 0,233`, `java -cp build\astra Hollow 7 0,745` (arguments: seconds, threshold). The estimator at any cutoff is `java -cp "build\astra;build\dump" FrontierAt 7 12000 12 hollow 660`, after also compiling `Frontier.java` and `Link.java` from `proof_astra`.

## Files

`kernel.cu` (CUDA search and split kernels) · `gpu_bnb.py` (NVRTC/driver host, scheduler, checkpointing, witness check) · `java/TableDump.java` · `java/FrontierAt.java` · `run_full_7x7.ps1` · `tables/` (dumped tables, 1.7 GB for n = 7) · `logs/` · `ckpt/` (`n7_472.pt` holds the first 1.483e11 nodes, about 0.24%, of the full run; `run_full_7x7.ps1` resumes from it, and resuming was tested).
