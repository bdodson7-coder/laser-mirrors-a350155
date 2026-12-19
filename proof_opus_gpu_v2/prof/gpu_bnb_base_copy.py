"""GPU branch-and-bound driver for OEIS A350155 on the RTX 3060 Ti.

No nvcc needed: kernel.cu is compiled at runtime with the NVRTC DLL that ships
inside torch, and launched through the CUDA driver API (nvcuda.dll) via ctypes.
Device buffers are torch tensors.

Usage:
  python gpu_bnb.py N [--init K] [--threads T] [--time S] [--no-hollow] [--log FILE]
    --init K   initial incumbent (0 = exact search from scratch; K = threshold proof)
    --time S   wall-clock limit in seconds (0 = run to completion)
"""
import argparse, ctypes, json, os, sys, time
from pathlib import Path
import numpy as np
import torch

HERE = Path(__file__).resolve().parent
FW = 3  # uint4 per frame/job


# ----------------------------------------------------------------------------- CUDA plumbing
class Cuda:
    def __init__(self):
        torch.zeros(1, device="cuda")  # create/bind the primary context
        lib = Path(torch.__file__).parent / "lib"
        cands = sorted(lib.glob("nvrtc64_*.dll"))
        cands = [c for c in cands if ".alt." not in c.name]
        self.nvrtc = ctypes.WinDLL(str(cands[0]))
        self.cu = ctypes.WinDLL("nvcuda.dll")
        ctx = ctypes.c_void_p()
        self._chk(self.cu.cuCtxGetCurrent(ctypes.byref(ctx)), "cuCtxGetCurrent")
        if not ctx.value:
            raise RuntimeError("no current CUDA context")
        self.mods = []

    def _chk(self, r, what):
        if r != 0:
            raise RuntimeError(f"{what} failed with code {r}")

    def compile(self, src, opts):
        prog = ctypes.c_void_p()
        self._chk(self.nvrtc.nvrtcCreateProgram(ctypes.byref(prog), src.encode(), b"kernel.cu", 0, None, None),
                  "nvrtcCreateProgram")
        copts = (ctypes.c_char_p * len(opts))(*[o.encode() for o in opts])
        r = self.nvrtc.nvrtcCompileProgram(prog, len(opts), copts)
        sz = ctypes.c_size_t()
        self.nvrtc.nvrtcGetProgramLogSize(prog, ctypes.byref(sz))
        log = ctypes.create_string_buffer(sz.value)
        self.nvrtc.nvrtcGetProgramLog(prog, log)
        if r != 0:
            raise RuntimeError("NVRTC compile failed:\n" + log.value.decode(errors="replace"))
        self._chk(self.nvrtc.nvrtcGetCUBINSize(prog, ctypes.byref(sz)), "nvrtcGetCUBINSize")
        cubin = ctypes.create_string_buffer(sz.value)
        self._chk(self.nvrtc.nvrtcGetCUBIN(prog, cubin), "nvrtcGetCUBIN")
        mod = ctypes.c_void_p()
        self._chk(self.cu.cuModuleLoadData(ctypes.byref(mod), cubin), "cuModuleLoadData")
        self.mods.append((mod, cubin))
        return mod, log.value.decode(errors="replace")

    def func(self, mod, name):
        f = ctypes.c_void_p()
        self._chk(self.cu.cuModuleGetFunction(ctypes.byref(f), mod, name.encode()), "cuModuleGetFunction")
        return f

    def attr(self, f, a):
        v = ctypes.c_int()
        self._chk(self.cu.cuFuncGetAttribute(ctypes.byref(v), a, f), "cuFuncGetAttribute")
        return v.value

    def launch(self, f, grid, block, args):
        cargs = []
        for a in args:
            if isinstance(a, torch.Tensor):
                cargs.append(ctypes.c_uint64(a.data_ptr()))
            elif isinstance(a, int):
                cargs.append(ctypes.c_int(a))
            else:
                raise TypeError(a)
        ptrs = (ctypes.c_void_p * len(cargs))(*[ctypes.cast(ctypes.pointer(x), ctypes.c_void_p) for x in cargs])
        self._chk(self.cu.cuLaunchKernel(f, grid, 1, 1, block, 1, 1, 0, None, ptrs, None), "cuLaunchKernel")


# ----------------------------------------------------------------------------- geometry
def load_geo(n):
    d = HERE / "tables" / f"n{n}"
    g = {"cells": {}}
    for line in (d / "geo.txt").read_text().splitlines():
        t = line.split()
        if t[0] == "cell":
            g["cells"][int(t[1])] = list(map(int, t[2:]))
        else:
            g[t[0]] = int(t[1])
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


def decode_board(n, info, c, cen):
    """Cell values 0..3 from tiling-0 tile codes (inverse of the Gale encoding)."""
    N = n * n
    vals = [0] * N
    for i in range(N):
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


# ----------------------------------------------------------------------------- search
def run(n, init, threads, tlimit, hollow=True, block=256, target_ms=150.0, log=None, quiet=False,
        both=False, fastchild=True, tcache=False, ckpt=None, ckpt_every=600.0, resume=False):
    out = []

    def say(s):
        out.append(s)
        if not quiet:
            print(s, flush=True)
        if log:
            with open(log, "a") as fh:
                fh.write(s + "\n")

    t_setup = time.perf_counter()
    cuda = Cuda()
    g, info, nbr, loc = load_geo(n)
    N = n * n
    odd = n % 2
    tdir = HERE / "tables" / f"n{n}"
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
    defs = dict(NN=N, CENTER=g["center"], ODD=odd, HOLLOW=int(use_h), SQ=g["states"] // 4,
                SCALE=g["scale"], DIRP=g["directP"], DIRH=g.get("directH", g["directP"]), MAXD=N, BLK=block, BOTHT=int(both), FASTCHILD=int(fastchild), TCACHE=int(tcache))
    opts = ["--gpu-architecture=sm_86", "-default-device", "--std=c++17"] + [f"-D{k}={v}" for k, v in defs.items()]
    mod, clog = cuda.compile((HERE / "kernel.cu").read_text(), opts)
    k_search = cuda.func(mod, "search")
    k_split = cuda.func(mod, "split")
    regs = cuda.attr(k_search, 4)  # CU_FUNC_ATTRIBUTE_NUM_REGS
    lmem = cuda.attr(k_search, 3)  # LOCAL_SIZE_BYTES

    T = threads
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
    stats = torch.zeros(3 * T, dtype=torch.int64, device=dev)
    rec = torch.zeros(T * FW * 4, dtype=torch.int32, device=dev)
    recH = torch.full((T,), init, dtype=torch.int32, device=dev)

    roots = (n + 1) // 2
    jv = jobs.view(JCAP, FW, 4)
    for s in range(roots):
        jv[s, 2, 0] = s  # p = (0,s), d = 0 (entering from the top), cen = 0
        jv[s, 2, 1] = 0
    count = roots
    prior_wall, launches, splits, budget = 0.0, 0, 0, 64
    sig = dict(n=n, init=init, T=T, hollow=use_h, defs=defs,
               kernel=__import__("hashlib").sha256((HERE / "kernel.cu").read_bytes()).hexdigest())
    if resume and ckpt and Path(ckpt).exists():
        ck = torch.load(ckpt, weights_only=False)
        assert ck["sig"] == sig, "checkpoint does not match this configuration"
        ms = ck["stk"].shape[1]
        stk.view(T, N, FW * 4)[:, :ms].copy_(ck["stk"].to(dev))
        for name, t in [("sp", sp), ("stats", stats), ("best", best), ("recH", recH), ("rec", rec)]:
            t.copy_(ck[name].to(dev))
        count = ck["count"]
        jobs[: count * FW * 4].copy_(ck["jobs"].to(dev))
        prior_wall, launches, splits, budget = ck["wall"], ck["launches"], ck["splits"], ck["budget"]
        say(f"# resumed {ckpt}: prior wall {prior_wall:.1f}s, nodes so far {int(stats.view(T,3)[:,0].sum()):,}")

    def save_ckpt():
        if not ckpt:
            return
        ms = max(1, int(sp.max().item()))
        d = dict(sig=sig, stk=stk.view(T, N, FW * 4)[:, :ms].cpu(), sp=sp.cpu(), stats=stats.cpu(),
                 best=best.cpu(), recH=recH.cpu(), rec=rec.cpu(), count=count,
                 jobs=jobs[: count * FW * 4].cpu(), wall=prior_wall + time.perf_counter() - t0,
                 launches=launches, splits=splits, budget=budget)
        tmp = str(ckpt) + ".tmp"
        torch.save(d, tmp)
        os.replace(tmp, ckpt)

    torch.cuda.synchronize()
    setup = time.perf_counter() - t_setup
    say(f"# n={n} init={init} threads={T} block={block} hollow={use_h} regs={regs} lmem={lmem} "
        f"setup={setup:.2f}s tablesMiB={(FP.numel()+AP.numel()+(FH.numel()+AH.numel() if use_h else 0))*4/2**20:.0f}")

    grid = (T + block - 1) // block
    t0 = time.perf_counter()
    last_print = last_ckpt = t0
    done = False
    stop = [False]
    import signal
    signal.signal(signal.SIGINT, lambda *_: stop.__setitem__(0, True))  # Ctrl+C: checkpoint, then exit
    while True:
        if stop[0]:
            say("# interrupted: saving checkpoint")
            break
        tl = time.perf_counter()
        jtaken.zero_()
        cuda.launch(k_search, grid, block, [FP, AP, FH, AH, gInfo, gNbr, gLoc, stk, sp, jobs, count, jtaken,
                                             best, stats, rec, recH, budget, T])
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
            cuda.launch(k_split, grid, block, [stk, sp, jobs, jcount, gInfo, T, 0])
            torch.cuda.synchronize()
            count = int(jcount.item())
            assert count <= JCAP
            splits += 1
        # adapt per-launch node budget toward target_ms (stay far from the WDDM 2 s TDR)
        if el > 0:
            budget = int(max(16, min(budget * min(2.0, max(0.5, target_ms / el)), 1 << 22)))
        now = time.perf_counter()
        if now - last_print > 10:
            last_print = now
            st = stats.view(T, 3).sum(0).tolist()
            wt = prior_wall + now - t0
            say(f"t={wt:8.1f}s nodes={st[0]:.4e} rate={st[0]/wt/1e6:8.2f}M/s active={active} "
                f"queue={count} budget={budget} best={int(best.item())} launches={launches} splits={splits}")
        if ckpt and now - last_ckpt > ckpt_every:
            save_ckpt()
            last_ckpt = time.perf_counter()
        if tlimit and now - t0 > tlimit:
            break
    torch.cuda.synchronize()
    save_ckpt()
    wall = prior_wall + time.perf_counter() - t0
    st = stats.view(T, 3).sum(0).tolist()
    nodes, cuts, leaves = st
    b = int(best.item())
    ident = nodes == 3 * (nodes - cuts - leaves) + roots
    peak = torch.cuda.max_memory_allocated() / 2**20
    res = dict(n=n, init=init, done=done, best=b, nodes=nodes, cuts=cuts, leaves=leaves, wall=wall,
               rate_M=nodes / wall / 1e6, identity=ident if done else None, launches=launches, splits=splits,
               threads=T, hollow=use_h, peakMiB=round(peak), regs=regs)
    # witness of the best leaf found (if any leaf beat the initial incumbent)
    rh = recH.cpu().numpy()
    i = int(rh.argmax())
    if rh[i] > init:
        r = rec.view(T, FW, 4)[i].cpu().numpy().view(np.uint32)
        c = list(r[0]) + list(r[1])
        meta, h = int(r[2][0]), int(r[2][1])
        top, rows = reverse_board(n, info, nbr, c, (meta >> 8) & 3, meta & 63, (meta >> 6) & 3, h)
        ih = independent_hits(top, rows)
        res["witness"] = [top] + rows
        res["witness_hits_independent"] = ih
        assert ih == h == b, (ih, h, b)
    say(json.dumps(res))
    if done:
        assert ident, "ternary-tree identity failed"
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("n", type=int)
    ap.add_argument("--init", type=int, default=0)
    ap.add_argument("--threads", type=int, default=131072)
    ap.add_argument("--block", type=int, default=256)
    ap.add_argument("--time", type=float, default=0)
    ap.add_argument("--target-ms", type=float, default=150)
    ap.add_argument("--no-hollow", action="store_true")
    ap.add_argument("--log", default=None)
    ap.add_argument("--no-fastchild", action="store_true")
    ap.add_argument("--tcache", action="store_true")
    ap.add_argument("--both", action="store_true", help="issue both tilings' lookups together")
    ap.add_argument("--ckpt", default=None, help="checkpoint file (saved periodically and on exit)")
    ap.add_argument("--ckpt-every", type=float, default=600)
    ap.add_argument("--resume", action="store_true")
    a = ap.parse_args()
    run(a.n, a.init, a.threads, a.time, hollow=not a.no_hollow, block=a.block, target_ms=a.target_ms, log=a.log, both=a.both, fastchild=not a.no_fastchild, tcache=a.tcache,
        ckpt=a.ckpt, ckpt_every=a.ckpt_every, resume=a.resume)
