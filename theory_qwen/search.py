"""Random + hill-climb search for a 3x3 core and two ring patterns whose
score grows faster than 16x per +4 board size.

Usage:  python search.py SECONDS

Modes: processes 0 and 1 search freely ("any"); processes 2 and 3 must keep
positions 0, 5, 10, 15 of both patterns as "." ("gap").
"""

import multiprocessing as mp
import random
import sys
import time

from laser import hits, hits_limited, build

ALPHABET = ".BS"
GAP_POS = (0, 5, 10, 15)
BEST_KEEP = 20
STALL_RESTART = 1500


def value(core, p1, p2):
    """Score = 1 + h15/h11, or h11/1000 when h11 < 200.
    Returns (value, h11, h15); value 0 means a limit was hit (-1)."""
    h11 = hits_limited(build(rows(core), [p1, p2] * 2), 50000)
    if h11 < 200:
        if h11 == -1:
            return 0.0, h11, None
        return h11 / 1000.0, h11, None
    h15 = hits_limited(build(rows(core), [p1, p2] * 3), 1000000)
    if h15 == -1:
        return 0.0, h11, None
    return 1.0 + h15 / h11, h11, h15


def rows(core):
    """9-char core string -> list of 3 row strings, the form build() wants."""
    return [core[0:3], core[3:6], core[6:9]]


def mutate(pattern, rng):
    """Change 1-3 random cells of a 20-char ring pattern."""
    s = list(pattern)
    for _ in range(rng.randint(1, 3)):
        i = rng.randrange(len(s))
        s[i] = rng.choice(ALPHABET)
    return "".join(s)


def mutate_core(core, rng):
    """Change 1-2 random cells of the 9-char core."""
    s = list(core)
    for _ in range(rng.randint(1, 2)):
        i = rng.randrange(len(s))
        s[i] = rng.choice(ALPHABET)
    return "".join(s)


def random_core(rng):
    return "".join(rng.choice(ALPHABET) for _ in range(9))


def random_pattern(rng, mode):
    if mode == "gap":
        return "".join("." if i in GAP_POS else rng.choice(ALPHABET)
                       for i in range(20))
    return "".join(rng.choice(ALPHABET) for _ in range(20))


def gap_ok(p, mode):
    return mode != "gap" or all(p[i] == "." for i in GAP_POS)


def worker(proc_id, mode, seconds, seed):
    rng = random.Random(seed)

    top = []      # best candidates, value descending
    slow = []     # candidates whose limited score was -1
    seen = set()

    def offer(core, p1, p2, v, h11, h15):
        if h11 == -1 or h15 == -1:
            if len(slow) < 200:
                slow.append((core, p1, p2))
            return
        key = (core, p1, p2)
        if key in seen:
            return
        seen.add(key)
        top.append((v, core, p1, p2, h11, h15))
        top.sort(key=lambda t: -t[0])
        del top[BEST_KEEP:]

    core = random_core(rng)
    p1 = random_pattern(rng, mode)
    p2 = random_pattern(rng, mode)
    offer(core, p1, p2, *value(core, p1, p2))

    end = time.time() + seconds
    while time.time() < end:
        v, h11, h15 = value(core, p1, p2)
        tries = 0
        while True:
            if time.time() >= end:
                break
            improved = False
            for _ in range(20):
                if time.time() >= end:
                    break
                r = rng.random()
                if r < 0.15:
                    nc, na, nb = mutate_core(core, rng), p1, p2
                elif r < 0.35:
                    nc, na, nb = core, mutate(p1, rng), p2
                elif r < 0.55:
                    nc, na, nb = core, p1, mutate(p2, rng)
                elif r < 0.75:
                    nc, na, nb = mutate_core(core, rng), mutate(p1, rng), p2
                else:
                    nc, na, nb = core, mutate(p1, rng), mutate(p2, rng)
                if not (gap_ok(na, mode) and gap_ok(nb, mode)):
                    continue
                nv, nh11, nh15 = value(nc, na, nb)
                if nv >= v:
                    core, p1, p2 = nc, na, nb
                    v, h11, h15 = nv, nh11, nh15
                    improved = True
                    break
            if improved:
                offer(core, p1, p2, v, h11, h15)
                tries = 0
            else:
                tries += 1
            if tries >= STALL_RESTART:
                break
        if time.time() >= end:
            break
        # restart from a fresh random core/pattern, never BASE
        core = random_core(rng)
        p1 = random_pattern(rng, mode)
        p2 = random_pattern(rng, mode)
        offer(core, p1, p2, *value(core, p1, p2))

    return mode, top, slow


def fmt(cand):
    v, core, p1, p2, h11, h15 = cand
    h7 = hits(build(rows(core), [p1, p2]))
    h15s = "-" if h15 is None else "%d" % h15
    return "%s %s %s h7=%d h11=%d h15=%s" % (core, p1, p2, h7, h11, h15s)


def main():
    seconds = float(sys.argv[1]) if len(sys.argv) > 1 else 60.0
    specs = [(0, "any", 101), (1, "any", 202), (2, "gap", 303), (3, "gap", 404)]
    with mp.Pool(4) as pool:
        results = pool.starmap(worker, [(pid, m, seconds, s) for pid, m, s in specs])

    modes = {"any": [], "gap": []}
    for mode, top, _ in results:
        merged = {}
        for cand in modes[mode] + top:
            merged[(cand[1], cand[2], cand[3])] = cand
        modes[mode] = sorted(merged.values(), key=lambda c: c[0],
                             reverse=True)[:BEST_KEEP]

    with open("results.txt", "w") as f:
        for mode, top in modes.items():
            for cand in top:
                f.write("mode=%s  %s\n" % (mode, fmt(cand)))

    with open("slow.txt", "w") as f:
        for mode, _, slow in results:
            for core, p1, p2 in slow:
                f.write("mode=%s  %s %s %s\n" % (mode, core, p1, p2))

    for mode, top in modes.items():
        print("=== %s ===" % mode)
        for cand in top:
            print(fmt(cand))

    # final unlimited test of best 3 of each mode
    print("=== final unlimited test ===")
    promising = False
    for mode, top in modes.items():
        for cand in top[:3]:
            _, core, p1, p2, _, _ = cand
            # n = 3 + 4*reps: n=7 -> 1, 11 -> 2, 15 -> 3, 19 -> 4
            scores = [hits(build(rows(core), [p1, p2] * r)) for r in (1, 2, 3)]
            line = "mode=%s h7=%d h11=%d h15=%d  7->11=%.2f 11->15=%.2f" % (
                mode, scores[0], scores[1], scores[2],
                scores[1] / scores[0] if scores[0] else float("inf"),
                scores[2] / scores[1] if scores[1] else float("inf"))
            if scores[2] > 1000000:
                line += "  15->19=skipped"
            else:
                h19 = hits(build(rows(core), [p1, p2] * 4))
                ratio3 = h19 / scores[2] if scores[2] else float("inf")
                line += " 15->19=%.2f  h19=%d" % (ratio3, h19)
                if ratio3 > 16.5 and ratio3 >= (scores[2] / scores[1] if scores[1] else 0):
                    promising = True
            print(line)
            print("   ", fmt(cand))

    print("PROMISING" if promising else "NOT FASTER")


if __name__ == "__main__":
    mp.freeze_support()
    main()