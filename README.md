# Laser and flipping mirrors | OEIS A350155

How many times can a laser bounce before it escapes a 7 x 7 grid? Each square holds a slash mirror, a backslash mirror or nothing. Every mirror turns 90 degrees immediately after a hit.

This is the code behind **I Pushed My RTX 3060 Ti to Its Limit for a Math Puzzle**. The results below spoil the ending.

## Try it yourself

- **Play** by downloading [the standalone game](game/index.html) and opening it in a browser. The game lets you experiment with different entry points.
- **Replay the winning board** from the repository root with Python 3. No GPU or extra packages are needed.

```sh
python verify.py
```

The replay checks [the board](records/board_7x7_472_raw.txt) and the last line of the [GPU log](proof_opus_gpu_v2/logs/n7_472_full_v2.txt). It establishes that 472 hits are possible. Ruling out 473 depends on the separate [CUDA search and its pruning rules](proof_opus_gpu_v2/README.md).

## Where the 40 trillion steps went

The [2022 patterns by Dmitry Kamenetsky and Benjamin Butin](https://oeis.org/A350155/a350155_5.txt) include a 428-hit board for [A350155](https://oeis.org/A350155). Searching a family of symmetric paths found a board with 44 more hits. The full search then started with 472 as the score to beat. It visited **40,834,053,437,991 search nodes** in **4 h 58 min** on an RTX 3060 Ti with a Ryzen 5 3600. A node can represent a partial board.

I used Claude, GPT and Gemini through T3 Code for programming and mathematical work. This release includes experimental approaches and historical audits. The computational result has not been independently certified.

## Results

| n | Value | Status |
|---|---|---|
| 1-6 | 1, 6, 18, 49, 120, 233 | Already in OEIS. `a(6) = 233` independently re-proved here (Java, C++, CUDA agree node-for-node). |
| 7 | **472** | Found by an exhaustive up-down-palindrome search. Exact optimum shown by a full GPU branch-and-bound run: 40.83 trillion nodes, 4 h 58 m, `done: true`, `best: 472`. The 2022 example scores 428. |

The 472 board (beam enters the top of column 0, moving down):

```
\.\/\.\
//\\\\\
.//\\\.
/\./.\/
.//\//.
\\\////
\.\//./
```

### Universal growth bound (all n)

`a(n) <= C * beta^n` with `beta` about **2.3126** (`theory_astra_v4/`), against the known lower bound of about `2^n`. Earlier, weaker steps: 3.0 (1x1 cells), 2.81 (2x2 blocks), 2.70 (3x3 blocks), 2.3463 (overlapping synchronized 3x3 windows).

### What is NOT claimed

- Nothing here has been checked by an outside expert, and nothing is submitted to OEIS yet.
- The mid-run audit of the GPU prover (`proof_astra/V2_PROOF_AUDIT.md`) was written before the run finished. It certifies the method, not the finished run.
- The 2022 infinite family (`7*2^(n-1)-2n-6` odd, `13*2^(n-2)-2n-6` even) was not beaten for any size other than 7x7. `family_opus/` and `family_astra/` document why it is hard to beat.
- This run covers size 7 only. It does not establish optimal scores for larger boards.

## Layout

| Folder | What it is |
|---|---|
| `LaserSearch.java`, `BeamOrderSolver.java`, ... | Plain search, beam-order NRPA, reset-cycle searches |
| `records/` | Record boards and the palindrome searches that found 472 |
| `proof_astra/` | Flow / Wind / Hollow upper-bound engines (Java) and audits |
| `proof_opus_gpu_v2/` | CUDA branch-and-bound prover and the full 7x7 log (`logs/n7_472_full_v2.txt`) |
| `proof_opus_turbo/` | Independent C++ port of the bound engine |
| `theory_opus/`, `theory_astra*/` | Universal growth-rate theorems with exact-arithmetic verifiers |
| `family_*`, `bowtie_astra/`, `counter_astra/` | Infinite-family attempts and obstruction results |
| `search_opus_*` | Near-symmetric and best-first hunts for boards above 472 |
| `nn/`, `visualizer/` | Neural-net experiments and the live dashboard |
| `audit_opus7/`, `REPORT_AUDIT_OPUS.md` | Independent re-simulation and red-team audit |
Large files (bound tables, checkpoints, model weights, virtualenv) are not in git. Table builders regenerate them; see each folder's README.

## Reproducing the 7x7 proof

1. On Windows, create a Python environment at `.venv` with NumPy and CUDA-enabled PyTorch. Install a JDK. Build the tables as described in `proof_opus_gpu_v2/README.md`.
2. Run `proof_opus_gpu_v2/run_full_7x7_v2.ps1` (needs an NVIDIA GPU, about 5 hours on an RTX 3060 Ti; resumable).
3. Success is the last log line reading `done: true, best: 472`.
