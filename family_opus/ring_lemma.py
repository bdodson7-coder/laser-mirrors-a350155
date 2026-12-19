"""family_opus/ring_lemma.py -- machine check of the 2022 ring lemma with a black-box core.

Interface I(c, rB, rC) of an m x m core K with states S0 (initial) and S1:
    M : S0, enter T0 moving down       -> S1, leave through the bottom of column m-1, c hits
    B : S1, enter B0 moving up         -> S0, leave through the top of column m-1,   rB hits
    C : S1, enter T(m-1) moving down   -> S0, leave through the bottom of column 0,  rC hits

Lemma.  If K satisfies I(c, rB, rC) then ring2022(K) satisfies
        I(4c + 2rB + rC + 20, rB + 4, rC + 4).

The core is a black box: the beam may enter it only as (S0,T0), (S1,B0) or (S1,T(m-1)).
Any other entry would raise UncontrolledPass, so a clean run shows the ring never relies on
unknown behaviour of K.  Ring cells are simulated exactly.  The script runs the three
passes of the wrapped board for m = 2..60, prints the event sequences (ring cells named
relative to the corners, so they are size-independent) and checks that they are the same
for every m.  Only the 8 cells at ring positions 0, 1, N-2, N-1 hold mirrors, so the beam
moves in straight lines between them; m changes only the lengths of those runs, never which
cell comes next or how many hits occur.  That is why one sequence holds for all m >= 2.
"""

DOWN, UP, RIGHT, LEFT = (1, 0), (-1, 0), (0, 1), (0, -1)


class UncontrolledPass(Exception):
    pass


def reflect(ch, d):
    dr, dc = d
    return (dc, dr) if ch == '\\' else (-dc, -dr)


def ring_cells(N):
    g = {}
    for r in range(N):
        for c in range(N):
            if r in (0, N - 1) or c in (0, N - 1):
                g[(r, c)] = '.'
    for rc in ((0, 0), (0, 1), (0, N - 2), (0, N - 1), (N - 1, 0), (N - 1, 1)):
        g[rc] = '\\'
    for rc in ((N - 1, N - 2), (N - 1, N - 1)):
        g[rc] = '/'
    return g


def rel(N, r, c):
    """Size-independent name of a ring cell: e.g. (0, N-2) -> 'T[-2]'."""
    def lab(x):
        return str(x) if x < 2 else '-%d' % (N - x)
    if r == 0:
        return 'T[%s]' % lab(c)
    if r == N - 1:
        return 'B[%s]' % lab(c)
    if c == 0:
        return 'L[%s]' % lab(r)
    return 'R[%s]' % lab(r)


def run_pass(m, ring, core_state, start, d):
    """Simulate one pass of the wrapped board.  Returns (events, exit, ring, core_state)."""
    N = m + 2
    table = {('S0', 'T0'): ('S1', 'B%d' % (m - 1), 'M'),
             ('S1', 'B0'): ('S0', 'T%d' % (m - 1), 'B'),
             ('S1', 'T%d' % (m - 1)): ('S0', 'B0', 'C')}
    ring = dict(ring)
    r, c = start
    events = []
    while 0 <= r < N and 0 <= c < N:
        if (r, c) in ring:                         # ring cell: exact simulation
            ch = ring[(r, c)]
            if ch != '.':
                d = reflect(ch, d)
                ring[(r, c)] = '/' if ch == '\\' else '\\'
                events.append(rel(N, r, c))
            r, c = r + d[0], c + d[1]
            continue
        # entering the core region from the ring: work out the core port
        if d == DOWN:
            port = 'T%d' % (c - 1)
        elif d == UP:
            port = 'B%d' % (c - 1)
        elif d == RIGHT:
            port = 'L%d' % (r - 1)
        else:
            port = 'R%d' % (r - 1)
        key = (core_state, port)
        if key not in table:
            raise UncontrolledPass('m=%d: core entered as %s' % (m, key))
        core_state, ex, name = table[key]
        events.append(name)
        k = int(ex[1:])
        if ex[0] == 'B':
            r, c, d = N - 1, k + 1, DOWN
        elif ex[0] == 'T':
            r, c, d = 0, k + 1, UP
        elif ex[0] == 'L':
            r, c, d = k + 1, 0, LEFT
        else:
            r, c, d = k + 1, N - 1, RIGHT
    if r < 0:
        ex = 'T%d' % c
    elif r >= N:
        ex = 'B%d' % c
    elif c < 0:
        ex = 'L%d' % r
    else:
        ex = 'R%d' % r
    return events, ex, ring, core_state


def check(m):
    N = m + 2
    R0 = ring_cells(N)
    eM, exM, R1, sM = run_pass(m, R0, 'S0', (0, 0), DOWN)
    assert exM == 'B%d' % (N - 1) and sM == 'S1', (m, exM, sM)
    eB, exB, RB, sB = run_pass(m, R1, 'S1', (N - 1, 0), UP)
    assert exB == 'T%d' % (N - 1) and sB == 'S0' and RB == R0, (m, exB, sB)
    eC, exC, RC, sC = run_pass(m, R1, 'S1', (0, N - 1), DOWN)
    assert exC == 'B0' and sC == 'S0' and RC == R0, (m, exC, sC)
    return eM, eB, eC


def summary(ev):
    calls = {k: ev.count(k) for k in 'MBC'}
    ring_hits = len(ev) - sum(calls.values())
    return calls, ring_hits


if __name__ == '__main__':
    ref = check(2)
    for m in range(2, 61):
        assert check(m) == ref, 'event sequence depends on m=%d' % m
    for name, ev in zip(("M'", "B'", "C'"), ref):
        calls, rh = summary(ev)
        print('%s = %s' % (name, ' '.join(ev)))
        print('     core calls %s, ring hits %d' % (calls, rh))
    (cM, hM), (cB, hB), (cC, hC) = map(summary, ref)
    assert (cM, hM) == ({'M': 4, 'B': 2, 'C': 1}, 20)
    assert (cB, hB) == ({'M': 0, 'B': 1, 'C': 0}, 4)
    assert (cC, hC) == ({'M': 0, 'B': 0, 'C': 1}, 4)
    print('OK: identical event sequences for m = 2..60;')
    print("    c' = 4c + 2rB + rC + 20,  rB' = rB + 4,  rC' = rC + 4")
