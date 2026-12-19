"""Exhaustively check the rebased table and compute its growth bound."""
from pathlib import Path
import sys

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parent))
import verify

verify.prepare(root / (sys.argv[1] if len(sys.argv) > 1 else "int_l2_2.3127.json"))
# Keep the fast verifier's compiler inputs and temporary build under sol_rect.
verify.here = root
count, *flat = verify.fast("clipped.cpp")
height, width = len(verify.shape), len(verify.shape[0])
assert len(flat) == height * width
caps = [flat[i:i+width] for i in range(0, len(flat), width)]
assert count >= len(verify.ports) * 3 ** len(verify.cells)
b = verify.b
weights = [b / (b - 1), *(b ** i for i in range(1, height))]
M = sum(weights[i] * caps[i][j] * weights[j] for i in range(height) for j in range(width))
C = 2 * M / (verify.delta * b * (1 + b))
print("transitions", count, "caps", caps)
print("M", M, "C", C, "C decimal", float(C))

