# Boundary refinement for base 463/200

The integer result is **2063 (463/200)^n** for all n, using the previously certified 162 (12/5)^n for n < 32. For n >= 32 the bound follows from this directory and the existing V3 integer charge table alone. Direct comparison with the V3 generic cap gives 3597 at the same base. The full local graph check enumerated 76,527,504 visits.

From this directory, with C++17 g++ available on PATH:

    g++ -O3 -std=c++17 -static boundary.cpp -o boundary.exe
    python -B boundary.py

Set compiler TEMP and TMP to this directory if it is important to keep temporary files here. Exact denominators and comparisons in the Python arithmetic use Fraction. Printed decimals are diagnostics.

## Shape and padding audit

For a fixed translated template S, keep the physical mirrors inside S and put zeros in its cells that lie outside the board. Extend the physical trajectory along straight empty rays before its entry and after its exit. These rays never return to the square. Between successive visits to S, its state stays fixed. The local word includes entry and exit port charges. The physical crossing interval cuts off a prefix of its first word and a suffix of its last word. If the whole interval lies in a single word, it retains a contiguous subword. Both zero-length and full-length cuts are included. This argument requires no connectivity or hole restrictions. Incoming side, direction and post-update state determine the inverse step through any cell. Thus the internal deterministic map is injective, and a state entered from a port cannot reach an internal cycle.

For either orientation of a nonsymmetric shape, every charged placement for a physical crossing translates a shape containing one endpoint, hence intersects the square. A third-site value at a fixed offset is shared by every translated placement sampling it. Transposing a shape and the axes leaves mirror kinds invariant. Rotating by 90 degrees exchanges the two mirror kinds, preserving reflection and flipping. The clipped occupancy indices used by the local cap follow because every nominal cell above the board or left of it has zero occupancy. Bottom and right emptiness can be ignored safely when taking this maximum.

## Improved global sum

Write O, S, F, B for the per-offset local maxima with no cut, first suffix only, last prefix only, and both cuts. The full-visit potential h starts at zero. The suffix potential f starts at the maximum suffix ending at each state. Both are relaxed over full visits and checked on every edge. Their maxima give O and S. Maximizing h(source) + prefix gives F. Maximizing f(source) + prefix and the single-visit maximum subword gives B. All maxima also cover the zero charge. The clipping maximum is taken for each category.

Start with O for every anchor and add D1 = max(0, S-O, B-F) for every translated window containing the initial cell and D2 = max(0, F-O) for every translated window containing the final cell, pointwise by clipped indices. In particular O+D1+D2 >= B. Each cut lies immediately before or after an endpoint cell of the physical trajectory, so its window contains that cell. If the board endpoints coincide, account for both allowances. M is the geometric sum using O.

For an endpoint (r,c), its translated windows have anchors (r-i,c-j) over template cells (i,j). Sum D1 or D2 there using anchor weights and clipped indices to obtain its allowance. Sum the allowance for that endpoint over its four rotations. Each pair of opposite rotations supplies the original crossing lower bound of delta (1+b)b^(1-n) per physical crossing. The four-orientation upper bound is 4M plus the two rotation-orbit allowances. The code divides the allowances by two and uses the original half-turn denominator.

To bound the maximum orbit allowance uniformly for n >= 32 it suffices to evaluate the boundary of the 32-square. Parameterize one side by its tangent coordinate j. Set d=max(H,W)-1. For j<d or n-1-j<d, hold the distance to the nearby corner fixed as n grows. Every rotated endpoint coordinate is then fixed or increases with n. Increasing coordinates are already >=d and their clipping indices stay zero, so each weighted summand is nonincreasing. For d<=j<=n-1-d, clipping indices are fixed on each side of the orbit. Its allowance is a nonnegative linear combination of b^j and b^(-j), which is convex in j. Its maximum is bounded by one of the two end values, each nonincreasing with n by the same fixed-corner-distance argument. All four sides are included, as are corner endpoints. The previous 162 (12/5)^n certificate bounds the finite range with factor below 496 at base 463/200.
