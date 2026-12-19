"""Profile the baseline kernel's phases (pop / corridor / bound0 / bound1 / push) with clock64."""
import argparse, sys, time
from pathlib import Path
import numpy as np
import torch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from cudart import Cuda  # noqa: E402

BASE_TABLES = HERE.parent.parent / "proof_opus_gpu" / "tables"
FW = 3


def load_geo(n, tdir):
    g = {"cells": {}}
    for line in (tdir / "geo.txt").read_text().splitlines():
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
        info[i] = (j0 & 3) | ((2 * k0) << 2) | (m0 << 7) | ((j1 & 3) << 8) | ((2 * k1) << 10) | (m1 << 15)
        for dd in range(4):
            loc[(0 * N + i) * 4 + dd] = l0[dd]
            loc[(1 * N + i) * 4 + dd] = l1[dd]
    return g, info, nbr, loc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("n", type=int)
    ap.add_argument("--init", type=int, default=472)
    ap.add_argument("--threads", type=int, default=131072)
    ap.add_argument("--block", type=int, default=256)
    ap.add_argument("--time", type=float, default=30)
    ap.add_argument("--kernel", default=str(HERE / "kernel_prof.cu"))
    ap.add_argument("--nomem", type=int, default=0)
    ap.add_argument("--fastchild", type=int, default=1)
    ap.add_argument("--extra", type=int, default=0)
    ap.add_argument("--target-ms", type=float, default=150)
    a = ap.parse_args()
    n = a.n
    tdir = BASE_TABLES / f"n{n}"
    cuda = Cuda()
    g, info, nbr, loc = load_geo(n, tdir)
    N = n * n
    odd = n % 2
    dev = "cuda"
    FP = torch.from_numpy(np.fromfile(tdir / "free_P.bin", np.int32)).to(dev)
    AP = torch.from_numpy(np.fromfile(tdir / "any_P.bin", np.int32)).to(dev)
    if odd:
        FH = torch.from_numpy(np.fromfile(tdir / "free_H.bin", np.int32)).to(dev)
        AH = torch.from_numpy(np.fromfile(tdir / "any_H.bin", np.int32)).to(dev)
    else:
        FH, AH = FP, AP
    defs = dict(NN=N, CENTER=g["center"], ODD=odd, HOLLOW=int(odd), SQ=g["states"] // 4,
                SCALE=g["scale"], DIRP=g["directP"], DIRH=g.get("directH", g["directP"]), MAXD=N, BLK=a.block,
                NOMEM=a.nomem, EXTRA=a.extra, BOTHT=0, FASTCHILD=a.fastchild, TCACHE=0)
    opts = ["--gpu-architecture=sm_86", "-default-device", "--std=c++17"] + [f"-D{k}={v}" for k, v in defs.items()]
    mod, _ = cuda.compile(Path(a.kernel).read_text(), opts)
    ks, ksp = cuda.func(mod, "search"), cuda.func(mod, "split")
    print(f"regs={cuda.attr(ks, 4)} lmem={cuda.attr(ks, 3)}")
    T = a.threads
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
    best = torch.tensor([a.init], dtype=torch.int32, device=dev)
    stats = torch.zeros(3 * T, dtype=torch.int64, device=dev)
    rec = torch.zeros(T * FW * 4, dtype=torch.int32, device=dev)
    recH = torch.full((T,), a.init, dtype=torch.int32, device=dev)
    prof = torch.zeros(28 * T, dtype=torch.int64, device=dev)
    roots = (n + 1) // 2
    jv = jobs.view(JCAP, FW, 4)
    for s in range(roots):
        jv[s, 2, 0] = s
    count = roots
    budget = 64
    grid = (T + a.block - 1) // a.block
    t0 = time.perf_counter()
    warm = None
    while True:
        tl = time.perf_counter()
        jtaken.zero_()
        cuda.launch(ks, grid, a.block, [FP, AP, FH, AH, gInfo, gNbr, gLoc, stk, sp, jobs, count, jtaken,
                                        best, stats, rec, recH, budget, T, prof])
        torch.cuda.synchronize()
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
            break
        if count < T - active and active > 0:
            jcount.fill_(count)
            cuda.launch(ksp, grid, a.block, [stk, sp, jobs, jcount, gInfo, T, 0])
            torch.cuda.synchronize()
            count = int(jcount.item())
        budget = int(max(16, min(budget * min(2.0, max(0.5, a.target_ms / el)), 1 << 22)))
        now = time.perf_counter()
        if warm is None and now - t0 > 5:  # discard ramp-up
            warm = (now, stats.view(T, 3).sum(0).tolist(), prof[:16*T].view(T, 16).sum(0).tolist(), prof[16*T:].view(T, 12).sum(0).tolist())
        if now - t0 > a.time:
            break
    torch.cuda.synchronize()
    now = time.perf_counter()
    st = stats.view(T, 3).sum(0).tolist()
    pr = prof[:16*T].view(T, 16).sum(0).tolist()
    wn = prof[16*T:].view(T, 12).sum(0).tolist()
    if warm:
        st = [x - y for x, y in zip(st, warm[1])]
        pr = [x - y for x, y in zip(pr, warm[2])]
        wn = [x - y for x, y in zip(wn, warm[3])]
        dt = now - warm[0]
    else:
        dt = now - t0
    nodes, cuts, leaves = st
    print(f"nodes={nodes:.4e} rate={nodes/dt/1e6:.1f}M/s cuts={cuts/nodes:.3f} leaves={leaves/nodes:.3f} over {dt:.1f}s")
    names = ["pop", "corridor", "bound0", "bound1", "push"]
    tot = max(1, sum(pr[0:5]))
    if pr[10] == 0:
        return
    for i, nm in enumerate(names):
        print(f"  {nm:9s} {pr[i]/tot*100:6.2f}%   cycles/node={pr[i]/nodes:9.1f}")
    print(f"  total lane-cycles/node={pr[11]/nodes:.1f} (sum phases {tot/nodes:.1f})")
    print(f"  steps/node={pr[5]/nodes:.2f}  hitsteps/node={pr[9]/nodes:.2f}  freeReuse={pr[13]/max(1,pr[15]):.3f} freeLookups/node={pr[15]/nodes:.3f} "
          f"internalsteps/nonleaf={pr[14]/max(1,nodes-leaves):.2f}")
    print(f"  warp max-steps per iteration (per warp) = {pr[8]/(pr[10]/32):.2f} vs mean lane steps/iter {pr[5]/pr[10]:.2f}"
          f"  -> corridor SIMT efficiency {pr[5]/32/max(1,pr[8])*32/32:.3f}")
    print(f"  bound0 evals/node={pr[6]/nodes:.3f} bound1 evals/node={pr[7]/nodes:.3f} mean stack depth={pr[12]/nodes:.2f}")
    print(f"  iters/node={pr[10]/nodes:.3f}")
    if any(wn):
        for i, W in enumerate([1, 2, 3, 4, 6, 8]):
            print(f"  window W={W}: spills/node={wn[i]/nodes:.3f} reloads/node={wn[6+i]/nodes:.3f}")


if __name__ == "__main__":
    main()
