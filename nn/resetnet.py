"""
ResetNet: Dual-Head Loaded-Spring Neural Network for OEIS A350155 (7x7).

Builds directly on Astra's 2L + B Four-Corner-Reset discovery and our 64-bit
Loaded-Spring Scanner:
  1. Computes the exact 49-bit mirror-flip state S(t) along every trajectory and finds
     the longest near-reset span L = hits(t2) - hits(t1) where the laser returns in
     reverse (REV) with <= 8 blocking mirrors (popcount(S(t1) ^ S(t2)) <= 8).
  2. Feeds a 15-channel per-cell representation (8 geometry + 6 laser trace + 1 XOR
     blocking-mirror flag) into a Bidirectional 2D Optical Transformer with ray biases.
  3. Dual-head training:
       - Head 1 (Surgical Editor): infills masked regions biased directly onto the
         exact XOR blocking mirrors + neighbors to snap near-resets from 8 -> 4!
       - Head 2 (Spring Predictor): auxiliary head predicting (best_L, min_diff) so
         the network explicitly learns the physics of mirror resets!
  4. Streams live progress to http://127.0.0.1:8765.
"""

from __future__ import annotations
import argparse
import csv
import math
import random
import time
from pathlib import Path

import numpy as np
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
from infiller import (
    COL_BASE,
    DENS_BASE,
    INF_VOCAB_SIZE,
    PREFIX_LEN,
    SIZE_BASE,
    TIER_BASE,
    TOK_MASK,
    InfillerBlock,
    build_ray_rel_matrix,
    sample_mask_indices,
)
from patternboost import (
    PROJECT_DIR,
    bucket_summary,
    format_board,
    load_existing_history,
    load_plain_best,
    load_pool,
    ref_sim_py,
    run_java_worker,
    save_pool,
    select_diverse_from_items,
    write_live_state,
)


def trace_with_spring(n: int, col: int, board_str: str) -> tuple[int, list[list[float]], list[int], int, int, list[int]]:
    """
    Simulate laser and compute:
      - total_hits
      - feats_Nx7: [hit_norm, first_vis, last_vis, is_exit, parity, is_visited, is_blocker]
      - visit_order
      - best_L (longest REV near-reset span with diff <= 8)
      - best_diff (number of blocking mirrors at best_L, or 9 if none)
      - blocker_cells (list of cell indices in S(t1) ^ S(t2))
    """
    N = n * n
    g = [0 if ch == "." else (1 if ch == "\\" else 2) for ch in board_str]
    orig = g[:]
    cell_hits = [0] * N
    first_step = [-1] * N
    last_step = [-1] * N
    visit_order: list[int] = []

    pos_hist: list[int] = []
    dir_hist: list[int] = []
    hit_hist: list[int] = []
    state_hist: list[int] = []

    r, c, dr, dc = 0, col, 1, 0
    step = 0
    total_hits = 0
    last_cell = -1
    flip_mask = 0

    # Dir encoding: 0=D, 1=U, 2=R, 3=L
    def dir_code(ddr: int, ddc: int) -> int:
        return 0 if ddr == 1 else (1 if ddr == -1 else (2 if ddc == 1 else 3))

    while 0 <= r < n and 0 <= c < n:
        idx = r * n + c
        last_cell = idx
        visit_order.append(idx)
        pos_hist.append(idx)
        dir_hist.append(dir_code(dr, dc))
        hit_hist.append(total_hits)
        state_hist.append(flip_mask)
        if first_step[idx] < 0:
            first_step[idx] = step
        last_step[idx] = step
        v = g[idx]
        if v == 1:
            dr, dc = dc, dr
            g[idx] = 2
            cell_hits[idx] += 1
            flip_mask ^= (1 << idx)
            total_hits += 1
        elif v == 2:
            dr, dc = -dc, -dr
            g[idx] = 1
            cell_hits[idx] += 1
            flip_mask ^= (1 << idx)
            total_hits += 1
        r += dr
        c += dc
        step += 1

    # Fast index by (pos, dir) to find longest REV near-reset span with popcount <= 8
    by_pd: dict[tuple[int, int], list[int]] = {}
    for t_i in range(step):
        by_pd.setdefault((pos_hist[t_i], dir_hist[t_i]), []).append(t_i)

    best_L = 0
    best_diff = 9
    best_xor = 0
    for (p, d), t_list in by_pd.items():
        rev_list = by_pd.get((p, d ^ 1))
        if not rev_list:
            continue
        for t1 in t_list:
            h1 = hit_hist[t1]
            s1 = state_hist[t1]
            for t2 in rev_list:
                if t2 <= t1 + 25:
                    continue
                span = hit_hist[t2] - h1
                if span < best_L:
                    continue
                xm = s1 ^ state_hist[t2]
                diff = xm.bit_count()
                if diff <= 8 and (span > best_L or (span == best_L and diff < best_diff)):
                    best_L = span
                    best_diff = diff
                    best_xor = xm

    blocker_cells = [i for i in range(N) if (best_xor >> i) & 1]
    blocker_set = set(blocker_cells)

    denom_hits = math.log1p(max(1, total_hits))
    denom_steps = float(max(1, step))
    feats: list[list[float]] = []
    # Opus's exact symmetry-center partner-parity channels (UD, 180-rot, LR)!
    parities = [1 if (orig[i] != g[i]) else 0 for i in range(N)]
    for idx in range(N):
        r_i, c_i = idx // n, idx % n
        ud_p = (n - 1 - r_i) * n + c_i
        rot_p = (n - 1 - r_i) * n + (n - 1 - c_i)
        lr_p = r_i * n + (n - 1 - c_i)
        ud_match = 1.0 if parities[idx] == parities[ud_p] else 0.0
        rot_match = 1.0 if parities[idx] == parities[rot_p] else 0.0
        lr_match = 1.0 if parities[idx] == parities[lr_p] else 0.0

        visited = 1.0 if first_step[idx] >= 0 else 0.0
        hit_norm = math.log1p(cell_hits[idx]) / denom_hits if cell_hits[idx] > 0 else 0.0
        f_vis = (first_step[idx] / denom_steps) if visited else 0.0
        l_vis = (last_step[idx] / denom_steps) if visited else 0.0
        is_exit = 1.0 if idx == last_cell else 0.0
        parity = float(parities[idx])
        is_blk = 1.0 if idx in blocker_set else 0.0
        feats.append([hit_norm, f_vis, l_vis, is_exit, parity, visited, is_blk, ud_match, rot_match, lr_match])
    return total_hits, feats, visit_order, best_L, best_diff, blocker_cells


def sample_spring_mask(
    n: int,
    visit_order: list[int],
    blocker_cells: list[int],
    rng: random.Random,
) -> list[int]:
    """
    60% XOR-blocker surgical mask (masks the blocking mismatch mirrors + neighbors!),
    25% 3x3/4x4 spatial block, 15% leak-tail or random.
    """
    N = n * n
    if blocker_cells and rng.random() < 0.60:
        chosen = set(blocker_cells)
        # Add 2..5 orthogonal neighbors of the blocking mirrors to allow coordinated rewiring
        nbrs = []
        for idx in blocker_cells:
            r, c = idx // n, idx % n
            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nr, nc = r + dr, c + dc
                if 0 <= nr < n and 0 <= nc < n:
                    ni = nr * n + nc
                    if ni not in chosen:
                        nbrs.append(ni)
        rng.shuffle(nbrs)
        extra = rng.randint(2, 5)
        for ni in nbrs[:extra]:
            chosen.add(ni)
        out = list(chosen)
        if len(out) > 15:
            out = rng.sample(out, 15)
        return out
    return sample_mask_indices(n, visit_order, rng)


class ResetNet(nn.Module):
    def __init__(self, d_model: int = 192, n_heads: int = 6, n_layers: int = 6, dropout: float = 0.1, max_seq_len: int = 160):
        super().__init__()
        self.tok_emb = nn.Embedding(INF_VOCAB_SIZE, d_model)
        self.pos_emb = nn.Embedding(max_seq_len, d_model)
        self.feat_proj = nn.Linear(18, d_model)  # 8 geom + 7 trace/blocker + 3 partner-parity (UD, 180, LR)
        self.drop = nn.Dropout(dropout)
        self.blocks = nn.ModuleList([InfillerBlock(d_model, n_heads, dropout) for _ in range(n_layers)])
        self.ln_f = nn.LayerNorm(d_model)
        self.cell_head = nn.Linear(d_model, 3)     # Head 1: surgical mirror infilling
        self.spring_head = nn.Linear(d_model, 2)   # Head 2: auxiliary (best_L, best_diff) predictor
        self.apply(self._init_weights)

    def _init_weights(self, m: nn.Module) -> None:
        if isinstance(m, nn.Linear):
            nn.init.normal_(m.weight, mean=0.0, std=0.02)
            if m.bias is not None:
                nn.init.zeros_(m.bias)
        elif isinstance(m, nn.Embedding):
            nn.init.normal_(m.weight, mean=0.0, std=0.02)

    def forward(self, tokens: torch.Tensor, feats: torch.Tensor, rel_mat: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        B, T = tokens.shape
        pos = torch.arange(T, device=tokens.device).unsqueeze(0)
        x = self.tok_emb(tokens) + self.pos_emb(pos) + self.feat_proj(feats)
        x = self.drop(x)
        for blk in self.blocks:
            x = blk(x, rel_mat)
        x = self.ln_f(x)
        cell_logits = self.cell_head(x)
        spring_pred = self.spring_head(x[:, 0, :])  # global pool via [SIZE] prefix token
        return cell_logits, spring_pred

    @torch.no_grad()
    def snap_batch(
        self,
        n: int,
        reqs: list[tuple[int, str, torch.Tensor, list[int], int]],
        temperature: float = 1.0,
        steps: int = 4,
        batch_size: int = 256,
        device: torch.device | None = None,
    ) -> list[tuple[int, str, int]]:
        self.eval()
        if device is None:
            device = next(self.parameters()).device
        seq_len = PREFIX_LEN + n * n
        rel_mat = build_ray_rel_matrix(n, device)
        geom_cache = {c: build_geom_features(n, c, device) for c in range(n)}
        use_amp = device.type == "cuda"
        results: list[tuple[int, str, int]] = []

        for start in range(0, len(reqs), batch_size):
            chunk = reqs[start : start + batch_size]
            B = len(chunk)
            toks = torch.empty((B, seq_len), dtype=torch.long, device=device)
            feats = torch.zeros((B, seq_len, 18), dtype=torch.float32, device=device)
            is_masked = torch.zeros((B, seq_len), dtype=torch.bool, device=device)

            for i, (col, bstr, tf_t, m_idxs, d_req) in enumerate(chunk):
                toks[i, 0] = SIZE_BASE + (n - 1)
                toks[i, 1] = TIER_BASE + 0
                toks[i, 2] = DENS_BASE + d_req
                toks[i, 3] = COL_BASE + col
                for idx, ch in enumerate(bstr):
                    toks[i, PREFIX_LEN + idx] = CHAR_TO_TOK[ch]
                feats[i, :, :8] = geom_cache[col]
                feats[i, PREFIX_LEN:, 8:] = tf_t.to(device)
                for m_idx in m_idxs:
                    pos = PREFIX_LEN + m_idx
                    toks[i, pos] = TOK_MASK
                    is_masked[i, pos] = True
                    feats[i, pos, 8] = 0.0
                    feats[i, pos, 12] = 0.0

            # Vectorized GPU MaskGIT unmasking (20x faster than Python per-row loop!)
            init_counts = is_masked.sum(dim=1).clamp(min=1)
            for s in range(steps):
                if not is_masked.any():
                    break
                with torch.amp.autocast("cuda", dtype=torch.float16, enabled=use_amp):
                    logits, _ = self.forward(toks, feats, rel_mat)
                probs = F.softmax(logits.float() / max(1e-5, temperature), dim=-1)
                sampled = torch.multinomial(probs.view(-1, 3), num_samples=1).view(B, seq_len)
                conf = probs.gather(-1, sampled.unsqueeze(-1)).squeeze(-1)
                if s == steps - 1:
                    toks = torch.where(is_masked, sampled, toks)
                    is_masked.zero_()
                else:
                    # Unmask top fraction of currently masked cells in parallel on GPU
                    noisy_conf = torch.where(is_masked, conf + 0.08 * torch.rand_like(conf), torch.full_like(conf, -1e9))
                    k_step = max(1, int(math.ceil(float(init_counts.max().item()) / float(steps))))
                    top_idx = torch.topk(noisy_conf, k=min(k_step, seq_len), dim=1).indices
                    choose_mask = torch.zeros_like(is_masked)
                    choose_mask.scatter_(1, top_idx, True)
                    choose_mask &= is_masked
                    toks = torch.where(choose_mask, sampled, toks)
                    is_masked &= ~choose_mask

            toks_cpu = toks.cpu().tolist()
            for i, (col, _b, _tf, _mi, d_req) in enumerate(chunk):
                repaired = "".join(TOK_TO_CHAR[t] for t in toks_cpu[i][PREFIX_LEN:])
                results.append((col, repaired, d_req))
        return results


def main() -> None:
    ap = argparse.ArgumentParser(description="ResetNet: Loaded-Spring Neural LNS for OEIS A350155")
    ap.add_argument("--n", type=int, default=7)
    ap.add_argument("--gens", type=int, default=60)
    ap.add_argument("--samples", type=int, default=2000)
    ap.add_argument("--sa-steps", type=int, default=45000)
    ap.add_argument("--epochs", type=int, default=8)
    ap.add_argument("--top-k", type=int, default=2000)
    ap.add_argument("--min-hamming", type=int, default=5)
    ap.add_argument("--threads", type=int, default=6)
    args = ap.parse_args()

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"=== ResetNet (Dual-Head Loaded-Spring Neural LNS) | n={args.n} | {device} ===", flush=True)

    data_dir = PROJECT_DIR / "data"
    ckpt_dir = PROJECT_DIR / "checkpoints"
    res_dir = PROJECT_DIR / "results"
    tmp_dir = PROJECT_DIR / "tmp"
    for d in (data_dir, ckpt_dir, res_dir, tmp_dir):
        d.mkdir(parents=True, exist_ok=True)

    pool_path = data_dir / f"pool_n{args.n}.tsv"
    ckpt_path = ckpt_dir / f"resetnet_v2_parity_n{args.n}.pt"
    hist_path = res_dir / f"nn_history_n{args.n}.csv"
    best_path = res_dir / f"nn_best_n{args.n}.txt"

    pool = load_pool(pool_path)
    model = ResetNet(d_model=192, n_heads=6, n_layers=6, dropout=0.1).to(device)
    print(f"ResetNet parameters: {sum(p.numel() for p in model.parameters()):,}", flush=True)
    if ckpt_path.exists():
        model.load_state_dict(torch.load(ckpt_path, map_location=device, weights_only=True))

    trace_cache: dict[tuple[int, str], tuple[int, torch.Tensor, list[int], int, int, list[int]]] = {}

    def get_trace(col: int, bstr: str):
        tr = trace_cache.get((col, bstr))
        if tr is None:
            h, f7, vord, bL, bD, blks = trace_with_spring(args.n, col, bstr)
            tr = (h, torch.tensor(f7, dtype=torch.float32), vord, bL, bD, blks)
            trace_cache[(col, bstr)] = tr
        return tr

    b_bests, _bc, best_sparse = bucket_summary(pool, args.n)
    gk, global_best = max(pool.items(), key=lambda kv: kv[1])
    plain_best = load_plain_best(res_dir, args.n)
    history, step_offset = load_existing_history(hist_path)
    global_best_board = {"hits": global_best, "col": gk[0], "board": gk[1], "gen": step_offset}
    geom_cpu = {c: build_geom_features(args.n, c, torch.device("cpu")) for c in range(args.n)}
    rel_mat = build_ray_rel_matrix(args.n, device)
    seq_len = PREFIX_LEN + args.n * args.n
    rng = random.Random()
    t_start = time.time()
    cum_evals = 0

    write_live_state(
        res_dir, args.n, "running", step_offset, step_offset + args.gens,
        cum_evals, len(pool), history, global_best_board, None, None, plain_best,
        bucket_bests=b_bests, best_sparse=best_sparse,
    )

    for gen in range(1, args.gens + 1):
        g_t0 = time.time()
        # Rank pool TWO ways: (1) top bounce elites, (2) top loaded springs (high 2*L potential!)
        ranked_hits = sorted(pool.items(), key=lambda kv: kv[1], reverse=True)
        top_elites = select_diverse_from_items(ranked_hits, args.top_k // 2, args.min_hamming)

        # Evaluate spring potential on top 3,500 boards (cached!)
        spring_scored = []
        for (col, bstr), h in ranked_hits[:3500]:
            tr = get_trace(col, bstr)
            bL, bD = tr[3], tr[4]
            pot = (2 * bL - 12 * bD) if bD <= 8 else 0
            if pot >= 150:
                spring_scored.append((((col, bstr), h), pot))
        spring_scored.sort(key=lambda x: x[1], reverse=True)
        top_springs = select_diverse_from_items([x[0] for x in spring_scored], args.top_k // 2, args.min_hamming)

        # Merge training set (50% top elites + 50% top loaded springs!)
        train_items = top_elites + top_springs
        examples = []
        for rank, ((col, bstr), _h) in enumerate(train_items):
            tier = 0 if rank < len(train_items) * 0.15 else (1 if rank < len(train_items) * 0.45 else 2)
            d_tok = density_bucket(bstr, args.n)
            for cc, bb in ((col, bstr), flip_horizontal(args.n, col, bstr)):
                tr = get_trace(cc, bb)
                examples.append((cc, bb, tier, d_tok, tr[1], tr[2], tr[3], tr[4], tr[5]))

        # Pre-stack tensors for fast GPU training
        E = len(examples)
        base_toks = torch.empty((E, seq_len), dtype=torch.long)
        base_feats = torch.zeros((E, seq_len, 18), dtype=torch.float32)
        spring_targets = torch.empty((E, 2), dtype=torch.float32)
        for i, (cc, bb, tier, d_tok, tf_t, _vo, bL, bD, _blk) in enumerate(examples):
            base_toks[i, 0] = SIZE_BASE + (args.n - 1)
            base_toks[i, 1] = TIER_BASE + tier
            base_toks[i, 2] = DENS_BASE + d_tok
            base_toks[i, 3] = COL_BASE + cc
            for idx, ch in enumerate(bb):
                base_toks[i, PREFIX_LEN + idx] = CHAR_TO_TOK[ch]
            base_feats[i, :, :8] = geom_cpu[cc]
            base_feats[i, PREFIX_LEN:, 8:] = tf_t
            spring_targets[i, 0] = math.log1p(bL) / 6.0
            spring_targets[i, 1] = min(9.0, float(bD)) / 9.0

        model.train()
        opt = torch.optim.AdamW(model.parameters(), lr=6e-4, weight_decay=0.02)
        bs = 256
        nb = max(1, (E + bs - 1) // bs)
        sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=max(1, args.epochs * nb), eta_min=6e-5)
        use_amp = device.type == "cuda"
        scaler = torch.amp.GradScaler("cuda", enabled=use_amp)
        order = list(range(E))
        last_loss = 0.0

        for _ep in range(args.epochs):
            rng.shuffle(order)
            ep_l, stp = 0.0, 0
            for start in range(0, E, bs):
                idxs = order[start : start + bs]
                idx_t = torch.tensor(idxs, dtype=torch.long)
                tgt = base_toks[idx_t]
                mtok = tgt.clone()
                ft = base_feats[idx_t].clone()
                stgt = spring_targets[idx_t].to(device, non_blocking=True)
                mbool = torch.zeros((len(idxs), seq_len), dtype=torch.bool)
                for bi, ex_i in enumerate(idxs):
                    m_idxs = sample_spring_mask(args.n, examples[ex_i][5], examples[ex_i][8], rng)
                    for mi in m_idxs:
                        pos = PREFIX_LEN + mi
                        mtok[bi, pos] = TOK_MASK
                        mbool[bi, pos] = True
                        ft[bi, pos, 8] = 0.0
                        ft[bi, pos, 12] = 0.0

                mtok = mtok.to(device, non_blocking=True)
                tgt = tgt.to(device, non_blocking=True)
                mbool = mbool.to(device, non_blocking=True)
                ft = ft.to(device, non_blocking=True)

                opt.zero_grad(set_to_none=True)
                with torch.amp.autocast("cuda", dtype=torch.float16, enabled=use_amp):
                    c_log, s_pred = model.forward(mtok, ft, rel_mat)
                    loss_ce = F.cross_entropy(c_log[mbool], tgt[mbool], label_smoothing=0.05)
                    loss_sp = F.mse_loss(s_pred, stgt)
                    loss = loss_ce + 0.25 * loss_sp
                scaler.scale(loss).backward()
                scaler.unscale_(opt)
                torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
                scaler.step(opt)
                scaler.update()
                sched.step()
                ep_l += float(loss.item())
                stp += 1
            last_loss = ep_l / max(1, stp)
        torch.save(model.state_dict(), ckpt_path)
        t_tr = time.time() - g_t0

        # Build surgical spring-snapping repair requests: 55% top loaded springs + 45% top elites (inc. 472!)
        parent_springs = [k for k, _h in top_springs[:120]]
        parent_elites = [k for k, _h in top_elites[:120]]
        reqs = []
        for _ in range(args.samples):
            use_sp = (rng.random() < 0.55 and parent_springs)
            plist = parent_springs if use_sp else parent_elites
            ri = int((rng.random() ** 1.6) * len(plist))
            col, bstr = plist[min(ri, len(plist) - 1)]
            if rng.random() < 0.5:
                col, bstr = flip_horizontal(args.n, col, bstr)
            tr = get_trace(col, bstr)
            m_idxs = sample_spring_mask(args.n, tr[2], tr[5], rng)
            reqs.append((col, bstr, tr[1], m_idxs, density_bucket(bstr, args.n)))

        t_s0 = time.time()
        n1, n2 = int(args.samples * 0.35), int(args.samples * 0.35)
        repaired = []
        repaired.extend(model.snap_batch(args.n, reqs[:n1], temperature=0.85, steps=4, device=device))
        repaired.extend(model.snap_batch(args.n, reqs[n1 : n1 + n2], temperature=1.10, steps=4, device=device))
        repaired.extend(model.snap_batch(args.n, reqs[n1 + n2 :], temperature=1.40, steps=4, device=device))
        t_s = time.time() - t_s0

        seen = set()
        novel = []
        for col, bstr, _dr in repaired:
            if (col, bstr) not in seen and (col, bstr) not in pool:
                seen.add((col, bstr))
                novel.append((col, bstr))
        if not novel:
            continue

        in_tsv = tmp_dir / f"rn_g{gen}_in.tsv"
        out_tsv = tmp_dir / f"rn_g{gen}_out.tsv"
        with in_tsv.open("w", encoding="utf-8") as f:
            for c, b in novel:
                f.write(f"{c}\t{b}\t0\n")

        run_java_worker(["boost", str(args.n), str(in_tsv), str(out_tsv), str(args.sa_steps), str(args.threads)])

        raw_sc, boost_sc = [], []
        new_rec = False
        best_raw = (-1, 0, "")
        for idx_l, ln in enumerate(out_tsv.read_text(encoding="utf-8").splitlines()):
            rs, bs_s, cs, bstr, evs = ln.strip().split("\t")
            rh, bh, c, ev = int(rs), int(bs_s), int(cs), int(evs)
            raw_sc.append(rh)
            boost_sc.append(bh)
            cum_evals += ev
            if rh > best_raw[0] and idx_l < len(novel):
                best_raw = (rh, novel[idx_l][0], novel[idx_l][1])
            key = (c, bstr)
            if key not in pool or bh > pool[key]:
                pool[key] = bh
            if bh > global_best:
                assert ref_sim_py(bstr, args.n, c) == bh
                global_best = bh
                new_rec = True
                global_best_board = {"hits": bh, "col": c, "board": bstr, "gen": step_offset + gen}
                best_path.write_text(
                    f"n={args.n}\nhits={bh}\ncol={c}\ngen={step_offset + gen}\ncum_evals={cum_evals}\n\n"
                    + format_board(bstr, args.n, c) + "\n",
                    encoding="utf-8",
                )

        save_pool(pool, pool_path, args.n)
        b_bests, _bc, best_sparse = bucket_summary(pool, args.n)
        raw_sorted = sorted(raw_sc, reverse=True)
        boost_sorted = sorted(boost_sc, reverse=True)
        elapsed = time.time() - t_start

        with hist_path.open("a", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow([
                gen, f"{elapsed:.1f}", cum_evals, f"{last_loss:.4f}",
                f"{np.mean(raw_sc):.1f}", f"{np.mean(raw_sorted[:10]):.1f}", raw_sorted[0],
                f"{np.mean(boost_sc):.1f}", f"{np.mean(boost_sorted[:10]):.1f}", boost_sorted[0],
                global_best, len(pool),
            ])
        history.append({
            "step": step_offset + gen, "gen": gen, "elapsed_sec": round(elapsed, 1),
            "cum_evals": cum_evals, "loss": round(last_loss, 4),
            "raw_mean": round(float(np.mean(raw_sc)), 1), "raw_top10": round(float(np.mean(raw_sorted[:10])), 1),
            "raw_max": raw_sorted[0], "boost_mean": round(float(np.mean(boost_sc)), 1),
            "boost_top10": round(float(np.mean(boost_sorted[:10])), 1), "boost_max": boost_sorted[0],
            "global_best": global_best, "pool_size": len(pool),
        })
        write_live_state(
            res_dir, args.n, "running" if gen < args.gens else "done",
            step_offset + gen, step_offset + args.gens, cum_evals, len(pool),
            history, global_best_board,
            {"hits": best_raw[0], "col": best_raw[1], "board": best_raw[2], "gen": step_offset + gen},
            None, plain_best, bucket_bests=b_bests, best_sparse=best_sparse,
        )
        print(
            f"[ResetNet {gen:2d}/{args.gens}] loss={last_loss:.4f} (tr {t_tr:.1f}s, snap {t_s:.1f}s, nov {len(novel)}) | "
            f"RAW: mean={np.mean(raw_sc):.1f} top10={np.mean(raw_sorted[:10]):.1f} max={raw_sorted[0]} | "
            f"BOOST: mean={np.mean(boost_sc):.1f} max={boost_sorted[0]} | NICHES={b_bests} | GLOBAL={global_best}"
            + ("  <<< NEW RECORD!" if new_rec else ""),
            flush=True,
        )
        if new_rec:
            print(format_board(global_best_board["board"], args.n, global_best_board["col"]), flush=True)


if __name__ == "__main__":
    main()
