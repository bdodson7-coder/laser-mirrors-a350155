"""Exact A350155 simulator and two-way reset-ring verifier. No dependencies."""
import argparse


def fire(board, col=0, down=True):
    """Mutate a list of character lists. Return hits, exit row, exit column."""
    n = len(board)
    row, dr, dc = (0, 1, 0) if down else (n - 1, -1, 0)
    hits = 0
    while 0 <= row < n and 0 <= col < n:
        mirror = board[row][col]
        if mirror == "\\":
            dr, dc = dc, dr
            board[row][col] = "/"
        elif mirror == "/":
            dr, dc = -dc, -dr
            board[row][col] = "\\"
        elif mirror != ".":
            raise ValueError(mirror)
        hits += mirror != "."
        row += dr
        col += dc
    return hits, row, col


def wrap(core):
    gap = "." * (len(core) - 2)
    return ["\\\\" + gap + "\\\\", *("." + r + "." for r in core),
            "\\\\" + gap + "//"]


def build(n):
    if n < 3:
        raise ValueError("n must be at least 3")
    rows = ["BBB", "S.B", "BBS"] if n % 2 else ["BBBB", "S..B", ".BB.", "BBSS"]
    rows = [r.replace("B", "\\").replace("S", "/") for r in rows]
    while len(rows) < n:
        rows = wrap(rows)
    return rows


def signature(rows):
    n = len(rows)
    original = list(map(list, rows))
    post = [r[:] for r in original]
    p, y, x = fire(post)
    if (y, x) != (n, n - 1):
        raise ValueError("main exit")
    resets = []
    for c, down, exit_pos in [(0, False, (-1, n-1)), (n-1, True, (n, 0))]:
        test = [r[:] for r in post]
        h, y, x = fire(test, c, down)
        if (y, x) != exit_pos or test != original:
            raise ValueError("reset failed")
        resets.append(h)
    return p, *resets


def reference(n):
    return (7 * 2**(n-1) if n % 2 else 13 * 2**(n-2)) - 2*n - 6


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--through", type=int, default=18)
    parser.add_argument("--board", type=int)
    args = parser.parse_args()
    if args.board:
        print(*build(args.board), sep="\n")
    else:
        print("n hits reset1 reset2 difference")
        for n in range(3, args.through + 1):
            p, r, s = signature(build(n))
            print(n, p, r, s, p - reference(n))
            if (p, r, s) != (reference(n), 2*n-2, 2*n-2):
                raise ArithmeticError(n)
