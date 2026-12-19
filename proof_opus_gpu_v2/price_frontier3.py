"""Score table configurations by Astra's Frontier estimate (PricedFrontier) at a cutoff.
CONFIG = SPEC_P/SPEC_H[+SPEC_P1/SPEC_H1]   (second part = tables for the reflected tiling)
SPEC   = x0,x1,x2[:y0,y1,y2][@cOut]        (see java/PricedTable2.java)
Tables are built with TableDump3 (1 Java thread) into tables/n7_<name>; deleted afterwards unless --keep."""
import argparse, re, shutil, subprocess, time
from pathlib import Path
HERE = Path(__file__).resolve().parent
CP = "build/astra;build/dump"
REF = 6.095065e13

def tname(p, h):
    s = f"{p}__{h}" if p != h else p
    return "n7_" + s.replace(",", "_").replace(":", "x").replace("@", "c").replace("/", "__")

def ensure(p, h):
    tdir = HERE / "tables" / tname(p, h)
    if not (tdir / "geo.txt").exists():
        subprocess.run(["java", "-Xmx6g", "-XX:+UseSerialGC", "-cp", CP, "TableDump3", "7", str(tdir), p, h],
                       cwd=HERE, check=True, capture_output=True)
    return tdir

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--cutoff", type=int, default=472)
    ap.add_argument("--K", type=int, default=12000)
    ap.add_argument("--reps", type=int, default=12)
    ap.add_argument("--keep", action="store_true")
    ap.add_argument("--log", default=str(HERE / "logs" / "price_frontier.txt"))
    ap.add_argument("configs", nargs="+")
    a = ap.parse_args()
    for cfg in a.configs:
        parts = cfg.split("+")
        t0 = time.time()
        dirs = []
        for part in parts:
            p, h = part.split("/") if "/" in part else (part, part)
            dirs.append(ensure(p, h))
        tb = time.time() - t0
        cmd = ["java", "-Xmx5g" if len(dirs) > 1 else "-Xmx3g", "-XX:+UseSerialGC", "-cp", CP, "PricedFrontier", "7",
               str(dirs[0]), str(a.cutoff), str(a.K), str(a.reps)] + ([str(dirs[1])] if len(dirs) > 1 else [])
        out = subprocess.run(cmd, cwd=HERE, check=True, capture_output=True, text=True).stdout
        m = re.search(r"mean=(\S+) SE=(\S+)", out)
        mean, se = float(m.group(1)), float(m.group(2))
        line = (f"cfg={cfg:34s} cutoff={a.cutoff} K={a.K} reps={a.reps} est={mean:.4e} SE={se:.2e} "
                f"ratio={mean / REF:.3f} build={tb:.0f}s")
        print(line, flush=True)
        with open(a.log, "a") as fh:
            fh.write(line + "\n")
        if not a.keep:
            for d in dirs:
                if d.name not in ("n7_322", "n7_chk"):
                    shutil.rmtree(d, ignore_errors=True)
