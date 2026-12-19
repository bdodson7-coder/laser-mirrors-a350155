"""Joint numerical search using the 14-cell L and 15-cell near-square."""
import ctypes as ct
import json
import os
import random
import sys
import time
from pathlib import Path

if os.name == "nt":
    ct.windll.kernel32.SetPriorityClass(ct.c_void_p(-1), 64)
for variable in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ[variable] = "1"

import numpy as np
from scipy.optimize._highspy import _core as hs
from scipy.sparse import csr_matrix


class Window:
    def __init__(self, shape, dll, cache):
        self.shape = shape.split("/")
        size = len(self.shape)
        cells = [(r, c) for r in range(size) for c in range(size)
                 if self.shape[r][c] == "1"]
        transposed = [cells.index((c, r)) for r, c in cells]
        mask = sum(1 << (r * size + c) for r, c in cells)
        state_count = 1 << len(cells)
        self.pool = [s for s in range(state_count)
                     if s <= sum((s >> i & 1) << j for i, j in enumerate(transposed))]
        random.Random(47).shuffle(self.pool)
        self.pool.remove(state_count - 1)
        self.pool.insert(0, state_count - 1)
        self.oracle = ct.CDLL(str(Path(dll).resolve()))
        features = np.zeros((20000, 8), np.int32)
        self.width = self.oracle.setup(size, size, mask, 1, 2, ct.c_void_p(features.ctypes.data))
        self.keys = features[:self.width].tolist()
        self.cache = np.load(cache)
        self.buffer = np.zeros((768, self.width), np.int32)
        self.loaded = 0

    def cuts(self, weights, step, limit):
        while self.loaded < min(limit, len(self.pool)):
            self.oracle.add(self.pool[self.loaded])
            self.loaded += 1
        count = self.oracle.cuts(ct.c_void_p(weights.ctypes.data), len(self.buffer),
                                 ct.c_void_p(self.buffer.ctypes.data),
                                 step * 61 % self.loaded, self.loaded, ct.c_double(3e-7))
        return np.unique(self.buffer[:count], axis=0)


windows = [
    Window("1110/1111/1111/0111", "../cut.dll", "../l2.npy"),
    Window("1111/1111/1111/1110", "cut_second.dll", "../1111-1111-1111-11102.npy"),
]
keys = windows[0].keys + windows[1].keys
groups = {}
for index, key in enumerate(keys):
    if key[-1] != 2:
        groups.setdefault(tuple(key[3:]), []).append(index)
base = float(sys.argv[1])
seconds = float(sys.argv[2])
dimension = sum(len(group) - 1 for group in groups.values())
depths = [key[1] + key[2] for key in keys]
vectors = np.zeros((len(keys), dimension))
offset = np.zeros(len(keys))
column = 0
for key, indices in groups.items():
    pivot = max(indices, key=depths.__getitem__)
    if key[0] == -1:
        offset[pivot] = 1
    for index in indices:
        if index != pivot:
            vectors[index, column] = 1
            vectors[pivot, column] = -base ** (depths[index] - depths[pivot])
            column += 1

model = hs._Highs()
model.setOptionValue("output_flag", False)
model.setOptionValue("threads", 1)
model.setOptionValue("presolve", "off")
model.setOptionValue("simplex_iteration_limit", 18000)
model.setOptionValue("primal_feasibility_tolerance", 1e-7)
model.setOptionValue("dual_feasibility_tolerance", 1e-7)
n = 2 * dimension
model.addCols(n, np.ones(n), np.zeros(n), np.full(n, 1e5), 0, [], [], [])
row_count = 0


def add(rows, block):
    global row_count
    if not len(rows):
        return
    matrix = rows @ vectors[block]
    sparse = csr_matrix(np.hstack([matrix, -matrix]))
    model.addRows(len(rows), np.full(len(rows), -np.inf), -rows @ offset[block],
                  sparse.nnz, sparse.indptr, sparse.indices, sparse.data)
    row_count += len(rows)


split = windows[0].width
blocks = (slice(0, split), slice(split, len(keys)))
for window, block in zip(windows, blocks):
    add(window.cache, block)
start = time.monotonic()
limit = 1200
for step in range(500):
    elapsed = time.monotonic() - start
    if elapsed > seconds:
        print("timeout", elapsed, flush=True)
        break
    model.run()
    status = model.getModelStatus()
    if status != hs.HighsModelStatus.kOptimal:
        print(step, status, flush=True)
        break
    solution = np.asarray(model.getSolution().col_value)
    weights = vectors @ (solution[:dimension] - solution[dimension:]) + offset
    if solution.sum() > 400000:
        print(step, "large", solution.sum(), flush=True)
        break
    new = [window.cuts(weights[block], step, limit)
           for window, block in zip(windows, blocks)]
    print(round(time.monotonic() - start, 2), step, limit, row_count,
          [len(rows) for rows in new], round(solution.sum(), 3), flush=True)
    if not any(len(rows) for rows in new):
        if all(window.loaded == len(window.pool) for window in windows):
            for index, (window, block) in enumerate(zip(windows, blocks)):
                data = [base, window.shape, True, [[k, x] for k, x in zip(window.keys, weights[block])
                                                   if abs(x) > 1e-10]]
                Path(f"combined_{base}_{index}.json").write_text(json.dumps(data))
            break
        limit *= 2
        continue
    if step % 6 == 5 and row_count > 3400:
        info = model.getSolution().row_value
        upper = model.getLp().row_upper_
        slack = np.asarray(info) - np.asarray(upper)
        order = np.argpartition(slack, row_count - 2800)
        remove = np.sort(order[:row_count - 2800]).astype(np.int32)
        model.deleteRows(len(remove), remove)
        row_count -= len(remove)
    for rows, block in zip(new, blocks):
        if len(rows) > 110:
            violation = rows @ weights[block] / rows.sum(1)
            rows = rows[np.argsort(violation)[-110:]]
        add(rows, block)
