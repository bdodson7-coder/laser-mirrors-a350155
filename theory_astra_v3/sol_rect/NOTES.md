# Alternative windows at base 2.31

Searches used a single low-priority process with one BLAS and HiGHS thread. Commands below start from this directory.

```powershell
$env:TEMP = (Get-Location).Path
$env:TMP = $env:TEMP
$env:SEARCH_SECONDS = '100'
python -B search.py '1111/1111/1111/1110' 2 2.31
python -B combined.py 2.31 85
$env:SEARCH_SECONDS = '72'
python -B search.py '0111/1111/1111/1111' 2 2.31
$env:SEARCH_SECONDS = '55'
python -B search.py '11111/11111/11111' 2 2.31
python -B rebase.py 2.31351
python -B rebase.py 2.3127 int_sharp_l2_2.313.json
$env:PATH = 'C:\msys64\ucrt64\bin;' + $env:PATH
python -B verify_rebase.py
```

- The bottom-right missing-corner run was interrupted once its overlap with the prior solo run was recognized. The last logged checkpoint at iteration 90 still found 203 distinct violations among 9,600 loaded occupancy masks.
- The joint 14-cell L and 15-cell bottom-right missing-corner LP used two copies of the oracle and seeded each with its own saved rows. Its tilted cancellation constraints covered both tables. The objective exceeded the 400,000 cutoff at iteration 8 while the preceding solve still found hundreds of violated cycles.
- The top-left missing-corner search timed out after about 72 seconds. Iteration 90 still found 58 distinct violations among 4,800 loaded masks.
- The same 197 integer charges as the prior L-table give a positive exact crossing margin at base 231351/100000, or 2.31351. The base changes the tilted crossing lower bound and global prefactor. The integer local visit charges and caps are identical. The exact margin is recorded in rebase.log.

The search cutoffs are computational outcomes and give no lower bound on the best achievable base.


The 3×5 run timed out after 56 seconds with 176 distinct violations at the last checkpoint and 2,400 loaded masks.

The 265-charge sharper L table from the concurrent search yields a stronger rebase at exactly 2.3127. The clipped checker verified all 87,421,248 transitions and returned the caps recorded in verify_rebase.log. Summing the weighted caps and applying the half-turn gives V <= 1 + 159460·2.3127^n. The local verifier uses the copied clipped.cpp and confines its compiler output to a temporary directory here.
