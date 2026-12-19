"""
MirrorInfiller: Trace-Guided Bidirectional 2D Transformer for Neural Large-Neighborhood Search (LNS)
on OEIS A350155 (Laser and Flipping Mirrors).

Unlike left-to-right MirrorGPT, MirrorInfiller:
  1. Uses full bidirectional self-attention with learnable 2D optical ray biases
     (same-row, same-column, and adjacent-cell attention biases).
  2. Receives per-cell laser trajectory telemetry (hit density, first/last visit timing,
     unused-cell flag, and exact laser exit / "leak" location).
  3. Rewrites masked 6-16 cell regions (3x3/4x4 blocks, leak-tail regions, or random subsets)
     using iterative MaskGIT / discrete-diffusion unmasking so edited mirrors coordinate.
"""

from __future__ import annotations
import math
import random
import torch
import torch.nn as nn
import torch.nn.functional as F

from model import (
    CHAR_TO_TOK,
    TOK_TO_CHAR,
    build_geom_features,
    density_bucket,
    flip_horizontal,
)

# Vocabulary for bidirectional masked infiller
TOK_EMPTY = 0
TOK_BACK = 1
TOK_FWD = 2
TOK_MASK = 3
SIZE_BASE = 4        # sizes 1..16 -> 4..19
TIER_BASE = 20       # tiers 0..3  -> 20..23
DENS_BASE = 24       # dens 0..3   -> 24..27
COL_BASE = 28        # cols 0..15  -> 28..43
INF_VOCAB_SIZE = 44
PREFIX_LEN = 4       # [SIZE, TIER, DENS, COL]


def trace_board_py(n: int, col: int, board_str: str) -> tuple[int, list[list[float]], list[int]]:
    """
    Simulate the laser on (n, col, board_str) and return:
      - total_hits: int
      - trace_feats: [n*n, 6] float features per cell:
          [hit_norm, first_visit, last_visit, is_exit, parity, is_visited]
      - visit_order: list of interior cell indices visited in chronological order (for leak-tail masking)
    """
    N = n * n
    g = [0 if ch == "." else (1 if ch == "\\" else 2) for ch in board_str]
    orig = g[:]
    cell_hits = [0] * N
    first_step = [-1] * N
    last_step = [-1] * N
    visit_order: list[int] = []

    r, c, dr, dc = 0, col, 1, 0
    step = 0
    total_hits = 0
    last_cell = -1
    while 0 <= r < n and 0 <= c < n:
        idx = r * n + c
        last_cell = idx
        visit_order.append(idx)
        if first_step[idx] < 0:
            first_step[idx] = step
        last_step[idx] = step
        v = g[idx]
        if v == 1:
            dr, dc = dc, dr
            g[idx] = 2
            cell_hits[idx] += 1
            total_hits += 1
        elif v == 2:
            dr, dc = -dc, -dr
            g[idx] = 1
            cell_hits[idx] += 1
            total_hits += 1
        r += dr
        c += dc
        step += 1

    denom_hits = math.log1p(max(1, total_hits))
    denom_steps = float(max(1, step))
    feats: list[list[float]] = []
    for idx in range(N):
        visited = 1.0 if first_step[idx] >= 0 else 0.0
        hit_norm = math.log1p(cell_hits[idx]) / denom_hits if cell_hits[idx] > 0 else 0.0
        f_vis = (first_step[idx] / denom_steps) if visited else 0.0
        l_vis = (last_step[idx] / denom_steps) if visited else 0.0
        is_exit = 1.0 if idx == last_cell else 0.0
        parity = 1.0 if (orig[idx] != g[idx]) else 0.0
        feats.append([hit_norm, f_vis, l_vis, is_exit, parity, visited])
    return total_hits, feats, visit_order


def sample_mask_indices(
    n: int,
    visit_order: list[int],
    rng: random.Random,
    strategy: str | None = None,
) -> list[int]:
    """
    Choose 6..16 interior cell indices to mask using 3 complementary strategies:
      - 'block': 3x3 or 4x4 spatial window (9..16 cells)
      - 'leak':  the final cells visited before the laser escaped + neighbors (6..12 cells)
      - 'rand':  random cells across the board (6..14 cells)
    """
    N = n * n
    if strategy is None:
        u = rng.random()
        strategy = "block" if u < 0.42 else ("leak" if u < 0.77 else "rand")

    if strategy == "block":
        k = 3 if rng.random() < 0.65 else 4
        r0 = rng.randrange(0, n - k + 1)
        c0 = rng.randrange(0, n - k + 1)
        return [(r0 + dr) * n + (c0 + dc) for dr in range(k) for dc in range(k)]

    if strategy == "leak" and visit_order:
        # Take the last 6..12 distinct cells visited right before the laser leaked out
        target_k = rng.randint(6, 12)
        seen = set()
        cells: list[int] = []
        for idx in reversed(visit_order):
            if idx not in seen:
                seen.add(idx)
                cells.append(idx)
                if len(cells) >= target_k:
                    break
        # Occasionally include 1-2 cold/unvisited neighbors of the exit cell
        if len(cells) < target_k:
            unvisited = [i for i in range(N) if i not in seen]
            rng.shuffle(unvisited)
            cells.extend(unvisited[: target_k - len(cells)])
        return cells

    k = rng.randint(6, 14)
    return rng.sample(range(N), k)


def build_ray_rel_matrix(n: int, device: torch.device) -> torch.Tensor:
    """
    Returns [seq_len, seq_len] long relation IDs for 2D optical ray attention bias:
      0 = prefix / general
      1 = self
      2 = adjacent (Manhattan distance 1)
      3 = same row (horizontal laser ray!)
      4 = same col (vertical laser ray!)
      5 = same diagonal (45-deg mirror corridor!)
    """
    seq_len = PREFIX_LEN + n * n
    rel = torch.zeros((seq_len, seq_len), dtype=torch.long, device=device)
    for i in range(n * n):
        ri, ci = i // n, i % n
        pi = PREFIX_LEN + i
        for j in range(n * n):
            rj, cj = j // n, j % n
            pj = PREFIX_LEN + j
            if i == j:
                rel[pi, pj] = 1
            elif abs(ri - rj) + abs(ci - cj) == 1:
                rel[pi, pj] = 2
            elif ri == rj:
                rel[pi, pj] = 3
            elif ci == cj:
                rel[pi, pj] = 4
            elif abs(ri - rj) == abs(ci - cj):
                rel[pi, pj] = 5
    return rel


class BidirectionalRayAttention(nn.Module):
    def __init__(self, d_model: int, n_heads: int, dropout: float):
        super().__init__()
        assert d_model % n_heads == 0
        self.n_heads = n_heads
        self.head_dim = d_model // n_heads
        self.qkv = nn.Linear(d_model, 3 * d_model)
        self.proj = nn.Linear(d_model, d_model)
        self.rel_bias = nn.Embedding(6, n_heads)
        self.dropout = dropout

    def forward(self, x: torch.Tensor, rel_mat: torch.Tensor) -> torch.Tensor:
        B, T, C = x.shape
        qkv = self.qkv(x).view(B, T, 3, self.n_heads, self.head_dim)
        q, k, v = qkv.unbind(dim=2)
        q = q.transpose(1, 2)  # [B, H, T, D]
        k = k.transpose(1, 2)
        v = v.transpose(1, 2)
        # [T, T, H] -> [1, H, T, T]
        bias = self.rel_bias(rel_mat).permute(2, 0, 1).unsqueeze(0).to(q.dtype)
        out = F.scaled_dot_product_attention(
            q, k, v,
            attn_mask=bias,
            dropout_p=self.dropout if self.training else 0.0,
            is_causal=False,
        )
        out = out.transpose(1, 2).contiguous().view(B, T, C)
        return self.proj(out)


class InfillerBlock(nn.Module):
    def __init__(self, d_model: int, n_heads: int, dropout: float):
        super().__init__()
        self.ln1 = nn.LayerNorm(d_model)
        self.attn = BidirectionalRayAttention(d_model, n_heads, dropout)
        self.ln2 = nn.LayerNorm(d_model)
        self.mlp = nn.Sequential(
            nn.Linear(d_model, 4 * d_model),
            nn.GELU(),
            nn.Linear(4 * d_model, d_model),
            nn.Dropout(dropout),
        )

    def forward(self, x: torch.Tensor, rel_mat: torch.Tensor) -> torch.Tensor:
        x = x + self.attn(self.ln1(x), rel_mat)
        x = x + self.mlp(self.ln2(x))
        return x


class MirrorInfiller(nn.Module):
    """
    Bidirectional 2D Transformer for Trace-Guided Neural LNS.
    Input per token:
      - token embedding (board cell or [MASK] or prefix token)
      - 2D positional + 8 geometric features + 6 laser-trace physics features
      - 2D optical ray relative attention biases
    """

    def __init__(
        self,
        d_model: int = 192,
        n_heads: int = 6,
        n_layers: int = 6,
        dropout: float = 0.1,
        max_seq_len: int = 160,
    ):
        super().__init__()
        self.tok_emb = nn.Embedding(INF_VOCAB_SIZE, d_model)
        self.pos_emb = nn.Embedding(max_seq_len, d_model)
        self.feat_proj = nn.Linear(14, d_model)  # 8 geom + 6 trace
        self.drop = nn.Dropout(dropout)
        self.blocks = nn.ModuleList(
            [InfillerBlock(d_model, n_heads, dropout) for _ in range(n_layers)]
        )
        self.ln_f = nn.LayerNorm(d_model)
        self.head = nn.Linear(d_model, 3)  # predicts '.', '\', '/'
        self.apply(self._init_weights)

    def _init_weights(self, m: nn.Module) -> None:
        if isinstance(m, nn.Linear):
            nn.init.normal_(m.weight, mean=0.0, std=0.02)
            if m.bias is not None:
                nn.init.zeros_(m.bias)
        elif isinstance(m, nn.Embedding):
            nn.init.normal_(m.weight, mean=0.0, std=0.02)

    def forward(self, tokens: torch.Tensor, feats: torch.Tensor, rel_mat: torch.Tensor) -> torch.Tensor:
        B, T = tokens.shape
        pos = torch.arange(T, device=tokens.device).unsqueeze(0)
        x = self.tok_emb(tokens) + self.pos_emb(pos) + self.feat_proj(feats)
        x = self.drop(x)
        for blk in self.blocks:
            x = blk(x, rel_mat)
        return self.head(self.ln_f(x))

    def compute_masked_loss(
        self,
        masked_tokens: torch.Tensor,
        target_tokens: torch.Tensor,
        mask_bool: torch.Tensor,
        feats: torch.Tensor,
        rel_mat: torch.Tensor,
        label_smoothing: float = 0.05,
    ) -> torch.Tensor:
        logits = self.forward(masked_tokens, feats, rel_mat)  # [B, T, 3]
        sel_logits = logits[mask_bool]
        sel_targets = target_tokens[mask_bool]
        return F.cross_entropy(sel_logits, sel_targets, label_smoothing=label_smoothing)

    @torch.no_grad()
    def infill_batch(
        self,
        n: int,
        parents: list[tuple[int, str, list[list[float]], list[int], int]],
        temperature: float = 1.0,
        steps: int = 4,
        batch_size: int = 256,
        device: torch.device | None = None,
    ) -> list[tuple[int, str, int]]:
        """
        Iterative MaskGIT unmasking on a batch of parent boards.
        Each item in `parents` is (col, board_str, trace_feats_Nx6, mask_indices, target_dens).
        Returns list of (col, repaired_board_str, target_dens).
        """
        self.eval()
        if device is None:
            device = next(self.parameters()).device

        seq_len = PREFIX_LEN + n * n
        rel_mat = build_ray_rel_matrix(n, device)
        geom_cache = {c: build_geom_features(n, c, device) for c in range(n)}
        use_amp = device.type == "cuda"
        results: list[tuple[int, str, int]] = []

        for start in range(0, len(parents), batch_size):
            chunk = parents[start : start + batch_size]
            B = len(chunk)
            toks = torch.empty((B, seq_len), dtype=torch.long, device=device)
            feats = torch.zeros((B, seq_len, 14), dtype=torch.float32, device=device)
            is_masked = torch.zeros((B, seq_len), dtype=torch.bool, device=device)

            for i, (col, bstr, tfeats, mask_idxs, d_req) in enumerate(chunk):
                toks[i, 0] = SIZE_BASE + (n - 1)
                toks[i, 1] = TIER_BASE + 0  # always ask for Tier 0 (elite) repair!
                toks[i, 2] = DENS_BASE + d_req
                toks[i, 3] = COL_BASE + col
                for idx, ch in enumerate(bstr):
                    toks[i, PREFIX_LEN + idx] = CHAR_TO_TOK[ch]
                feats[i, :, :8] = geom_cache[col]
                tf_tensor = torch.tensor(tfeats, dtype=torch.float32, device=device)
                feats[i, PREFIX_LEN:, 8:] = tf_tensor
                for m_idx in mask_idxs:
                    pos = PREFIX_LEN + m_idx
                    toks[i, pos] = TOK_MASK
                    is_masked[i, pos] = True
                    # Mask out hit_norm & parity on masked cells so model matches training distribution
                    feats[i, pos, 8] = 0.0
                    feats[i, pos, 12] = 0.0

            # Iterative unmasking in `steps` rounds so mirrors coordinate with each other
            for s in range(steps):
                if not is_masked.any():
                    break
                with torch.amp.autocast("cuda", dtype=torch.float16, enabled=use_amp):
                    logits = self.forward(toks, feats, rel_mat).float()  # [B, T, 3]
                scaled = logits / max(1e-5, temperature)
                probs = F.softmax(scaled, dim=-1)  # [B, T, 3]

                # Sample candidate tokens for every position
                flat_probs = probs.view(-1, 3)
                sampled = torch.multinomial(flat_probs, num_samples=1).view(B, seq_len)
                conf = probs.gather(-1, sampled.unsqueeze(-1)).squeeze(-1)  # confidence of chosen token

                frac_rem = 1.0 - float(s + 1) / float(steps)
                for i in range(B):
                    m_positions = torch.nonzero(is_masked[i], as_tuple=False).squeeze(-1)
                    if m_positions.numel() == 0:
                        continue
                    if s == steps - 1:
                        choose = m_positions
                    else:
                        n_keep = max(1, int(math.ceil(m_positions.numel() * (1.0 - frac_rem))))
                        # Add tiny Gumbel/random noise to confidence so decoding order varies
                        scores = conf[i, m_positions] + 0.08 * torch.rand_like(conf[i, m_positions])
                        top_idx = torch.topk(scores, k=min(n_keep, m_positions.numel())).indices
                        choose = m_positions[top_idx]
                    toks[i, choose] = sampled[i, choose]
                    is_masked[i, choose] = False

            toks_cpu = toks.cpu().tolist()
            for i, (col, _bstr, _tf, _mi, d_req) in enumerate(chunk):
                repaired = "".join(TOK_TO_CHAR[t] for t in toks_cpu[i][PREFIX_LEN:])
                results.append((col, repaired, d_req))

        return results
