"""Rectangle-reset labels and per-cell inputs for new PyTorch training runs.

Use make_batch(n, [(col, flat), ...], device) for [batch, 4+n*n, 15] features
and raw L targets. The layout fits ResetNet's projection, but channel meanings
differ, so train new weights. RepeatHead consumes [batch, sequence, d_model]
hidden states and predicts log(1+L) from the SIZE token.
"""
from __future__ import annotations

from dataclasses import dataclass

import torch
from torch import nn
from torch.nn import functional as F

if __package__:
    from .model import PREFIX_LEN, build_geom_features
else:
    from model import PREFIX_LEN, build_geom_features


CHANNELS = ("visit_parity", "flip_parity_before_first", "down", "up",
            "right", "left", "rectangle")


@dataclass(frozen=True)
class Reset:
    hits: int
    first: int = 0       # zero-based bounce indices, valid when length > 0
    second: int = 0
    length: int = 0
    mask: int = 0

    @property
    def bridge(self) -> int:
        return self.second - self.first - self.length

    @property
    def score(self) -> int:
        return 2 * self.length + self.bridge


def is_rectangle(mask: int, n: int) -> bool:
    if mask.bit_count() != 4:
        return False
    rows, cols = set(), set()
    while mask:
        bit = mask & -mask
        row, col = divmod(bit.bit_length() - 1, n)
        rows.add(row)
        cols.add(col)
        mask ^= bit
    return len(rows) == len(cols) == 2


def trace(n: int, col: int, flat: str) -> tuple[Reset, torch.Tensor]:
    """Return the best non-overlapping replay and [n*n, 7] CPU features.

    Count all cell arrivals (including empty cells) for parity and incoming
    direction fractions. Only mirror hits advance the repeat indices or flip
    a bit. Both XOR snapshots are taken immediately before reflection.
    """
    if not 0 <= col < n or len(flat) != n*n or set(flat) - set("./\\"):
        raise ValueError("Invalid board or entry column")
    grid = list(flat)
    incoming = [[0] * 4 for _ in flat]
    arrivals: dict[tuple[int, int], list[int]] = {}
    cells, states, pairs = [], [], []
    row, dr, dc, flips = 0, 1, 0, 0
    while 0 <= row < n and 0 <= col < n:
        pos = row*n + col
        direction = {(1, 0): 0, (-1, 0): 1, (0, 1): 2, (0, -1): 3}[dr, dc]
        incoming[pos][direction] += 1
        mirror = grid[pos]
        if mirror != ".":
            j = len(cells)
            for i in arrivals.get((pos, direction ^ 1), ()):
                diff = states[i] ^ flips
                if diff & (1 << pos) and is_rectangle(diff, n):
                    pairs.append((i, j, diff))
            arrivals.setdefault((pos, direction), []).append(j)
            cells.append(pos)
            states.append(flips)
            flips ^= 1 << pos
            if mirror == "\\":
                dr, dc = dc, dr
                grid[pos] = "/"
            else:
                dr, dc = -dc, -dr
                grid[pos] = "\\"
        row += dr
        col += dc

    best = Reset(len(cells))
    for i, j, diff in pairs:
        length = 1
        while i + length < j and j + length < len(cells) and cells[i+length] == cells[j+length]:
            length += 1
        # Same tie order as Java: best span, longest replay, earliest
        # second arrival. For fixed span, length and j, i is unique.
        if length >= 2 and (j-i+length, length) > (best.score, best.length):
            best = Reset(len(cells), i, j, length, diff)

    before = states[best.first] if best.length else 0
    features = []
    for pos, counts in enumerate(incoming):
        total = sum(counts)
        features.append([total % 2, (before >> pos) & 1,
                         *(count / max(total, 1) for count in counts),
                         (best.mask >> pos) & 1])
    return best, torch.tensor(features, dtype=torch.float32)


def make_batch(n: int, boards: list[tuple[int, str]], device="cpu"):
    """Combine the project's eight geometry channels with the seven above."""
    geometry = {}
    batch, lengths = [], []
    for col, flat in boards:
        if col not in geometry:
            geometry[col] = build_geom_features(n, col, torch.device("cpu"))
        reset, features = trace(n, col, flat)
        padded = F.pad(features, (0, 0, PREFIX_LEN, 0))
        batch.append(torch.cat((geometry[col], padded), dim=-1))
        lengths.append(reset.length)
    return torch.stack(batch).to(device), torch.tensor(lengths, device=device, dtype=torch.float32)


class RepeatHead(nn.Module):
    """Auxiliary regression head for a transformer with a global SIZE token."""

    def __init__(self, d_model: int):
        super().__init__()
        self.proj = nn.Linear(d_model, 1)

    def forward(self, hidden: torch.Tensor) -> torch.Tensor:
        return self.proj(hidden[:, 0]).squeeze(-1)

    def loss(self, hidden: torch.Tensor, lengths: torch.Tensor) -> torch.Tensor:
        return F.smooth_l1_loss(self(hidden).float(), lengths.log1p())
