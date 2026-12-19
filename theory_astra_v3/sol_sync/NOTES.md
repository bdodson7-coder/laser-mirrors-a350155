# Synchronized crossing samples

The exact integer table gives a 3-by-3 bound of 19616 × 2.346^n. The base is below 2.3463168444 for the prior mode-7 feature family. The existing 14-cell result at 2.315 is stronger.

Run the independent standard-library check with:

```powershell
python -B certify.py integer_s15_2.346.json
```

The check covers 236,196 port-to-port visits, with integer potentials and the aggregate computed using rational arithmetic. It reported a positive tilted aggregate of approximately 302907218539.8893 and the cap matrix below.

```
768454975768912 524910723963131 263075317908133
524910723963131 422896635772870 210533386701536
263075317908133 210533386701536 128138418054054
```

## Features and proof check

Each crossing observes direction-normalized states after the departure cell flips and before the arrival cell flips. Boundary placements can sample states on the inside of the window. In particular the entrance uses the incoming direction and pre-entry state, and the exit uses the outgoing direction and post-departure state. Singleton and adjacent-pair features use common crossing-relative offsets on all placements where their support fits. Their tilted coefficients cancel group by group in the numerical search. The exact check takes the worst residual per group after flooring and applies the original two-orientation crossing bound. The integer result has 71 synchronization rows, of which 29 carry nonzero charges on the perimeter.

The local verifier enumerates all occupation masks, orientations of the occupied mirrors, and ports. State potentials bound chains of complete visits. Prefixes, suffixes and subsegments bound histories cut by the global endpoints. Masks containing only empty cells outside the physical board supply the clipped caps. The final constant includes the additive first visit.

## Numerical discovery

Build the oracle with MinGW C++17 and run under Python with NumPy and SciPy. Set TEMP, TMP and TMPDIR to the current isolated directory. Search pins BLAS and HiGHS to one thread and lowers process priority on Windows.

```powershell
g++ -pipe -shared -O3 -std=c++17 -static -o sync.dll sync.cpp
python -B -u search.py s 15 2.31 2.29 2.32 2.33 2.34 2.345 2.346
python -B certify.py s15_2.346.json
```

Mode 15 combines existing internal triple terms with synchronized singleton and pair terms. The numerical model reported infeasible at 2.34 with 3254 discovered cycle inequalities, and yielded the verified candidate at 2.346. Modes 19 and 31 add internal four-cell terms on 2-by-2 blocks straddling the pair; neither found a candidate at 2.345. Those observations concern the implemented numerical model and provide no exact obstruction.

The 14-cell shape l at 2.31 in mode 14 reached 2,800 of 8,448 transpose-reduced masks. At iteration 105 its objective was 6429.975 with 166 violating rows in the current batch. The run ended before full separation or a feasible table.

