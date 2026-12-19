"""
MirrorGPT: A compact, 2D-geometry-aware autoregressive Transformer for OEIS A350155
(Laser and Flipping Mirrors), designed for PatternBoost self-improvement.

Sequence layout for an n x n board:
  Token 0: [SIZE_n]   (board size n in 4..12)
  Token 1: [TIER_t]   (score quality tier: 0=top 1%, 1=top 5%, 2=top 20%, 3=other)
  Token 2: [COL_c]    (laser entry column 0..n-1)
  Tokens 3 .. 3+n*n-1: board cells in row-major order, each in {'.', '\\', '/'}

Each cell position also receives rich 2D geometric embeddings:
  - row index r, col index c
  - normalized (r/(n-1), c/(n-1))
  - distance to nearest border (helps learn concentric / boundary-frame patterns!)
  - signed diagonal offsets (r-c, r+c-(n-1)) (helps learn diagonal mirror chains!)
  - relative column offset from laser entry column (c - entry_col)
"""

from __future__ import annotations
import math
import torch
import torch.nn as nn
import torch.nn.functional as F

# Vocabulary layout
TOK_EMPTY = 0   # '.'
TOK_BACK = 1    # '\'
TOK_FWD = 2     # '/'

SIZE_BASE = 3        # sizes 1..16 -> tokens 3..18
TIER_BASE = 19       # tiers 0..3  -> tokens 19..22 (0 = best)
COL_BASE = 23        # cols 0..15  -> tokens 23..38
DENS_BASE = 39       # density buckets 0..3 -> tokens 39..42 (0=sparse, 1=med-sparse, 2=med-dense, 3=dense)
VOCAB_SIZE = 43
PREFIX_LEN = 4       # [SIZE, TIER, DENS, COL]

CHAR_TO_TOK = {".": TOK_EMPTY, "\\": TOK_BACK, "/": TOK_FWD}
TOK_TO_CHAR = {TOK_EMPTY: ".", TOK_BACK: "\\", TOK_FWD: "/"}


def count_mirrors(board_str: str) -> int:
    return len(board_str) - board_str.count(".")


def density_bucket(board_str: str, n: int) -> int:
    frac = count_mirrors(board_str) / float(n * n)
    if frac <= 0.56:
        return 0  # Sparse (<=27 mirrors on 7x7)
    if frac <= 0.70:
        return 1  # Med-Sparse (28..34 mirrors on 7x7)
    if frac <= 0.82:
        return 2  # Med-Dense (35..40 mirrors on 7x7)
    return 3      # Dense/Packed (41..49 mirrors on 7x7)


def encode_board(n: int, col: int, board_str: str, tier: int = 0, dens: int | None = None) -> list[int]:
    if dens is None:
        dens = density_bucket(board_str, n)
    tokens = [SIZE_BASE + (n - 1), TIER_BASE + tier, DENS_BASE + dens, COL_BASE + col]
    tokens.extend(CHAR_TO_TOK[ch] for ch in board_str)
    return tokens


def decode_board(tokens: list[int], n: int) -> str:
    return "".join(TOK_TO_CHAR[t] for t in tokens[PREFIX_LEN : PREFIX_LEN + n * n])


def flip_horizontal(n: int, col: int, board_str: str) -> tuple[int, str]:
    """Exact horizontal mirror symmetry: flips columns AND swaps '\\' <-> '/'."""
    out = []
    for r in range(n):
        row = board_str[r * n : (r + 1) * n][::-1]
        for ch in row:
            if ch == "\\":
                out.append("/")
            elif ch == "/":
                out.append("\\")
            else:
                out.append(".")
    return (n - 1 - col), "".join(out)


def build_geom_features(n: int, col: int, device: torch.device) -> torch.Tensor:
    """
    Returns [seq_len, 8] float geometric features for sequence length PREFIX_LEN + n*n.
    Prefix tokens (0..PREFIX_LEN-1) get zero geometric features; cell tokens get 2D board geometry.
    """
    seq_len = PREFIX_LEN + n * n
    feats = torch.zeros((seq_len, 8), dtype=torch.float32, device=device)
    denom = max(1.0, float(n - 1))
    half = denom / 2.0
    for idx in range(n * n):
        r = idx // n
        c = idx % n
        rn = r / denom
        cn = c / denom
        border_dist = min(r, c, n - 1 - r, n - 1 - c) / max(1.0, half)
        diag_main = (r - c) / denom
        diag_anti = (r + c - denom) / denom
        center_r = (r - half) / max(1.0, half)
        center_c = (c - half) / max(1.0, half)
        rel_col = (c - col) / denom
        feats[PREFIX_LEN + idx, 0] = rn
        feats[PREFIX_LEN + idx, 1] = cn
        feats[PREFIX_LEN + idx, 2] = border_dist
        feats[PREFIX_LEN + idx, 3] = diag_main
        feats[PREFIX_LEN + idx, 4] = diag_anti
        feats[PREFIX_LEN + idx, 5] = center_r
        feats[PREFIX_LEN + idx, 6] = center_c
        feats[PREFIX_LEN + idx, 7] = rel_col
    return feats


class CausalSelfAttention(nn.Module):
    def __init__(self, d_model: int, n_heads: int, dropout: float):
        super().__init__()
        assert d_model % n_heads == 0
        self.n_heads = n_heads
        self.head_dim = d_model // n_heads
        self.qkv = nn.Linear(d_model, 3 * d_model)
        self.proj = nn.Linear(d_model, d_model)
        self.dropout = dropout

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        B, T, C = x.shape
        qkv = self.qkv(x).view(B, T, 3, self.n_heads, self.head_dim)
        q, k, v = qkv.unbind(dim=2)
        q = q.transpose(1, 2)
        k = k.transpose(1, 2)
        v = v.transpose(1, 2)
        out = F.scaled_dot_product_attention(
            q, k, v,
            dropout_p=self.dropout if self.training else 0.0,
            is_causal=True,
        )
        out = out.transpose(1, 2).contiguous().view(B, T, C)
        return self.proj(out)


class TransformerBlock(nn.Module):
    def __init__(self, d_model: int, n_heads: int, dropout: float):
        super().__init__()
        self.ln1 = nn.LayerNorm(d_model)
        self.attn = CausalSelfAttention(d_model, n_heads, dropout)
        self.ln2 = nn.LayerNorm(d_model)
        self.mlp = nn.Sequential(
            nn.Linear(d_model, 4 * d_model),
            nn.GELU(),
            nn.Linear(4 * d_model, d_model),
            nn.Dropout(dropout),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = x + self.attn(self.ln1(x))
        x = x + self.mlp(self.ln2(x))
        return x


class MirrorGPT(nn.Module):
    def __init__(
        self,
        d_model: int = 192,
        n_heads: int = 6,
        n_layers: int = 6,
        dropout: float = 0.1,
        max_seq_len: int = 160,
    ):
        super().__init__()
        self.d_model = d_model
        self.n_heads = n_heads
        self.n_layers = n_layers
        self.tok_emb = nn.Embedding(VOCAB_SIZE, d_model)
        self.pos_emb = nn.Embedding(max_seq_len, d_model)
        self.geom_proj = nn.Linear(8, d_model)
        self.drop = nn.Dropout(dropout)
        self.blocks = nn.ModuleList(
            [TransformerBlock(d_model, n_heads, dropout) for _ in range(n_layers)]
        )
        self.ln_f = nn.LayerNorm(d_model)
        self.head = nn.Linear(d_model, 3)  # predicts next board cell in {., \, /}

        self.apply(self._init_weights)

    def _init_weights(self, module: nn.Module) -> None:
        if isinstance(module, nn.Linear):
            nn.init.normal_(module.weight, mean=0.0, std=0.02)
            if module.bias is not None:
                nn.init.zeros_(module.bias)
        elif isinstance(module, nn.Embedding):
            nn.init.normal_(module.weight, mean=0.0, std=0.02)

    def forward(self, tokens: torch.Tensor, geom: torch.Tensor) -> torch.Tensor:
        """
        tokens: [B, T] long
        geom:   [B, T, 8] float
        returns logits over the 3 cell types [B, T, 3]
        """
        B, T = tokens.shape
        pos = torch.arange(T, device=tokens.device).unsqueeze(0)
        x = self.tok_emb(tokens) + self.pos_emb(pos) + self.geom_proj(geom)
        x = self.drop(x)
        for blk in self.blocks:
            x = blk(x)
        x = self.ln_f(x)
        return self.head(x)

    def compute_loss(
        self, tokens: torch.Tensor, geom: torch.Tensor, label_smoothing: float = 0.05
    ) -> torch.Tensor:
        """
        Predict cell tokens PREFIX_LEN..T-1 from positions (PREFIX_LEN-1)..T-2.
        """
        logits = self.forward(tokens[:, :-1], geom[:, :-1, :])  # [B, T-1, 3]
        cell_logits = logits[:, PREFIX_LEN - 1 :, :].contiguous()
        cell_targets = tokens[:, PREFIX_LEN:].contiguous()
        return F.cross_entropy(
            cell_logits.view(-1, 3), cell_targets.view(-1), label_smoothing=label_smoothing
        )

    @torch.no_grad()
    def sample_boards(
        self,
        n: int,
        cols: list[int],
        tier: int = 0,
        dens_buckets: list[int] | None = None,
        temperature: float = 1.0,
        batch_size: int = 256,
        device: torch.device | None = None,
    ) -> list[tuple[int, str]]:
        """Generate len(cols) brand-new n x n boards on GPU."""
        self.eval()
        if device is None:
            device = next(self.parameters()).device
        if dens_buckets is None:
            dens_buckets = [3] * len(cols)

        geom_cache = {c: build_geom_features(n, c, device) for c in set(cols)}
        results: list[tuple[int, str]] = []
        total = len(cols)
        seq_len = PREFIX_LEN + n * n

        for start in range(0, total, batch_size):
            chunk_cols = cols[start : start + batch_size]
            chunk_dens = dens_buckets[start : start + batch_size]
            B = len(chunk_cols)
            seq = torch.empty((B, seq_len), dtype=torch.long, device=device)
            seq[:, 0] = SIZE_BASE + (n - 1)
            seq[:, 1] = TIER_BASE + tier
            for i, (c, d) in enumerate(zip(chunk_cols, chunk_dens)):
                seq[i, 2] = DENS_BASE + d
                seq[i, 3] = COL_BASE + c

            geom = torch.stack([geom_cache[c] for c in chunk_cols], dim=0)
            use_amp = device.type == "cuda"

            with torch.amp.autocast("cuda", dtype=torch.float16, enabled=use_amp):
                for t in range(PREFIX_LEN, seq_len):
                    logits = self.forward(seq[:, :t], geom[:, :t, :])[:, -1, :].float()
                    if temperature != 1.0:
                        logits = logits / max(1e-5, temperature)
                    probs = F.softmax(logits, dim=-1)
                    next_tok = torch.multinomial(probs, num_samples=1).squeeze(-1)
                    seq[:, t] = next_tok

            seq_cpu = seq.cpu().tolist()
            for i, c in enumerate(chunk_cols):
                results.append((c, decode_board(seq_cpu[i], n)))

        return results
