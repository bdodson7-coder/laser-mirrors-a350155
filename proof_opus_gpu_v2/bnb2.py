"""v2 GPU branch-and-bound driver for OEIS A350155 on the RTX 3060 Ti.

Same search, same bound tables and same tree as proof_opus_gpu/gpu_bnb.py; the kernel
(kernel_v2.cu) is restructured to cut DRAM traffic (see README.md).  No nvcc: NVRTC from torch.

Usage:
  python bnb2.py N [--init K] [--time S] [--tables DIR] [--log FILE] [--ckpt FILE --resume]
    --init K   initial incumbent (0 = exact search from scratch; K = threshold proof)
    --time S   wall-clock limit in seconds (0 = run to completion)
"""
import argparse, hashlib, json, os, signal, sys, time
from pathlib import Path

import numpy as np
import torch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from cudart import Cuda  # noqa: E402

FW = 2  # uint4 per frame/job (32 bytes)
DEFAULT_TABLES = HERE.parent / "proof_opus_gpu" / "tables"  # read-only, SHA-256 in proof_opus_gpu/tables_sha256.txt
# v2 production tables (re-priced seams, see README): n=7 uses tables/n7_313_422, SHA-256 in tables_sha256.txt
V2_TABLES = {7: HERE / "tables" / "n7_313_422"}


def default_tables(n):
    t = V2_TABLES.get(n)
    return t if t is not None and (t / "geo.txt").exists() else DEFAULT_TABLES / f"n{n}"


# ----------------------------------------------------------------------------- geometry
def load_geo(n, tdir):
    g = {"cells": {}}
    for line in (Path(tdir) / "geo.txt").read_text().splitlines():
        t = line.split()
        if t[0] == "cell":
            g["cells"][int(t[1])] = list(map(int, t[2:]))
        else:
            try:
                g[t[0]] = int(t[1]) if len(t) == 2 else list(map(int, t[1:]))
            except ValueError:  # e.g. "pricesP 3,1,3" written by TableDump3
                g[t[0]] = " ".join(t[1:])
    N = n * n
    info = np.zeros(N, np.uint32)
    loc = np.zeros(2 * N * 4, np.uint8)
    nbr = np.zeros(N * 4, np.int8)
    for i in range(N):
        v = g["cells"][i]
        r, c = divmod(i, n)
        for dd, (dr, dc) in enumerate([(-1, 0), (0, 1), (1, 0), (0, -1)]):
            rr, cc = r + dr, c + dc
            nbr[i * 4 + dd] = rr * n + cc if 0 <= rr < n and 0 <= cc < n else -1
        if i == g["center"]:
            info[i] = 1 << 16
            continue
        j0, k0, m0, *l0 = v[0:7]
        j1, k1, m1, *l1 = v[7:14]
        assert j0 // 4 == 0 and j1 // 4 == 1
        info[i] = (j0 & 3) | ((2 * k0) << 2) | (m0 << 7) | ((j1 & 3) << 8) | ((2 * k1) << 10) | (m1 << 15)
        for dd in range(4):
            loc[(0 * N + i) * 4 + dd] = l0[dd]
            loc[(1 * N + i) * 4 + dd] = l1[dd]
    return g, info, nbr, loc


def unpack_frame(w):
    """Inverse of kernel_v2.cu packf (7 used words)."""
    w = [int(x) & 0xFFFFFFFF for x in w]
    M = 0xFFFFFF
    t0 = w[0] | (w[1] << 32) | (w[2] << 64)
    t1 = w[3] | (w[4] << 32) | (w[5] << 64)
    c = [(t0 >> (24 * k)) & M for k in range(4)] + [(t1 >> (24 * k)) & M for k in range(4)]
    m = w[6]
    return c, (m >> 6) & 63, (m >> 4) & 3, (m >> 2) & 3, m >> 12


def decode_board(n, info, c, cen):
    """Cell values 0..3 from tiling-0 tile codes (inverse of the Gale encoding)."""
    vals = [0] * (n * n)
    for i in range(n * n):
        w = int(info[i])
        if w & 0x10000:
            vals[i] = cen
            continue
        v = (int(c[w & 3]) >> ((w >> 2) & 31)) & 3
        if v >= 2:
            v ^= (w >> 7) & 1
        vals[i] = v
    return vals


SHIFT = {1: 2, 2: 1, 3: 3}


def reverse_board(n, info, nbr, c, cen, p, d, h):
    """Reverse-simulate from the recorded exit state to the initial board and entry."""
    vals = decode_board(n, info, c, cen)
    hits = 0
    while True:
        v = vals[p]
        assert v != 0, "unknown cell on path"
        if v != 1:
            v ^= 1
            vals[p] = v
            hits += 1
        din = d ^ SHIFT[v]
        q = int(nbr[p * 4 + din])
        if q < 0:
            break
        p, d = q, din ^ 2
    assert hits == h, (hits, h)
    assert din == 0, "entry not from the top"
    rows = ["".join("?.\\/"[vals[r * n + cc]] for cc in range(n)).replace("?", ".") for r in range(n)]
    top = "".join("V" if cc == p % n else " " for cc in range(n)).rstrip()
    return top, rows


def independent_hits(top, rows):
    """Coordinate walk in complex numbers (same convention as proof_astra/check_witness.py)."""
    cells = {complex(x, y): v for y, row in enumerate(rows) for x, v in enumerate(row)}
    pos, d = complex(top.index("V"), 0), 1j
    hits = 0
    while pos in cells:
        t = cells[pos]
        if t != ".":
            d = d.conjugate() * (1j if t == "\\" else -1j)
            cells[pos] = "/" if t == "\\" else "\\"
            hits += 1
        pos += d
    return hits


def file_sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 24), b""):
            h.update(chunk)
    return h.hexdigest()


# ----------------------------------------------------------------------------- search
def run(n, init, tlimit=0.0, tables=None, hollow=True, block=128, threads=0, target_ms=150.0, log=None,
        quiet=False, ckpt=None, ckpt_every=600.0, resume=False, kernel="kernel_v3.cu", extra_defs=None,
        verify_tables=False, progress_every=10.0, extra_args=None, root_sel=None):
    out = []

    def say(s):
        out.append(s)
        if not quiet:
            print(s, flush=True)
        if log:
            with open(log, "a") as fh:
                fh.write(s + "\n")

    t_setup = time.perf_counter()
    tdir = Path(tables) if tables else default_tables(n)
    if verify_tables:
        ref = {}
        for shaf in (HERE / "tables_sha256.txt", DEFAULT_TABLES.parent / "tables_sha256.txt"):
            if shaf.exists():
                for line in shaf.read_text().splitlines():
                    hsh, name = line.split()
                    ref.setdefault(name.lstrip("*"), hsh)
        for f in sorted(tdir.glob("*.bin")) + [tdir / "geo.txt"]:
            key = f"{tdir.name}/{f.name}"
            got = file_sha(f)
            ok = ref.get(key) == got if key in ref else None
            say(f"# table {key} sha256={got} {'MATCH' if ok else ('MISMATCH' if ok is False else 'no-ref')}")
            assert ok is not False, f"table hash mismatch for {key}"
    cuda = Cuda()
    g, info, nbr, loc = load_geo(n, tdir)
    N = n * n
    odd = n % 2
    dev = "cuda"
    FP = torch.from_numpy(np.fromfile(tdir / "free_P.bin", np.int32)).to(dev)
    AP = torch.from_numpy(np.fromfile(tdir / "any_P.bin", np.int32)).to(dev)
    use_h = bool(odd and hollow)
    if use_h:
        FH = torch.from_numpy(np.fromfile(tdir / "free_H.bin", np.int32)).to(dev)
        AH = torch.from_numpy(np.fromfile(tdir / "any_H.bin", np.int32)).to(dev)
    else:
        FH, AH = FP, AP
    assert FP.numel() == g["states"] and AP.numel() == 4 * g["count"] * (g["states"] // 4)
    # the kernel hard-codes Astra's center correction (+1 when the beam is pending at the center)
    assert int(g.get("ccor", 1)) == 1, "tables use a center split (ccor != 1); kernel_v3 does not support it"
    assert 2 * g["count"] <= 24, "frame packing assumes <= 24-bit tile codes"
    defs = dict(NN=N, NSIDE=n, CENTER=g["center"], ODD=odd, HOLLOW=int(use_h), SQ=g["states"] // 4,
                SCALE=g["scale"], DIRP=g["directP"], DIRH=g.get("directH", g["directP"]), MAXD=N, BLK=block)
    if extra_defs:
        defs.update(extra_defs)
    opts = ["--gpu-architecture=sm_86", "-default-device", "--std=c++17"] + [f"-D{k}={v}" for k, v in defs.items()]
    ksrc = (HERE / kernel).read_text()
    mod, clog = cuda.compile(ksrc, opts)
    k_search = cuda.func(mod, "search")
    k_split = cuda.func(mod, "split")
    regs = cuda.attr(k_search, 4)  # CU_FUNC_ATTRIBUTE_NUM_REGS
    lmem = cuda.attr(k_search, 3)  # LOCAL_SIZE_BYTES
    smem = cuda.attr(k_search, 1)  # SHARED_SIZE_BYTES
    # resident capacity: launch exactly one wave of persistent threads
    nb = ctypes_occupancy(cuda, k_search, block)
    sms = torch.cuda.get_device_properties(0).multi_processor_count
    T = threads if threads else nb * sms * block

    gInfo = torch.from_numpy(info.view(np.int32)).to(dev)
    gNbr = torch.from_numpy(nbr).to(dev)
    gLoc = torch.from_numpy(loc).to(dev)
    stk = torch.zeros(T * N * FW * 4, dtype=torch.int32, device=dev)
    sp = torch.zeros(T, dtype=torch.int32, device=dev)
    JCAP = 4 * T + 64
    jobs = torch.zeros(JCAP * FW * 4, dtype=torch.int32, device=dev)
    jobs2 = torch.zeros_like(jobs)
    jcount = torch.zeros(1, dtype=torch.int32, device=dev)
    jtaken = torch.zeros(1, dtype=torch.int32, device=dev)
    best = torch.tensor([init], dtype=torch.int32, device=dev)
    stats = torch.zeros(4 * T, dtype=torch.int64, device=dev)
    rec = torch.zeros(T * FW * 4, dtype=torch.int32, device=dev)
    recH = torch.full((T,), init, dtype=torch.int32, device=dev)

    root_list = list(range((n + 1) // 2)) if root_sel is None else list(root_sel)
    roots = len(root_list)
    jv = jobs.view(JCAP, FW * 4)
    for i, s in enumerate(root_list):
        jv[i, 6] = s << 6  # meta word: p = (0,s); d = 0 (from the top), cen = 0, h = 0, codes all 0
    count = roots
    prior_wall, launches, splits, budget = 0.0, 0, 0, 64
    # tables identified by content (geo.txt hash incl. prices, .bin sizes), not by path: the folder may be moved
    tsig = dict(name=tdir.name, geo=hashlib.sha256((tdir / "geo.txt").read_bytes()).hexdigest(),
                sizes={f.name: f.stat().st_size for f in sorted(tdir.glob("*.bin"))})
    sig = dict(n=n, init=init, T=T, hollow=use_h, defs=defs, roots=root_list, kernel=hashlib.sha256(ksrc.encode()).hexdigest(),
               tables=tsig)
    if resume and ckpt and Path(ckpt).exists():
        ck = torch.load(ckpt, weights_only=False)
        assert ck["sig"] == sig, f"checkpoint does not match this configuration:\n{ck['sig']}\n{sig}"
        ms = ck["stk"].shape[1]
        stk.view(T, N, FW * 4)[:, :ms].copy_(ck["stk"].to(dev))
        for name, t in [("sp", sp), ("stats", stats), ("best", best), ("recH", recH), ("rec", rec)]:
            t.copy_(ck[name].to(dev))
        count = ck["count"]
        jobs[: count * FW * 4].copy_(ck["jobs"].to(dev))
        prior_wall, launches, splits, budget = ck["wall"], ck["launches"], ck["splits"], ck["budget"]
        say(f"# resumed {ckpt}: prior wall {prior_wall:.1f}s, nodes so far {int(stats.view(T, 4)[:, 0].sum()):,}")

    t0 = None

    def save_ckpt(final=False):
        if not ckpt:
            return
        ms = max(1, int(sp.max().item()))
        d = dict(sig=sig, stk=stk.view(T, N, FW * 4)[:, :ms].cpu(), sp=sp.cpu(), stats=stats.cpu(),
                 best=best.cpu(), recH=recH.cpu(), rec=rec.cpu(), count=count,
                 jobs=jobs[: count * FW * 4].cpu(), wall=prior_wall + time.perf_counter() - t0,
                 launches=launches, splits=splits, budget=budget)
        tmp = str(ckpt) + ".tmp"
        # write-then-rename keeps the previous checkpoint intact until the new one is complete.  On Windows the
        # rename can fail transiently ("access denied") while antivirus/indexer holds the file: retry, and never
        # let a failed periodic save kill the search (the next interval tries again).
        for attempt in range(40):
            try:
                torch.save(d, tmp)
                os.replace(tmp, ckpt)
                return
            except OSError as e:
                err = e
                time.sleep(0.5)
        if final:
            raise err
        say(f"# warning: checkpoint save failed ({err!r}); retrying at the next interval")

    torch.cuda.synchronize()
    setup = time.perf_counter() - t_setup
    say(f"# v2 n={n} init={init} threads={T} block={block} blocks/SM={nb} hollow={use_h} regs={regs} lmem={lmem} "
        f"smem={smem} setup={setup:.2f}s tablesMiB={(FP.numel()+AP.numel()+(FH.numel()+AH.numel() if use_h else 0))*4/2**20:.0f} "
        f"defs={json.dumps({k: v for k, v in defs.items() if k not in ('NN','CENTER','ODD','SQ','SCALE','DIRP','DIRH','MAXD')})}")
    say(f"# tables={tdir} prices P={g.get('pricesP', g.get('prices', 'astra-default'))} H={g.get('pricesH', g.get('prices', 'astra-default'))} "
        f"kernel={kernel}")

    grid = (T + block - 1) // block
    t0 = time.perf_counter()
    last_print = last_ckpt = t0
    done = False
    stop = [False]
    old_handler = signal.signal(signal.SIGINT, lambda *_: stop.__setitem__(0, True))  # Ctrl+C: checkpoint, exit
    try:
        while True:
            if stop[0]:
                say("# interrupted: saving checkpoint")
                break
            tl = time.perf_counter()
            jtaken.zero_()
            cuda.launch(k_search, grid, block, [FP, AP, FH, AH, gInfo, gNbr, gLoc, stk, sp, jobs, count, jtaken,
                                                 best, stats, rec, recH, budget, T] + list(extra_args or []))
            ev = torch.cuda.Event()
            ev.record()
            while not ev.query():  # sleep-poll instead of a spinning synchronize: keeps the CPU idle
                time.sleep(0.002)
            launches += 1
            el = (time.perf_counter() - tl) * 1e3
            taken = min(int(jtaken.item()), count)
            if taken:
                rem = count - taken
                if rem:
                    jobs2[: rem * FW * 4].copy_(jobs[taken * FW * 4: count * FW * 4])
                    jobs, jobs2 = jobs2, jobs
                count = rem
            active = int((sp > 0).sum().item())
            if active == 0 and count == 0:
                done = True
                break
            if count < T - active and active > 0:
                jcount.fill_(count)
                cuda.launch(k_split, grid, block, [stk, sp, jobs, jcount, gInfo, T, 0, stats])
                torch.cuda.synchronize()
                count = int(jcount.item())
                assert count <= JCAP
                splits += 1
            # adapt per-launch node budget toward target_ms (stay far from the WDDM 2 s TDR)
            if el > 0:
                budget = int(max(16, min(budget * min(2.0, max(0.5, target_ms / el)), 1 << 22)))
            now = time.perf_counter()
            if now - last_print > progress_every:
                last_print = now
                st = stats.view(T, 4).sum(0).tolist()
                wt = prior_wall + now - t0
                say(f"t={wt:8.1f}s nodes={st[0]:.4e} rate={st[0]/wt/1e6:8.2f}M/s active={active} "
                    f"queue={count} budget={budget} best={int(best.item())} launches={launches} splits={splits}")
            if ckpt and now - last_ckpt > ckpt_every:
                try:
                    save_ckpt()
                except Exception as e:  # noqa: BLE001  (e.g. disk full) - keep searching, retry next interval
                    say(f"# warning: checkpoint save raised {e!r}")
                last_ckpt = time.perf_counter()
            if tlimit and now - t0 > tlimit:
                break
    finally:
        signal.signal(signal.SIGINT, old_handler)
    torch.cuda.synchronize()
    save_ckpt(final=True)
    wall = prior_wall + time.perf_counter() - t0
    st = stats.view(T, 4).sum(0).tolist()
    nodes, cuts, leaves, skips = st
    b = int(best.item())
    # every expanded node has 3 children, minus the mirror-image children skipped by SYM
    ident = nodes == 3 * (nodes - cuts - leaves) - skips + roots
    peak = torch.cuda.max_memory_allocated() / 2**20
    res = dict(n=n, init=init, done=done, best=b, nodes=nodes, cuts=cuts, leaves=leaves, symskips=skips, roots=root_list, wall=wall,
               rate_M=nodes / wall / 1e6, identity=ident if done else None, launches=launches, splits=splits,
               threads=T, hollow=use_h, peakMiB=round(peak), regs=regs, setup=round(setup, 2))
    # witness of the best leaf found (if any leaf beat the initial incumbent)
    rh = recH.cpu().numpy()
    i = int(rh.argmax())
    if rh[i] > init:
        r = rec.view(T, FW * 4)[i].cpu().numpy().view(np.uint32)
        c, p, d, cen, h = unpack_frame(r)
        top, rows = reverse_board(n, info, nbr, c, cen, p, d, h)
        ih = independent_hits(top, rows)
        res["witness"] = [top] + rows
        res["witness_hits_independent"] = ih
        assert ih == h == b, (ih, h, b)
    say(json.dumps(res))
    if done:
        assert ident, "ternary-tree identity failed"
    return res


def ctypes_occupancy(cuda, f, block):
    import ctypes
    nb = ctypes.c_int()
    cuda._chk(cuda.cu.cuOccupancyMaxActiveBlocksPerMultiprocessor(ctypes.byref(nb), f, block, ctypes.c_size_t(0)),
              "cuOccupancyMaxActiveBlocksPerMultiprocessor")
    return nb.value


def parse_defs(items):
    d = {}
    for it in items or []:
        k, v = it.split("=")
        d[k] = int(v)
    return d


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("n", type=int)
    ap.add_argument("--init", type=int, default=0)
    ap.add_argument("--threads", type=int, default=0, help="0 = exactly one resident wave")
    ap.add_argument("--block", type=int, default=128)
    ap.add_argument("--time", type=float, default=0)
    ap.add_argument("--target-ms", type=float, default=150)
    ap.add_argument("--tables", default=None, help="table directory (default: tables/n7_313_422 for n=7, else ../proof_opus_gpu/tables/nN)")
    ap.add_argument("--kernel", default="kernel_v3.cu")
    ap.add_argument("--no-hollow", action="store_true")
    ap.add_argument("--log", default=None)
    ap.add_argument("--ckpt", default=None, help="checkpoint file (saved periodically and on exit)")
    ap.add_argument("--ckpt-every", type=float, default=600)
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--verify-tables", action="store_true")
    ap.add_argument("-D", dest="defs", action="append", help="extra kernel define, e.g. -D WIN=4")
    ap.add_argument("--roots", default=None, help="comma-separated top-entry columns to search (default: all)")
    a = ap.parse_args()
    # exit codes (used by run_full_7x7_v2.ps1): 0 = search complete and verified, 2 = stopped early
    # (time limit / Ctrl+C, checkpoint saved), 3 = verification failed (do NOT retry), 1 = crash (resume is safe)
    try:
        res = run(a.n, a.init, a.time, tables=a.tables, hollow=not a.no_hollow, block=a.block, threads=a.threads,
                  target_ms=a.target_ms, log=a.log, ckpt=a.ckpt, ckpt_every=a.ckpt_every, resume=a.resume,
                  kernel=a.kernel, extra_defs=parse_defs(a.defs), verify_tables=a.verify_tables,
                  root_sel=[int(x) for x in a.roots.split(",")] if a.roots else None)
    except AssertionError as e:
        print(f"VERIFICATION FAILED: {e!r}", file=sys.stderr, flush=True)
        if a.log:
            with open(a.log, "a") as fh:
                fh.write(f"# VERIFICATION FAILED: {e!r}\n")
        sys.exit(3)
    sys.exit(0 if res["done"] else 2)
