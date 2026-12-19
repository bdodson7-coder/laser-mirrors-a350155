"""Rebase the existing rounded L-window table and check its exact crossing margin."""
import json
from pathlib import Path
import sys

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parent))
import verify

base = sys.argv[1] if len(sys.argv) > 1 else "2.31351"
source = root.parent / (sys.argv[2] if len(sys.argv) > 2 else "int_l2_2.315.json")
original = json.loads(source.read_text())
target = root / f"int_l2_{base}.json"
target.write_text(json.dumps([base, *original[1:]]).replace("], [[", "],\n [["))
assert json.loads(target.read_text())[1:] == original[1:]
verify.prepare(target)
print("delta decimal", float(verify.delta))

