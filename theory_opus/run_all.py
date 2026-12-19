"""Run the whole pipeline (every step is light: the slowest is the ~1 minute 3x3 LP) and save each
script's output to logs/<script>.txt.  Usage:  python run_all.py [script.py ...]"""
import os, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOGS = HERE / "logs"
SCRIPTS = ["percell_bound.py", "make_certificates.py", "tight_k3.py", "verify_certificates.py",
           "critical_cycles.py", "global_bound.py", "final_constants.py", "recurrence_growth.py"]


def main(argv):
    LOGS.mkdir(exist_ok=True)
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    ok = True
    for name in argv[1:] or SCRIPTS:
        t = time.time()
        r = subprocess.run([sys.executable, name], cwd=HERE, env=env, capture_output=True,
                           text=True, encoding="utf-8")
        dt = time.time() - t
        text = f"$ python {name}\n{r.stdout}"
        if r.stderr:
            text += f"\n[stderr]\n{r.stderr}"
        text += f"\n[exit code {r.returncode}, {dt:.1f} s]\n"
        (LOGS / f"{Path(name).stem}.txt").write_text(text, encoding="utf-8")
        print(f"{name:26s} exit {r.returncode}   {dt:6.1f} s", flush=True)
        ok &= r.returncode == 0
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
