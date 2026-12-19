"""Replay the published board and check the recorded run summary with Python 3."""
import json
from pathlib import Path

root = Path(__file__).resolve().parent
entry, *rows = (root / "records/board_7x7_472_raw.txt").read_text().splitlines()
if entry != "V" or len(rows) != 7 or any(len(row) != 7 or set(row) - set("./\\") for row in rows):
    raise ValueError("Expected a 7x7 board with entry from above")
board = list(map(list, rows))
r = c = dc = hits = visits = 0
dr = 1
while 0 <= r < 7 and 0 <= c < 7:
    visits += 1
    if visits > 543:
        raise ValueError("Unexpected path length")
    mirror = board[r][c]
    if mirror != ".":
        sign = 1 if mirror == "\\" else -1
        dr, dc = sign * dc, sign * dr
        board[r][c] = "/" if sign == 1 else "\\"
        hits += 1
    r += dr
    c += dc
if (hits, visits, r, c) != (472, 543, 7, 0):
    raise ValueError((hits, visits, r, c))
print("Board replay passed: 472 hits in 543 visits, exit below column 0.")
log = root / "proof_opus_gpu_v2/logs/n7_472_full_v2.txt"
result = json.loads(log.read_text().splitlines()[-1])
for key, expected in dict(n=7, init=472, done=True, best=472, identity=True, nodes=40834053437991).items():
    if result[key] != expected:
        raise ValueError(key)
print("Saved log summary matches. This does not rerun the GPU search.")
