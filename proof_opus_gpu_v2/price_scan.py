"""Seam-price scan: build Round-3 tables for each price vector (PricedTable, Java, 1 thread), then
run a complete GPU threshold proof at --init and record the exact node count."""
import argparse, json, shutil, subprocess, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bnb2  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--init", type=int, default=680)
ap.add_argument("--keep", action="store_true")
ap.add_argument("--log", default=str(HERE / "logs" / "price_scan.txt"))
ap.add_argument("prices", nargs="+")
a = ap.parse_args()
for pr in a.prices:
    tdir = HERE / "tables" / f"n7_{pr.replace(',', '_')}"
    t0 = time.time()
    if not (tdir / "geo.txt").exists():
        subprocess.run(["java", "-Xmx6g", "-XX:+UseSerialGC", "-cp", "build/astra;build/dump", "TableDump2", "7",
                        str(tdir), pr], cwd=HERE, check=True, capture_output=True)
    tb = time.time() - t0
    res = bnb2.run(7, a.init, 0, tables=str(tdir), extra_defs=dict(FCACHE=2, SYM=1), block=128,
                   kernel="kernel_v3.cu", quiet=True)
    line = (f"prices={pr:10s} init={a.init} nodes={res['nodes']:,} cuts={res['cuts']:,} leaves={res['leaves']:,} "
            f"done={res['done']} identity={res['identity']} best={res['best']} wall={res['wall']:.1f}s build={tb:.1f}s")
    print(line, flush=True)
    with open(a.log, "a") as fh:
        fh.write(line + "\n")
    if not a.keep and pr != "3,2,2":
        shutil.rmtree(tdir, ignore_errors=True)
