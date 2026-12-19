# A350155 — a limit of the two-way reset ring

No strict improvement was found. This note proves an obstruction for one class of constructions. It does not bound arbitrary boards, including the 472-hit board.

## Ring identity

A core has two top ports, left to right, and two bottom ports, left to right. Their columns need not agree between rows. Call the initial state I and the post-traversal state J. Require three transfers, counting only mirror hits.

* P goes from top left to bottom right and takes I to J.
* R goes from bottom left to top right and takes J to I.
* S goes from top right to bottom left and takes J to I.

Add one row and column on each side. Label the four mirrors in the new top row A B C D and those in the bottom row E F G H, left to right. A,D,E,H are corners. The two interior mirrors of each row align with the two ports on that side. All other new cells are empty. Use backslashes at A through F and slashes at G and H.

Enter A from above. Reflecting first and flipping afterward gives this ordered list of ring mirrors and core transfers.

    A B  P  G F  R  C B  P  G H D C  S  F E A B  P  G F  R  C B  P  G H

The beam exits downward. Only C,D,E,F have flipped an odd number of times and the core is in J. From this state the two reset traces are E F R C D and D C S F E. Both restore every mirror. Thus the new outer corner ports satisfy the same conditions, with

    P' = 4P + 2R + S + 20
    R' = R + 4
    S' = S + 4.

In particular W = 3P + 2R + S + 24 satisfies W' = 4W. After k rings,

    P_k = P + (4^k - 1) W / 3 - 4k.

This follows by summing P_(j+1) - P_j = W_j - 4. A seed beats the reference eventually if its W is greater, or if W ties and its P is greater. This ring alone cannot raise the exponential base above 2.

## Reference seeds and verification

In family.py the 3 and 4 seeds have signatures (16,4,4) and (38,6,6). These finite identities can be checked by firing once and trying both resets on separate copies of the resulting state. Their W values are 84 and 156. Substituting k = (n - seed size)/2 proves the supplied reference formulas for every n >= 3.

    odd     7 * 2^(n-1) - 2n - 6
    even   13 * 2^(n-2) - 2n - 6

The direct simulator walks every cell without using the recurrence. Run python -B family.py --through 20 to reproduce verification.txt, or python -B family.py --board 9 to print a board. At 13 and 14 the formulas and simulation give 28640 and 53214.

## Exhaustive obstruction for small cores

Allow an arbitrary m by m board and arbitrary ordered port pairs. Require only the seven indicated core transfers P R P S P R P with the specified endpoints. The intermediate states may vary. Let X be their total and let Y,Z be the inner hit counts of the two possible final resets. For indefinite wrapping require each final reset to restore the initial board. The resulting seed of size m+2 then has P = X+20, R = Y+4, S = Z+4 and W = 3X+2Y+Z+96.

RingAudit.java finds the following separate maxima. The X column does not require either final reset. The weighted column requires both.

| m | max X | max 3X+2Y+Z | max seed P | max seed W |
|---|------:|------------:|-----------:|-----------:|
| 3 | 76 | 240 | 96 | 336 |
| 4 | 170 | 528 | 190 | 624 |
| 5 | 408 | 1248 | 428 | 1344 |

Each row matches the reference for both P and W. Since the coefficient of W in P_k is nonnegative, no seed in this class improves the reference after any number of standard wraps.

The enumeration tries every possible first top column and fixes the right bottom port from the actual first exit. It tries every bottom column to its left and fixes the right top port from the second exit. All remaining endpoints are checked. At first contact with an unknown cell it branches into empty, backslash and slash. Unvisited cells cannot affect that trace. Recursive unwinding restores every assignment and flip. A bit per cell tracks parity. After seven transfers it tries R, requires zero parity, repeats the seven transfers from the restored board, then tries S and again requires zero parity. This tests both resets on the same board. A boundary-launched path terminates because a state has a unique predecessor by undoing its last step and flip, so it cannot enter a cycle from outside.

Reproduce with javac RingAudit.java and java -XX:ActiveProcessorCount=1 -XX:+UseSerialGC RingAudit. See audit.txt for witnesses, where B means backslash and S means slash. The exploratory directory contains scratch searches, some interrupted. They play no part in the exhaustion claim. The next unexcluded cases include larger cores, different transfer orders, and rings that route through the side edges.
