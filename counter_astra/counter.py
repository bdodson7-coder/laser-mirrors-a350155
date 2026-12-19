"""Standalone exact A350155 simulator and paired-track generators."""
import argparse
import sys


def idle():
    if sys.platform != 'win32':
        return
    import ctypes
    kernel = ctypes.windll.kernel32
    if not kernel.SetPriorityClass(ctypes.c_void_p(-1), 0x40):
        raise OSError("could not set idle priority")

def flip(board):
    return tuple(row.translate(str.maketrans('/\\', '\\/')) for row in board)

def fire(board, start=(0, 0, 1, 0)):
    """Use first cell plus incoming velocity. Exit is the first cell OUTSIDE."""
    h, w = len(board), len(board[0])
    g = list(map(list, board))
    r, c, dr, dc = start
    if (abs(dr)+abs(dc)!=1 or not (0<=r<h and 0<=c<w)
            or (0<=r-dr<h and 0<=c-dc<w)):
        raise ValueError("not a boundary launch")
    path = []
    while 0 <= r < h and 0 <= c < w:
        m = g[r][c]
        if m != '.':
            path.append((r, c))
            if m == '\\':
                dr, dc = dc, dr
                g[r][c] = '/'
            elif m == '/':
                dr, dc = -dc, -dr
                g[r][c] = '\\'
            else:
                raise ValueError(m)
        r += dr
        c += dc
    return tuple(''.join(row) for row in g), (r, c, dr, dc), path

def checked(board, start=(0, 0, 1, 0)):
    result, end, path = fire(board, start)
    r, c, dr, dc = end
    # Flip BEFORE reflection on the way back, implemented by complementing all mirrors.
    rev, exit2, back = fire(flip(result), (r-dr, c-dc, -dr, -dc))
    y, x, dy, dx = start
    assert exit2 == (y-dy, x-dx, -dy, -dx)
    assert back == path[::-1] and flip(rev) == board
    return result, end, len(path)

def literal(*rows):
    return tuple(row.replace("B", "\\").replace("S","/") for row in rows)

def braid(m, a='BBBS', b='BB..'):
    """Order both axes 0,1,...,m-1,m,...,2m-1 with pairs (i,i+m)."""
    if m < 1:
        raise ValueError("need at least one pair")
    g = [['.']*(2*m) for _ in range(2*m)]
    for i in range(m):
        for j in range(4):
            r, c = i + (j//2)*m, i + (j%2)*m
            g[r][c] = a[j]
            if i:
                g[r][c-1] = b[j]
    return literal(*map(''.join, g))


def layer(board):
    """One 4-mirror layer. Transposition turns the new ports vertical."""
    gap = '.' * (len(board[0])-2)
    rows = literal('B'+gap+'B', *board, 'B'+gap+'S')
    return tuple(map(''.join, zip(*rows)))


def counter(n):
    if n < 4:
        raise ValueError("need n >= 4")
    if n == 4:
        return literal('BBBB', 'S..B', '.BB.', 'BBSS')
    board = (literal('BBSBB', '.B.B.', 'BBBSS') if n % 2 else
             literal('BBS.BB', '.B.BB.', '.B.BS.', 'BBB.SS'))
    while len(board) != n or len(board[0]) != n:
        board = layer(board)
    return board


def signature(board):
    h, w = len(board), len(board[0])
    post, end, p = checked(board)
    assert end == (h, w-1, 1, 0)
    orig1, end1, r = checked(post, (h-1, 0, -1, 0))
    orig2, end2, s = checked(post, (0, w-1, 1, 0))
    assert orig1 == orig2 == board
    assert end1 == (-1, w-1, -1, 0) and end2 == (h, 0, 1, 0)
    return p, r, s


def reference(n):
    return (7 * 2**(n-1) if n % 2 else 13 * 2**(n-2)) - 2*n - 6


def verify(through):
    assert checked(literal('B'))[1:] == ((0, 1, 0, 1), 1)
    assert checked(literal('S'))[1:] == ((0, -1, 0, -1), 1)
    assert checked(literal('BB', 'BS'))[2] == 6
    assert signature(literal('BBSBB', '.B.B.', 'BBBSS')) == (42, 6, 6)
    assert signature(literal('BBS.BB', '.B.BB.', '.B.BS.', 'BBB.SS')) == (88, 8, 8)
    print('n counter R S reference difference interleaved')
    for n in range(4, through+1):
        g = counter(n)
        p, r, s = signature(g)
        assert (p,r,s) == (reference(n), 2*n-2, 2*n-2)
        assert signature(layer(g)) == (2*p+r+6, s+2, r+2)
        m = n//2
        snake = braid(m)
        if n % 2:
            snake = tuple(row+'.' for row in snake) + ('.'*n,)
        _, end, score = checked(snake)
        assert end == (-1,m,-1,0) and score == 4*m+2
        print(n, p, r, s, reference(n), p-reference(n), score)
    print("All exits, resets, reverse hit sequences and initial boards verified.")


if __name__ == '__main__':
    idle()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--through', type=int, default=14)
    parser.add_argument('--board', type=int)
    parser.add_argument('--snake', action='store_true')
    args = parser.parse_args()
    if args.board:
        n = args.board
        g = braid(n//2) if args.snake else counter(n)
        if len(g) < n:
            g = tuple(row+'.' for row in g) + ('.'*n,)
        print(*g, sep='\n')
        _, end, hits = checked(g)
        print("hits", hits, "exit (row, column, dr, dc)", end)
    else:
        verify(args.through)


