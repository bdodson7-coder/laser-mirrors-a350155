"""Check the entire four-cut argument in COUNTER.md, independent of scores."""
from itertools import permutations, product


def label(word):
    # A digit is a track index (0 or 1). A belongs to the earlier group.
    seen = {'A': 0, 'B': 0}
    slots = []
    for x in word:
        slots.append((x, seen[x]))
        seen[x] += 1
    return tuple(slots)


orders = {''.join(w): label(w) for w in sorted(set(permutations('AABB')))}


def check():
    counts = {'ABBA': 0, 'ABAB': 0, 'BABA': 0}
    for names in product(orders, repeat=4):
        if names[0] not in ('ABAB', 'BABA'):
            continue
        links = {}
        middle = {}
        for i, name in enumerate(names):
            for line in (0, 1):
                # A tile-i cell is (tile number, group-i index, group-(i+1) index).
                row = [(i, x, line) if side == 'A' else (i+1, line, x)
                       for side, x in orders[name]]
                for j in (0, 3):
                    links[row[j], i] = row[1 if j == 0 else 2]
                middle[row[1], i] = row[2]
                middle[row[2], i] = row[1]
        for a, b in product(range(2), repeat=2):
            path = [(0, a, b)]
            for i in range(3):
                nxt = links.get((path[-1], i))
                if nxt is None or nxt[0] != i+1:
                    break
                path.append(nxt)
            if len(path) < 4 or (path[-1], 3) not in links:
                continue
            _, b, c = path[1]
            _, c2, d = path[2]
            _, d2, e = path[3]
            assert c2 == c and d2 == d
            z = (1, b, 1-c)
            w = (2, 1-c, d)
            assert (z, 0) in links and links[z, 1] == w
            u = (3, d, 1-e)
            assert (u, 3) in links
            if names[2] == 'ABBA':
                assert links[w, 2] == u
                assert middle[path[3], 2] == u
            else:
                assert links[u, 2] == w
                assert middle[path[3], 2] == w
            counts[names[2]] += 1
    assert all(counts.values())
    print("Verified four-cut patterns by third cut", counts)


if __name__ == '__main__':
    check()
