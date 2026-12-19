"""Independent OEIS A350155 simulator (family_opus).

Board: list of strings over {'\\', '/', '.'}; row 0 is the top.
Beam enters at the top of column `col` moving down (default), or at any
perimeter port.  Each time the beam hits a mirror it reflects and the mirror
flips ('\\' <-> '/').  Score = number of mirror hits before the beam leaves.

Reflection rules (dr, dc) = direction:
   '\\' : (dr, dc) -> (dc, dr)
   '/'  : (dr, dc) -> (-dc, -dr)
"""

def simulate(rows, r=0, c=0, d=(1, 0), trace=False, limit=10**9):
    g = [list(x) for x in rows]
    n = len(g)
    assert all(len(x) == n for x in g)
    hits = 0
    path = []
    steps = 0
    while 0 <= r < n and 0 <= c < n:
        ch = g[r][c]
        dr, dc = d
        if ch == '\\':
            d = (dc, dr); g[r][c] = '/'; hits += 1
        elif ch == '/':
            d = (-dc, -dr); g[r][c] = '\\'; hits += 1
        elif ch != '.':
            raise ValueError('bad char %r' % ch)
        if trace:
            path.append((r, c, ch, d))
        r += d[0]; c += d[1]
        steps += 1
        if steps > limit:
            raise RuntimeError('step limit')
    final = [''.join(x) for x in g]
    if trace:
        return hits, (r, c), d, final, path
    return hits, (r, c), d, final


def score(rows, col=0):
    return simulate(rows, 0, col, (1, 0))[0]


def best_port(rows):
    n = len(rows)
    best = None
    for s in range(n):
        for (r, c, d, name) in [(0, s, (1, 0), 'top'), (n - 1, s, (-1, 0), 'bottom'),
                                (s, 0, (0, 1), 'left'), (s, n - 1, (0, -1), 'right')]:
            h = simulate(rows, r, c, d)[0]
            if best is None or h > best[0]:
                best = (h, name, s)
    return best

B428 = ["\\\\...\\\\", ".\\\\.\\\\.", "..\\\\\\..", "../.\\..", "..\\\\/..", ".\\\\.//.", "\\\\...//"]
B810 = ["\\\\....\\\\", ".\\\\..\\\\.", "..\\\\\\\\..", "...\\\\...", "../..\\..", "..\\\\//..", ".\\\\..//.", "\\\\....//"]
B472 = ["\\.\\/\\.\\", "//\\\\\\\\\\", ".//\\\\\\.", "/\\./.\\/", ".//\\//.", "\\\\\\////", "\\.\\//./"]
B120 = ["\\\\\\.\\", "/\\\\\\\\", "/./\\\\", "\\/\\//", "\\\\/./"]
B233 = ["\\\\\\/\\\\", "\\\\..\\\\", "/\\//\\/", ".//\\\\.", "\\\\\\\\//", "\\.\\/./"]

if __name__ == '__main__':
    for name, b in [('428', B428), ('810', B810), ('472', B472), ('120', B120), ('233', B233)]:
        print(name, score(b), best_port(b))
        print('\n'.join(b)); print()
