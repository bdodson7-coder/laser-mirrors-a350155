# Red-team audit: OEIS A350155 claims (Opus #7)

Audit date: 2026-12-17. This was a read-only review of `proof_astra\`, plus light Python checks. No heavy runs, and none of the protected files were modified.
The verifier and its outputs are in `audit_opus7\`:

- `verify_a350155.py`: a from-scratch simulator.
- `audit_logs_and_small_n.py`: log arithmetic, board replays, and exhaustive n = 2..4 by entry column.
- `*_output.txt`: the outputs of both scripts.

## Verdicts

| Claim | Verdict | One-line reason |
|---|---|---|
| **7x7 board scores 472** | **PASS** | An independent simulator gives exactly 472 hits. It is calibrated on all OEIS example boards (18, 49, 120, 233, 428, 810). |
| **a(6) = 233** | **PASS, but not new** | The proof is sound and its sources match the recorded hashes. However, OEIS **already lists a(6) = 233** (confirmed by Butin in Jan 2022), so this is an independent re-confirmation, not a discovery. |
| **a(7) <= 720** | **CONDITIONAL PASS** | The math and logs check out. However, `Gale.java` on disk is **not** the file that produced `summit720.txt` (hash mismatch, see section 3). Rerun before submitting. |

Status after this audit: **472 <= a(7) <= 720.** The exact value of a(7) is still unknown.

---

## 1. The 7x7 = 472 board: PASS

```
V
\.\/\.\
//\\\\\
.//\\\.
/\./.\/
.//\//.
\\\////
\.\//./
```

The rule implemented is the one OEIS gives. The beam enters at the top of column 0 moving down. Each mirror deflects it by 90 degrees according to its current orientation, then flips (`/` <-> `\`). Empty cells (`.`) pass the beam straight through. The score counts mirror hits until the beam leaves the grid.

| Check | Result |
|---|---|
| Mirror hits | **472** |
| Cell visits (including empties) | 543 |
| Exit | Leaves through the **bottom of column 0**, moving down |
| Mirrors / empties | 39 / 10. All 39 mirrors are hit at least once. |
| Parity (vertical entry: odd hits <=> horizontal exit) | Consistent (even hits, vertical exit) |
| Time reversal (reverse beam from exit on final board) | 472 hits, returns to the entry and restores the original board exactly |
| Same board, other 27 entry ports | Best is 18. The 472 depends on the column 0 entry. |
| Calibration on OEIS boards (same character convention) | n = 3..6 give 18, 49, 120, 233; OEIS 7x7 gives 428; OEIS 8x8 gives 810. All exact. |

The calibration row rules out a convention error, such as a misread mirror or entry. The 472 matches Astra's Java (`Witness`), Astra's Python (`check_witness.py`), and the project's reference simulator.

Prior record: **428** (Kamenetsky & Butin, OEIS link "Improved patterns"; pattern formula 7*2^(n-1) - 2n - 6). 472 beats it by 44 hits (+10.3%).

---

## 2. Critical check (a): are all entry positions covered?

**Yes, both proofs cover every entry position on all 4 sides.**

- **Code:** `Summit.main` searches top entries in columns 0, 1, 2 and 3 for n = 7. `summit720.txt` prints `col=0..3`, each with its own ternary-tree identity. `Six.main` searches columns 0, 1 and 2 for n = 6 (`six-proof.txt`: "entry columns 0,1,2").
- **Why that is all of them:** Every one of the 4n boundary ports maps to a top port in the left half (middle column included) under a rotation or left-right reflection. The set of all boards is closed under these symmetries, provided mirror labels swap under odd rotations and under reflection. Both the search and the tile encoding do this (`mirror[j] = (k&1)^(j/4)`). The board itself is never assumed to be symmetric.
- **What OEIS says:** The definition never says where the laser enters. Every example board in all three OEIS files has the `V` above **column 0**, so the de facto convention is a fixed top-left entry going down.
- **Why it matters, and why it doesn't here:** Entry position can change the maximum. My exhaustive check on n = 3 gives column maxima [18, **14**, 18]. For these claims, though, both readings agree:
  - 472 is reached with column 0 entry, so it is valid under either reading.
  - 233 is the maximum over all entries and is reached at column 0 (logged `col=0 newBest=233`), so it is valid under either reading.
  - 720 bounds every entry, so it also bounds column 0 entry.

**Say on camera:** "The laser enters at the top of the leftmost column, as in every OEIS example." The upper bound actually covers any entry point.

---

## 3. Red team: a(6) = 233 and a(7) <= 720

### 3a. Provenance (the one finding that must be fixed)

`round3-sha256.txt` was written at 21:13:04 with the certificates. Today's file hashes compare as follows:

| File | Matches recorded hash? |
|---|---|
| Flow.java, Jet.java, Six.java, Bolt.java, Summit.java | yes |
| six-proof.txt, summit720.txt, round3-audit.txt, board7.txt | yes |
| **Gale.java** | **NO.** Recorded `B0D453B7...`, current `925D31F5...`, modified at 21:24:40, 11 minutes after the 720 run. |

The Round 4 "Link" work added optional `send`/`receive` port lanes to `Gale.Table`. `Summit` builds `new Table(7)`, which sets `link=false`. Read line by line, every added statement is either guarded by `link` or `send != null`, or is a static helper that is never called. So the functional path used by Summit *looks* unchanged. However, the original file is gone: `search_opus_astar/astra/Gale.java` is a later copy of the new version, and my reconstructions did not reproduce the recorded hash. **As archived, the 720 certificate cannot be reproduced from source byte for byte.**

**Fix (about 3 minutes, 2 threads, about 1 GiB heap):** From the current sources, run `.\round3.ps1 seven` (or `java Summit 720 2` with the launcher's memory flags). Confirm `done=true proved=true upper=720` and the same 4,405,703,530 nodes. Then write a new SHA-256 manifest of every `.java` file plus the new log. Until then, call 720 "proved, re-verification pending".

### 3b. Mathematical soundness of what I read (Gale, Bolt, Summit, Jet, Six, Flow)

No soundness bug was found. The items I checked are below.

- **Physics encoding.** `d` is the entry port (U, R, D, L). The update is `\`: d^1, `/`: d^3, empty: d^2. A flip toggles 2<->3, and the hit counter increments only on mirrors. I checked this against the geometry. It agrees with my simulator.
- **Tile geometry (n = 7).** Four 3x4 pinwheel tiles cover 48 cells, with only the center left out. Their exterior sides cover all 28 boundary ports. A's right port i meets B's local bottom port i, and D's right port i meets A's bottom port i. I checked both by explicit coordinate rotation. The reflected tiling preserves this pairing because it is an isometry.
- **Seam prices.** Right ports are charged -(3,2,2) and bottom ports +(3,2,2), on both leaving and entering. Each crossing is seen once by each of two tiles, so it nets zero in both directions. `price = 3` only when `h==3 && i==0`. `ports[2h]` is exactly the center-facing port: bottom of column 3, local index 6.
- **Center.** Each center-facing port earns +1 per crossing, which is 2 per center visit and pays for at most one hit at scale 2. A ray pending at the center gets +1 for its arrival, whose crossing lies outside the suffix. An empty center is charged as if it held a mirror, which only overcounts. `Summit` does not use `Hollow`.
- **Pending ray.** The first segment starts at (cell, entry port) with no fee, which is correct because the arrival crossing belongs to the past. If the first segment leaves the board directly, it is dropped from the table and covered by the global cap `direct = 36` via `max(direct, sum)`. That cap is enumerated over all complete tile states and ports.
- **Unknown cells.** `slot()` deletes the pending cell's two bits correctly; I checked the mask arithmetic. Partial states take the componentwise max over the three values. This is a relaxation, so it is sound.
- **Free-return relaxation.** Each tile may stop at any time, and its exit lane is reachable only through an exterior side. Exactly one exit tile is chosen. The real trajectory restricted to each tile is one of the local sequences the table maximizes over, so the sum is at least 2 x (true remaining hits). `floor(sum/2)` is valid.
- **Well-foundedness.** The `solve()` sentinel throws on any recursive cycle, and the table build completed. Packing overflow and underflow are asserted (largest lane 468 + BASE).
- **Search completeness.** Every unknown cell branches three ways, and a cut happens only if `hits + cap <= 720`. The top 8 levels are unpruned, and a terminal there above 720 throws an error. Each worker uses a fixed threshold, with no shared incumbent, and any terminal above 720 aborts the proof.
- **Size 6 (Jet/Six).** Four 3x3 squares with no seam prices and no center. The direct exit stays inside the active tile's exit lane, so no fallback is needed. The incumbent is `volatile` and only increases, so a stale read only causes extra work. Search starts from 0, and the supplied 233 is never used as the starting score.

**Residual (non-bug) risk.** This is a computer-assisted proof. The table code is generic in tile size. It is audited exhaustively on n = 3 (the same odd-board code path) and n = 4, and checked at every step of the 120, 233 and 472 paths. A checked n = 5 DFS also compares incremental codes against fresh encodings. The price value 3 occurs only on n = 7, but any matching opposite prices are sound, so this is low risk.

### 3c. Independent spot checks of the certificates

| Log | Check | Result |
|---|---|---|
| six-proof.txt | Ternary identity per column | PASS (3/3) |
| | Node sum = 5,928,953,856 | PASS |
| | Jobs 1203 + 1731 + 2055 = 4,989 | PASS |
| | Logged 233 board replayed in **my** simulator | 233 hits, 259 visits, exits left of row 0. Identical to six-replay.txt. It is a different board from the OEIS a(6) example (multiple optima). |
| summit720.txt | Ternary identity per column (cols 0..3) | PASS (4/4) |
| | Node sum = 4,405,703,530 | PASS |
| | Jobs 1245 + 1884 + 2331 + 2514 = 7,974 | PASS |
| | `done=true proved=true upper=720` | Present (but see 3a) |

Note: these counts show the search finished. They do not show that each cut was valid. Validity rests on the code review in 3b.

---

## 4. Must-say caveats for camera and for OEIS

1. **472 is a new lower bound, not a(7).** Say "472 <= a(7) <= 720". Do not put 472 in the DATA line.
2. **a(6) = 233 was already known** (Kamenetsky & Mathias; confirmed by Butin, Jan 2022). Present it as "we independently re-proved it with a new method, in under 3 minutes", never as a new value.
3. **The 720 bound is computer-assisted.** Cite the code and logs. Rerun it per section 3a before submitting.
4. **Entry convention.** The laser enters at the top of column 0 (the OEIS convention). The bound holds for any entry.
5. **Literature.** The newest OEIS material lists 428 for 7x7, and the entry was last edited Oct 2022. I could **not** read the original Puzzling StackExchange thread (the fetch was blocked), or the Topcoder MM132 pages. Ben should check both by hand for a later 7x7 record. Unpublished results cannot be ruled out, so say "beats the best published value in OEIS".
6. **AI involvement.** Write the OEIS text in your own words, and be ready to explain the method to an editor. Check OEIS's current guidance on AI-assisted contributions before submitting.

---

## 5. OEIS submission draft (edit the name and date; upload the file as a b-/a-file link)

**COMMENTS**
```
472 <= a(7) <= 720. The lower bound is attained by the board in the Example section (the laser enters at the top of the first column, as in the other examples). The upper bound holds for every placement of reflectors and every entry position on the boundary; it was established by an exhaustive branch-and-bound search in which the remaining hits are bounded by splitting the grid into four 3 X 4 rectangles around the central cell and tabulating, for every state of each rectangle, the maximum number of hits it can contribute. See the link for the board, programs and logs. - _<Your Name>_, Dec 17 2026
```

**EXAMPLE**
```
For n = 7, the laser makes 472 hits with the following arrangement (V marks the entry point):
V
\.\/\.\
//\\\\\
.//\\\.
/\./.\/
.//\//.
\\\////
\.\//./
The laser leaves through the bottom of the first column.
```

**LINKS**
```
<Your Name>, <a href="/A350155/a350155_6.txt">A 7 X 7 arrangement with 472 hits and a proof that a(7) <= 720</a>
```

**Optional EXTENSIONS line**
```
a(6) = 233 independently confirmed by exhaustive search over all entry positions by _<Your Name>_, Dec 17 2026
```

---

## 6. Action checklist before submitting

- [ ] Rerun the Summit 720 proof from the current sources. Archive the log and a fresh SHA-256 manifest (section 3a).
- [ ] Publish the sources and logs somewhere stable, for example a public repo, and point the OEIS link file at them.
- [ ] Use "472 <= a(7) <= 720" everywhere. Never say "a(7) = 472".
- [ ] Credit a(6) = 233 to Kamenetsky, Mathias and Butin, and present ours as a re-confirmation.
- [ ] Check the Puzzling SE thread (question 112845) and Topcoder MM132 by hand for any 7x7 result above 428.
