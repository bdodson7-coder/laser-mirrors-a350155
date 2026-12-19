"""Correctness suite for the v2 GPU prover (kernel_v3.cu).  Everything here must PASS before a long run.

A. Tree identity with the baseline (proof_opus_gpu) at fixed thresholds, SYM=0, Astra's tables:
   node/cut/leaf counts must equal the baseline's exactly (n4/49, n5/120 Hollow and Bolt, n6/233, n7/745).
B. Exact proofs with the production configuration (SYM=1, FCACHE=2, block 128):
   n4, n5, n6 from init 0 must end with best = 49 / 120 / 233 and an independently re-simulated witness;
   n6 at the threshold 233 must complete (the proof that nothing beats 233).
C. Arbitrary seam prices are sound: n=5 tables built by TableDump3 with many price specs (including
   direction-dependent ones) must all find 120 when started at 119, i.e. the bound never removes every
   optimal board.  (n=7 analogue: java Audit witness / Audit random, see README.)
"""
import subprocess, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bnb2  # noqa: E402

LOG = HERE / "logs" / "verify_small.txt"
BASE_T = bnb2.DEFAULT_TABLES  # Astra's tables as dumped by proof_opus_gpu (read-only)
fails = []


def say(s):
    print(s, flush=True)
    with open(LOG, "a") as fh:
        fh.write(s + "\n")


def check(name, ok, res):
    keep = {k: res.get(k) for k in ("init", "done", "best", "nodes", "cuts", "leaves", "symskips", "identity", "wall",
                                     "witness_hits_independent")}
    say(f"{'PASS' if ok else 'FAIL'}  {name}  {keep}")
    if not ok:
        fails.append(name)


def run(n, init, **kw):
    return bnb2.run(n, init, quiet=True, **kw)


say(f"# verify_small {time.strftime('%Y-%m-%d %H:%M:%S')}")
# ---------------------------------------------------------------- A: tree identity (SYM=0)
REF = {  # baseline counts (proof_opus_gpu/logs, cpu_ref_small.txt / gpu_*.txt)
    ("n4", 49, True): (7340, 1072, 3822),
    ("n5", 120, True): (329967, 76096, 143883),
    ("n5", 120, False): (461034, 108592, 198765),
    ("n6", 233, True): (5734084167, 1241719537, 2581003242),
    ("n7", 745, True): (874209760, 352381372, 230425136),
}
for (nn, thr, hol), (nod, cut, lea) in REF.items():
    n = int(nn[1:])
    r = run(n, thr, tables=str(BASE_T / nn), hollow=hol, extra_defs=dict(SYM=0))
    check(f"A tree-identity {nn}/{thr} {'Hollow' if hol else 'Bolt'} SYM=0",
          r["done"] and r["identity"] and (r["nodes"], r["cuts"], r["leaves"]) == (nod, cut, lea), r)

# ---------------------------------------------------------------- B: exact proofs, production config
for n, opt in ((4, 49), (5, 120), (6, 233)):
    r = run(n, 0)
    check(f"B exact n={n} from init 0 -> {opt}",
          r["done"] and r["identity"] and r["best"] == opt and r.get("witness_hits_independent") == opt, r)
r = run(6, 233)
check("B proof n=6 at threshold 233 (production)", r["done"] and r["identity"] and r["best"] == 233, r)
r = run(5, 120)
check("B proof n=5 at threshold 120 (production)", r["done"] and r["identity"] and r["best"] == 120, r)

# ---------------------------------------------------------------- C: arbitrary prices at n=5
CP = "build/astra;build/dump"
for spec in ("2,2", "0,0", "1,1", "3,3", "3,1", "1,3", "4,2", "2,4", "5,0", "2,2:1,3", "1,3:3,1", "3,1:0,2"):
    tdir = HERE / "tables" / ("n5_" + spec.replace(",", "_").replace(":", "x"))
    if not (tdir / "geo.txt").exists():
        subprocess.run(["java", "-Xmx1g", "-XX:+UseSerialGC", "-cp", CP, "TableDump3", "5", str(tdir), spec, spec],
                       cwd=HERE, check=True, capture_output=True)
    r = run(5, 119, tables=str(tdir))
    check(f"C n=5 prices {spec:8s} from 119 finds 120",
          r["done"] and r["identity"] and r["best"] == 120 and r.get("witness_hits_independent") == 120, r)

say(f"# verify_small: {'ALL PASS' if not fails else 'FAILED: ' + ', '.join(fails)}")
sys.exit(1 if fails else 0)
