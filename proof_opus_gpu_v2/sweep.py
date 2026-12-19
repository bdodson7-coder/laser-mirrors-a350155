"""Steady-state throughput sweep: runs bnb2.run() for a fixed time per configuration and reports
the rate measured after the ramp-up (progress lines with t >= skip)."""
import argparse, json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bnb2  # noqa: E402


def measure(n, init, secs, skip, block, threads, defs, kernel, tables=None, log=None):
    lines = []
    orig_print = print

    res = bnb2.run(n, init, secs, block=block, threads=threads, extra_defs=defs, kernel=kernel, quiet=True,
                   tables=tables, log=log, progress_every=5.0)
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("n", type=int)
    ap.add_argument("--init", type=int, default=472)
    ap.add_argument("--secs", type=float, default=30)
    ap.add_argument("--skip", type=float, default=10)
    ap.add_argument("--kernel", default="kernel_v2.cu")
    ap.add_argument("--log", default=str(HERE / "logs" / "sweep.txt"))
    ap.add_argument("configs", nargs="+", help="e.g. 'block=256,WIN=4,FCACHE=1'")
    a = ap.parse_args()
    for cfg in a.configs:
        kv = dict(x.split("=") for x in cfg.split(",") if x)
        block = int(kv.pop("block", 256))
        threads = int(kv.pop("threads", 0))
        kernel = kv.pop("kernel", a.kernel)
        defs = {k: int(v) for k, v in kv.items()}
        log = Path(a.log)
        mark = log.stat().st_size if log.exists() else 0
        res = bnb2.run(a.n, a.init, a.secs, block=block, threads=threads, extra_defs=defs, kernel=kernel,
                       quiet=True, log=str(log), progress_every=5.0)
        text = log.read_text()[mark:]
        pts = [(float(m.group(1)), float(m.group(2))) for m in re.finditer(r"t=\s*([\d.]+)s nodes=([\d.e+]+)", text)]
        pts = [p for p in pts if p[0] >= a.skip]
        steady = (pts[-1][1] - pts[0][1]) / (pts[-1][0] - pts[0][0]) / 1e6 if len(pts) >= 2 else float("nan")
        print(f"{cfg:45s} threads={res['threads']:6d} regs={res['regs']:3d} steady={steady:7.1f} M/s "
              f"overall={res['rate_M']:7.1f} M/s nodes={res['nodes']:.3e}", flush=True)


if __name__ == "__main__":
    main()
