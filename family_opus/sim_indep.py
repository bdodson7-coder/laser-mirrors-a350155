"""family_opus/sim_indep.py -- a second, independently written A350155 simulator.

It shares no code with sim.py or family.py: the board is a flat bytearray with a
sentinel border, directions are indices 0..3, and reflections come from lookup tables.

    DOWN=0, UP=1, RIGHT=2, LEFT=3
    '\\' : DOWN<->RIGHT, UP<->LEFT          (index ^ 2)
    '/'  : DOWN<->LEFT,  UP<->RIGHT         (index ^ 3)

run(board, port) -> (hits, exit_port, final_board)
ports are written 'T3' (enter top of column 3, moving down), 'B0' (bottom, moving up),
'L2' (left of row 2, moving right), 'R5' (right of row 5, moving left).  exit_port uses
the same names for where the beam leaves: 'B6' = leaves through the bottom of column 6.
"""

EMPTY, BSL, SL, OUT = 0, 1, 2, 3
DOWN, UP, RIGHT, LEFT = 0, 1, 2, 3
_REFLECT = {BSL: (RIGHT, LEFT, DOWN, UP),   # '\\': down->right, up->left, right->down, left->up
            SL: (LEFT, RIGHT, UP, DOWN)}    # '/' : down->left, up->right, right->up, left->down
_CODE = {'.': EMPTY, '\\': BSL, '/': SL}
_CHAR = {EMPTY: '.', BSL: '\\', SL: '/'}


def _encode(board):
    n = len(board)
    w = n + 2
    a = bytearray([OUT]) * (w * w)
    for r, row in enumerate(board):
        if len(row) != n:
            raise ValueError('board is not square')
        for c, ch in enumerate(row):
            a[(r + 1) * w + (c + 1)] = _CODE[ch]
    return a, n, w


def _start(port, n, w):
    side, k = port[0], int(port[1:])
    if not 0 <= k < n:
        raise ValueError('bad port ' + port)
    if side == 'T':
        return (0 + 1) * w + (k + 1), DOWN
    if side == 'B':
        return n * w + (k + 1), UP
    if side == 'L':
        return (k + 1) * w + 1, RIGHT
    if side == 'R':
        return (k + 1) * w + n, LEFT
    raise ValueError('bad port ' + port)


def run(board, port='T0'):
    a, n, w = _encode(board)
    pos, d = _start(port, n, w)
    step = (w, -w, 1, -1)
    hits = 0
    while True:
        v = a[pos]
        if v == OUT:
            break
        if v != EMPTY:
            d = _REFLECT[v][d]
            a[pos] = SL if v == BSL else BSL
            hits += 1
        pos += step[d]
    r, c = divmod(pos, w)
    r -= 1
    c -= 1
    if r < 0:
        ex = 'T%d' % c
    elif r >= n:
        ex = 'B%d' % c
    elif c < 0:
        ex = 'L%d' % r
    else:
        ex = 'R%d' % r
    final = [''.join(_CHAR[a[(i + 1) * w + (j + 1)]] for j in range(n)) for i in range(n)]
    return hits, ex, final


def best_port(board):
    n = len(board)
    best = (-1, None)
    for side in 'TBLR':
        for k in range(n):
            h = run(board, '%s%d' % (side, k))[0]
            if h > best[0]:
                best = (h, '%s%d' % (side, k))
    return best
