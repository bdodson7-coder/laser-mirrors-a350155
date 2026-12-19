# Round 4 | First crossing

**Keep Hollow for throughput.** Link proves 5 by 5 from zero in 373,599 nodes, 259.7 times fewer than the plain tree and 30.3% fewer than Bolt. The [five runs](round4-bench.txt) took 0.1196 s first and 0.0457 s median, excluding 0.0436 s setup. Bolt took 0.0539 s first and 0.0318 s median in [Round 3](ROUND3.md). The comparison includes JIT and machine load differences.

At cutoff 472 the [frontier sample](round4-estimate.txt) gives 53.54 trillion nodes with empirical SE 1.94 trillion (12 replicates, K=12,000). At [6.223 million nodes/s](round4-bench.txt) for one worker over five seconds, that implies 99.6 worker-days or 33.2 days with perfect three-worker scaling. Relative to Round 3 Hollow's 21.8 days this is 0.66x speed, despite a smaller estimated tree. The extra two sets of port tables cost 3.25 GiB at size 7. No three-worker run was performed.

## Why the bound holds

[Gale](Gale.java) optionally stores seven or fewer nine-bit lanes in a long. Each nonzero lane is a scaled score plus eight, with range checks. On a complete tile, send records the first segment from the pending source through a specific outgoing port, then unrestricted returns. Receive records the first segment from a specific incoming port including its seam charge, then unrestricted returns. Both omit segments that immediately leave the board. Each lane maximizes over exit and no-exit possibilities. Componentwise maxima over three assignments handle each unknown, including the omitted source digit. Omitting a known source during replay only relaxes the cap.

[Link](Link.java) pairs right port i with bottom port i of the clockwise neighbor in local tile order, and bottom with right of the preceding tile. Rotation and reflection preserve the indices. A center crossing instead selects the receiving tile by applying the current center transition in global coordinates, maximizing over all three possibilities if unknown. The center cannot send the ray back to its source tile. Thus the receiver is untouched when first entered. The remaining two tiles use unrestricted maxima. Seam charges cancel, and two center half-charges cover each center hit as in Hollow. Later crossings are relaxed. The sum may allow multiple exterior exits, so Link also retains Hollow's separate one-exit cap.

If the first or second segment immediately exits, the suffix has at most twice the enumerated single-segment maximum plus at most one center hit. Link takes the maximum with this fallback before intersecting with Hollow. A pending center uses Hollow alone.

[Audit](round4-audit.txt) checks both tilings against the actual remaining hits at every frame of every distinct top-entry path for sizes 3 and 4, and the 120, 233 and 472 witnesses. It tests lazy and replay states, leaving never-visited cells unknown on small path classes. The inherited minimum-over-completions slack columns refer to Gale. Link checks the path classes directly and does not enumerate all orientations of untouched digits separately. A checked size 5 DFS also verifies incremental tile codes.

Run [round4.ps1](round4.ps1) from this directory with audit first, then bench, estimate and ceiling separately. The launcher uses idle priority and affinity mask 20. [LinkSummit](LinkSummit.java) shares the two tables across two workers, retains Summit's job and ternary checks and rejects incomplete job coverage.

The [719 attempt](round4-ceiling.txt) timed out at 89.906 s including setup, with 880,669,591 nodes in completed worker jobs. The certified interval remains **472 <= A(7) <= 720**.
