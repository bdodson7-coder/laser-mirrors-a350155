from sim import *
import sys

def core_passes(rows, k=1, col=0):
    """Trace the beam; split into segments inside inner core [k, n-1-k]^2 and outside."""
    n = len(rows)
    g = [list(x) for x in rows]
    r, c, d = 0, col, (1, 0)
    inside = lambda r, c: k <= r <= n - 1 - k and k <= c <= n - 1 - k
    segs = []  # (in_core, entry(r,c,d), hits, exit(r,c,d), core_state_at_entry)
    cur = None
    hits = 0
    while 0 <= r < n and 0 <= c < n:
        ic = inside(r, c)
        if cur is None or cur[0] != ic:
            if cur is not None:
                segs.append(cur)
            state = [''.join(g[i][k:n - k]) for i in range(k, n - k)]
            cur = [ic, (r, c, d), 0, None, state]
        ch = g[r][c]
        dr, dc = d
        if ch == '\\':
            d = (dc, dr); g[r][c] = '/'; cur[2] += 1
        elif ch == '/':
            d = (-dc, -dr); g[r][c] = '\\'; cur[2] += 1
        cur[3] = (r, c, d)
        r += d[0]; c += d[1]
    segs.append(cur)
    final = [''.join(x) for x in g]
    return segs, final

def show(rows, k=1):
    segs, final = core_passes(rows, k)
    n = len(rows)
    tot = 0
    for s in segs:
        tot += s[2]
        tag = 'CORE' if s[0] else 'ring'
        print(f"{tag} enter {s[1]} hits {s[2]:4d} exit {s[3]} (cum {tot})")
        if s[0]:
            print('    core state at entry:', ' '.join(s[4]))
    print('final board:'); print('\n'.join(final))

if __name__ == '__main__':
    b = {'428': B428, '810': B810}[sys.argv[1]]
    k = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    show(b, k)
