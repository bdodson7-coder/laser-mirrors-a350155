You are a research mathematician with a code tool. Work on an open problem about a laser and flipping mirrors (OEIS A350155). Use code to test every claim. Write plain text math, no LaTeX.

THE PUZZLE
An n by n grid. Each cell is empty (.), a backslash mirror (B) or a slash mirror (S). A laser enters the top-left cell from above, moving down. When it hits a mirror it turns using the mirror's current tilt, and then that mirror flips to the other tilt. Empty cells do nothing. The laser always escapes eventually. a(n) is the largest possible number of mirror hits.

def hits(rows):
    n=len(rows); g=[list(r) for r in rows]
    r,c,dr,dc=-1,0,1,0; h=0
    while True:
        r+=dr; c+=dc
        if not(0<=r<n and 0<=c<n): return h
        if g[r][c]=='B': dr,dc=dc,dr; g[r][c]='S'; h+=1
        elif g[r][c]=='S': dr,dc=-dc,-dr; g[r][c]='B'; h+=1

Test your copy first. This 7x7 board must give 472:
["B.BSB.B","SSBBBBB",".SSBBB.","SB.S.BS",".SSBSS.","BBBSSSS","B.BSS.S"]
Brute force must give a(2)=6 and a(3)=18.

THE QUESTION
Find the growth rate r = limsup of a(n)^(1/n). It is known that 2 <= r <= 2.3126. Either prove r = 2 for every board, or give an explicit family of boards that grows faster than 2^n. Small improvements to 2.3126 are not useful.

WHAT IS KNOWN (do not redo this)
1. Lower bound 2. Start from ["BBB","S.B","BBS"] or ["BBBB","S..B",".BB.","BBSS"]. Wrap a board of size n-2 in a one-cell border with mirrors only on the top row and bottom row, in columns 0, 1, n-2, n-1. The top ones are B B B B and the bottom ones are B B S S. Scores for n = 3 to 10: 16, 38, 96, 190, 428, 810, 1768, 3302. Each step of 2 in n multiplies the score by about 4.
2. Single-cell inequality. For any mirror let x = total crossings of its up and left sides, counted in both directions. Then visits <= 2x+1, and crossings of its right and down sides <= 3x+2. Sweeping this from the corners gives only r <= 3.
3. Narrow band. If all mirrors are within one cell of the two diagonals, the rate is at most 2, even with o(n) exceptional rows and columns. The proof cuts each corner into groups of up to four diagonal layers and uses a potential function on the mirror states, checked by computer: crossings out <= 4^k times crossings in, plus a constant.
4. Local consistency is not enough. Relaxations that only ask for matching ordered visit lists on cells and edges still allow rate 3, even if all short loops (length o(n)) are forbidden, and even with consistency on every tree-shaped region. Any proof must use real time order or actual mirror states over larger regions.
5. Two cells from the diagonal. With simple crossing counts, no grouping into 1 to 4 layers gives factor 4 per layer. Those local counterexamples did not join up into real boards.
6. Filled width-two band, COMPUTER-CHECKED by two separately written programs. For the fully filled band |i-j| <= 2, five-layer groups do work with factor exactly 4^5 = 1024, if a crossing at offset 0 from the corner has weight 8 and one at offset 1 has weight 5. All 300,590,784 transitions pass, with potential at most 14634. Empty cells inside the band are not covered. With every diagonal cell (i,i) empty, a six-layer group has a local cycle turning crossings (0,1) into (1860,5448), which breaks 4^6 for these weights. No real board is known that does this. Someone else is working on that case.

YOUR JOB
Work on what comes after item 6: an argument for every band width, and then for all boards.
A. Explain why weights like 8 and 5 could work. Look for a formula for the weights at width w, and for how many layers a group needs. Test width 3 by computer if it fits.
B. Look for one potential function, invariant or time-order argument that gives a factor of 4 per layer for any width, with constants that do not ruin the n-th root. Keep in mind that mirrors remember their state between visits.
C. At the same time try to break it: search for wide or thick self-repeating borders that beat a factor of 4 per two added rows. Check any candidate by direct simulation at five or more growing sizes.

RULES
- Label every statement PROVED, COMPUTER-CHECKED, EVIDENCE or GUESS.
- A computer check counts only if you ran the code and can show its output. Do not invent results.
- Before claiming a proof, attack it: test each inequality on thousands of random boards and on the boards above, and check that it does not wrongly forbid the known scores.
- If you do not solve it, say so. A precise lemma or a clear reason an approach fails is useful. A false proof is not.

FINISH WITH
1. Answer in three sentences. 2. Full statements and proofs of what is proved. 3. Complete runnable code with its real output. 4. What failed and why. 5. The exact missing step.
