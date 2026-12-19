"""
PatternBoost training loop for OEIS A350155 (Laser and Flipping Mirrors).

Alternates between:
  1. Global phase (GPU): train MirrorGPT on the highest-scoring boards discovered so far,
     then sample thousands of brand-new candidate boards conditioned on Tier 0 (top 2%).
  2. Local phase (Java): evaluate raw neural-network scores, then locally polish each
     board (short SA + exact 1-opt/2-opt) and merge new discoveries back into the pool.

Usage:
  python nn/patternboost.py --n 6 --gens 12 --seed 4000 --samples 2000 --sa-steps 15000 --threads 4
  python nn/patternboost.py --n 7 --gens 30 --seed 6000 --samples 3000 --sa-steps 30000 --threads 6
"""

from __future__ import annotations
import argparse
import csv
import json
import math
import os
import random
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import torch
from torch.utils.data import DataLoader, TensorDataset

from model import (
    MirrorGPT,
    build_geom_features,
    count_mirrors,
    density_bucket,
    encode_board,
    flip_horizontal,
)

PROJECT_DIR = Path(__file__).resolve().parent.parent


def format_board(board_str: str, n: int, col: int) -> str:
    lines = [" " * col + "V"]
    for r in range(n):
        lines.append(board_str[r * n : (r + 1) * n])
    return "\n".join(lines)


def ref_sim_py(board_str: str, n: int, col: int) -> int:
    """Independent Python verifier (exact OEIS A350155 rules)."""
    g = [0 if ch == "." else (1 if ch == "\\" else 2) for ch in board_str]
    r, c, dr, dc, hits = 0, col, 1, 0, 0
    while 0 <= r < n and 0 <= c < n:
        idx = r * n + c
        v = g[idx]
        if v == 1:
            dr, dc = dc, dr
            g[idx] = 2
            hits += 1
        elif v == 2:
            dr, dc = -dc, -dr
            g[idx] = 1
            hits += 1
        r += dr
        c += dc
    return hits


def run_java_worker(cmd_args: list[str]) -> None:
    cmd = ["java", "-XX:+UseParallelGC", "-cp", str(PROJECT_DIR), "LaserPoolWorker"] + cmd_args
    proc = subprocess.run(cmd, cwd=str(PROJECT_DIR), capture_output=True, text=True)
    if proc.returncode != 0:
        print("Java worker failed:", proc.stderr, file=sys.stderr)
        raise RuntimeError(f"LaserPoolWorker failed with code {proc.returncode}")
    if proc.stdout.strip():
        print("  " + proc.stdout.strip().replace("\n", "\n  "))


def load_pool(pool_path: Path) -> dict[tuple[int, str], int]:
    pool: dict[tuple[int, str], int] = {}
    if not pool_path.exists():
        return pool
    with pool_path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            hits_s, col_s, board_str = line.split("\t")
            key = (int(col_s), board_str)
            h = int(hits_s)
            if key not in pool or h > pool[key]:
                pool[key] = h
    return pool


def save_pool(pool: dict[tuple[int, str], int], pool_path: Path, n: int = 7, max_per_bucket: int = 8000) -> None:
    pool_path.parent.mkdir(parents=True, exist_ok=True)
    buckets: list[list[tuple[tuple[int, str], int]]] = [[], [], [], []]
    for (col, board_str), hits in pool.items():
        buckets[density_bucket(board_str, n)].append(((col, board_str), hits))
    kept: list[tuple[tuple[int, str], int]] = []
    for b in buckets:
        b.sort(key=lambda kv: kv[1], reverse=True)
        kept.extend(b[:max_per_bucket])
    kept.sort(key=lambda kv: kv[1], reverse=True)
    with pool_path.open("w", encoding="utf-8") as f:
        for (col, board_str), hits in kept:
            f.write(f"{hits}\t{col}\t{board_str}\n")


def bucket_summary(pool: dict[tuple[int, str], int], n: int) -> tuple[list[int], list[int], dict | None]:
    bests = [0, 0, 0, 0]
    counts = [0, 0, 0, 0]
    best_sparse: dict | None = None
    for (col, board_str), hits in pool.items():
        b = density_bucket(board_str, n)
        counts[b] += 1
        if hits > bests[b]:
            bests[b] = hits
            if b == 0:
                best_sparse = {
                    "hits": hits, "col": col, "board": board_str,
                    "mirrors": count_mirrors(board_str),
                }
    return bests, counts, best_sparse


def hamming_dist(a: str, b: str) -> int:
    return sum(1 for x, y in zip(a, b) if x != y)


def select_diverse_from_items(
    ranked: list[tuple[tuple[int, str], int]],
    max_boards: int,
    min_hamming: int,
) -> list[tuple[tuple[int, str], int]]:
    if min_hamming <= 0:
        return ranked[:max_boards]
    selected: list[tuple[tuple[int, str], int]] = []
    by_col: dict[int, list[str]] = {}
    for (col, board_str), hits in ranked:
        existing = by_col.setdefault(col, [])
        if all(hamming_dist(board_str, prev) >= min_hamming for prev in existing):
            existing.append(board_str)
            selected.append(((col, board_str), hits))
            if len(selected) >= max_boards:
                break
    return selected


def build_training_tensors(
    pool: dict[tuple[int, str], int],
    n: int,
    max_train_boards: int = 2400,
    min_hamming: int = 5,
    device: torch.device = torch.device("cpu"),
) -> tuple[torch.Tensor, torch.Tensor, int]:
    """
    MAP-Elites density-stratified training tensor builder:
    Selects up to max_train_boards // 4 Hamming-diverse elites from EACH of the 4
    mirror-density buckets so sparse corridor machines get protected training slots.
    """
    per_bucket = max(200, max_train_boards // 4)
    buckets: list[list[tuple[tuple[int, str], int]]] = [[], [], [], []]
    for item in pool.items():
        buckets[density_bucket(item[0][1], n)].append(item)

    geom_cpu = {c: build_geom_features(n, c, torch.device("cpu")) for c in range(n)}
    tok_list = []
    geom_list = []
    total_selected = 0

    for b_idx, b_items in enumerate(buckets):
        if not b_items:
            continue
        b_items.sort(key=lambda kv: kv[1], reverse=True)
        chosen = select_diverse_from_items(b_items, per_bucket, min_hamming)
        total_selected += len(chosen)
        n_b = len(chosen)
        t0_cut = max(40, int(n_b * 0.12))
        t1_cut = max(120, int(n_b * 0.40))

        for rank, ((col, board_str), _hits) in enumerate(chosen):
            if rank < t0_cut:
                tier = 0
                repeat = 2
            elif rank < t1_cut:
                tier = 1
                repeat = 1
            else:
                tier = 2
                repeat = 1
            fcol, fboard = flip_horizontal(n, col, board_str)
            for _ in range(repeat):
                tok_list.append(encode_board(n, col, board_str, tier, b_idx))
                geom_list.append(geom_cpu[col])
                tok_list.append(encode_board(n, fcol, fboard, tier, b_idx))
                geom_list.append(geom_cpu[fcol])

    tokens = torch.tensor(tok_list, dtype=torch.long)
    geom = torch.stack(geom_list, dim=0)
    return tokens, geom, total_selected


def train_generation(
    model: MirrorGPT,
    tokens: torch.Tensor,
    geom: torch.Tensor,
    device: torch.device,
    epochs: int = 10,
    batch_size: int = 256,
    lr: float = 6e-4,
) -> float:
    model.train()
    dataset = TensorDataset(tokens, geom)
    loader = DataLoader(dataset, batch_size=batch_size, shuffle=True, drop_last=False)
    opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=0.02)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=max(1, epochs * len(loader)), eta_min=lr * 0.1)
    use_amp = device.type == "cuda"
    scaler = torch.amp.GradScaler("cuda", enabled=use_amp)

    last_loss = 0.0
    for ep in range(epochs):
        ep_loss = 0.0
        steps = 0
        for bt, bg in loader:
            bt = bt.to(device, non_blocking=True)
            bg = bg.to(device, non_blocking=True)
            opt.zero_grad(set_to_none=True)
            with torch.amp.autocast("cuda", dtype=torch.float16, enabled=use_amp):
                loss = model.compute_loss(bt, bg)
            scaler.scale(loss).backward()
            scaler.unscale_(opt)
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            scaler.step(opt)
            scaler.update()
            sched.step()
            ep_loss += float(loss.item())
            steps += 1
        last_loss = ep_loss / max(1, steps)
    return last_loss


PUBLISHED_BOARDS = {
    6: (233, 0, "\\\\\\/\\\\\\\\..\\\\/\\//\\/.//\\\\.\\\\\\\\//\\.\\/./"),
    7: (428, 0, "\\\\...\\\\.\\\\.\\\\...\\\\\\..../.\\....\\\\/...\\\\.//\\\\\\...//"),
    8: (810, 0, "\\\\....\\\\.\\\\..\\\\...\\\\\\\\.....\\\\...../..\\....\\\\//...\\\\..//.\\\\....//"),
}


def load_plain_best(res_dir: Path, n: int) -> dict | None:
    p = res_dir / f"best_{n}x{n}.txt"
    if not p.exists():
        return None
    lines = [ln.rstrip("\r\n") for ln in p.read_text(encoding="utf-8").splitlines()]
    meta: dict[str, str] = {}
    board_rows: list[str] = []
    in_board = False
    for ln in lines:
        if not in_board:
            if ln.strip() == "V" or (ln.endswith("V") and ln.strip() == "V"):
                in_board = True
            elif "=" in ln:
                k, v = ln.split("=", 1)
                meta[k.strip()] = v.strip()
        else:
            if ln.strip():
                board_rows.append(ln.strip())
    if len(board_rows) != n:
        return None
    return {
        "hits": int(meta.get("hits", 0)),
        "col": int(meta.get("col", 0)),
        "board": "".join(board_rows),
        "evals": int(meta.get("evals", 0)),
    }


def write_live_state(
    res_dir: Path,
    n: int,
    status: str,
    gen: int,
    total_gens: int,
    cum_evals: int,
    pool_size: int,
    history: list[dict],
    global_best_board: dict,
    latest_raw_best: dict | None,
    latest_boost_best: dict | None,
    plain_best: dict | None,
    bucket_bests: list[int] | None = None,
    best_sparse: dict | None = None,
) -> None:
    pub = PUBLISHED_BOARDS.get(n)
    payload = {
        "n": n,
        "status": status,
        "updated_at": time.time(),
        "gen": gen,
        "total_gens": total_gens,
        "cum_evals": cum_evals,
        "pool_size": pool_size,
        "bucket_bests": bucket_bests or [0, 0, 0, 0],
        "history": history[-200:],
        "boards": {
            "global_best": global_best_board,
            "latest_raw_best": latest_raw_best,
            "latest_boost_best": latest_boost_best,
            "best_sparse": best_sparse,
            "plain_best": plain_best,
            "published": (
                {"hits": pub[0], "col": pub[1], "board": pub[2]} if pub else None
            ),
        },
    }
    tmp_path = res_dir / "live_state.json.tmp"
    out_path = res_dir / "live_state.json"
    tmp_path.write_text(json.dumps(payload), encoding="utf-8")
    os.replace(tmp_path, out_path)


def load_existing_history(hist_path: Path) -> tuple[list[dict], int]:
    history: list[dict] = []
    if not hist_path.exists():
        return history, 0
    with hist_path.open("r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for idx, row in enumerate(reader, start=1):
            try:
                history.append({
                    "step": idx,
                    "gen": int(row["gen"]),
                    "elapsed_sec": float(row["elapsed_sec"]),
                    "cum_evals": int(row["cum_evals"]),
                    "loss": float(row["train_loss"]),
                    "raw_mean": float(row["raw_mean"]),
                    "raw_top10": float(row["raw_top10_mean"]),
                    "raw_max": int(row["raw_max"]),
                    "boost_mean": float(row["boost_mean"]),
                    "boost_top10": float(row["boost_top10_mean"]),
                    "boost_max": int(row["boost_max"]),
                    "global_best": int(row["global_best"]),
                    "pool_size": int(row["pool_size"]),
                })
            except Exception:
                continue
    return history, len(history)


def main() -> None:
    ap = argparse.ArgumentParser(description="PatternBoost neural search for OEIS A350155")
    ap.add_argument("--n", type=int, default=6, help="Board size n x n")
    ap.add_argument("--gens", type=int, default=12, help="Number of PatternBoost generations")
    ap.add_argument("--seed", type=int, default=3000, help="Generation 0 random-boosted boards")
    ap.add_argument("--samples", type=int, default=2000, help="Neural-net samples per generation")
    ap.add_argument("--sa-steps", type=int, default=15000, help="Local SA steps per board before 1+2-opt polish")
    ap.add_argument("--epochs", type=int, default=10, help="Training epochs per generation")
    ap.add_argument("--batch-size", type=int, default=256, help="Training batch size")
    ap.add_argument("--d-model", type=int, default=192, help="Transformer width")
    ap.add_argument("--layers", type=int, default=6, help="Transformer layers")
    ap.add_argument("--heads", type=int, default=6, help="Attention heads")
    ap.add_argument("--top-k", type=int, default=2000, help="Top elite boards used to train each generation")
    ap.add_argument("--min-hamming", type=int, default=6, help="Minimum Hamming distance between training elites (anti-mode-collapse)")
    ap.add_argument("--reset-weights", action="store_true", help="Re-initialize neural network weights while keeping existing board pool")
    ap.add_argument("--threads", type=int, default=4, help="Java worker threads")
    ap.add_argument("--fresh", action="store_true", help="Start from a fresh pool and model")
    args = ap.parse_args()

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"=== PatternBoost MirrorGPT | n={args.n} | device={device} "
          f"({torch.cuda.get_device_name(0) if device.type == 'cuda' else 'CPU'}) ===")

    data_dir = PROJECT_DIR / "data"
    ckpt_dir = PROJECT_DIR / "checkpoints"
    res_dir = PROJECT_DIR / "results"
    tmp_dir = PROJECT_DIR / "tmp"
    for d in (data_dir, ckpt_dir, res_dir, tmp_dir):
        d.mkdir(parents=True, exist_ok=True)

    pool_path = data_dir / f"pool_n{args.n}.tsv"
    ckpt_path = ckpt_dir / f"mirror_gpt_n{args.n}.pt"
    hist_path = res_dir / f"nn_history_n{args.n}.csv"
    best_path = res_dir / f"nn_best_n{args.n}.txt"

    if args.fresh:
        for p in (pool_path, ckpt_path, hist_path):
            if p.exists():
                p.unlink()

    pool = load_pool(pool_path)
    model = MirrorGPT(
        d_model=args.d_model,
        n_heads=args.heads,
        n_layers=args.layers,
        dropout=0.1,
    ).to(device)
    n_params = sum(p.numel() for p in model.parameters())
    print(f"Model parameters: {n_params:,}")

    if ckpt_path.exists() and not args.fresh and not args.reset_weights:
        model.load_state_dict(torch.load(ckpt_path, map_location=device, weights_only=True))
        print(f"Loaded checkpoint from {ckpt_path}")

    t_start = time.time()
    cum_evals = 0

    # Generation 0: seed pool if empty
    if len(pool) < args.seed // 2:
        print(f"\n--- Generation 0: seeding {args.seed} locally-boosted boards ---")
        seed_out = tmp_dir / f"seed_n{args.n}.tsv"
        run_java_worker(["seed", str(args.n), str(args.seed), str(args.sa_steps), str(args.threads), str(seed_out)])
        with seed_out.open("r", encoding="utf-8") as f:
            for line in f:
                hits_s, col_s, board_str, ev_s = line.strip().split("\t")
                h, c, ev = int(hits_s), int(col_s), int(ev_s)
                cum_evals += ev
                key = (c, board_str)
                if key not in pool or h > pool[key]:
                    pool[key] = h
        save_pool(pool, pool_path, args.n)
        top_key, top_hits = max(pool.items(), key=lambda kv: kv[1])
        assert ref_sim_py(top_key[1], args.n, top_key[0]) == top_hits
        print(f"[Gen 0] unique={len(pool)} | best={top_hits} | cum_evals={cum_evals:,}")
        best_path.write_text(
            f"n={args.n}\nhits={top_hits}\ncol={top_key[0]}\ngen=0\ncum_evals={cum_evals}\n\n"
            + format_board(top_key[1], args.n, top_key[0]) + "\n",
            encoding="utf-8",
        )

    # Ensure sparse (Bucket 0) and medium-sparse (Bucket 1) niches are well-seeded for MAP-Elites
    b_bests, b_counts, best_sparse = bucket_summary(pool, args.n)
    sparse_cap = int(args.n * args.n * 0.56)
    med_cap = int(args.n * args.n * 0.70)
    for b_idx, cap, target_cnt in ((0, sparse_cap, 1200), (1, med_cap, 1200)):
        if b_counts[b_idx] < target_cnt:
            need = max(600, target_cnt - b_counts[b_idx])
            print(f"--- Seeding {need} boards for MAP-Elites bucket {b_idx} (maxMirrors={cap}) ---")
            cap_out = tmp_dir / f"seed_b{b_idx}_n{args.n}.tsv"
            run_java_worker(["seed", str(args.n), str(need), str(args.sa_steps), str(args.threads), str(cap_out), str(cap)])
            with cap_out.open("r", encoding="utf-8") as f:
                for line in f:
                    hits_s, col_s, board_str, ev_s = line.strip().split("\t")
                    h, c, ev = int(hits_s), int(col_s), int(ev_s)
                    cum_evals += ev
                    key = (c, board_str)
                    if key not in pool or h > pool[key]:
                        pool[key] = h
            save_pool(pool, pool_path, args.n)
    b_bests, b_counts, best_sparse = bucket_summary(pool, args.n)
    print(f"[MAP-Elites Pool] bucket bests={b_bests} | counts={b_counts}")

    if not hist_path.exists():
        with hist_path.open("w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow([
                "gen", "elapsed_sec", "cum_evals", "train_loss",
                "raw_mean", "raw_top10_mean", "raw_max",
                "boost_mean", "boost_top10_mean", "boost_max",
                "global_best", "pool_size",
            ])

    global_best_key, global_best = max(pool.items(), key=lambda kv: kv[1])
    plain_best = load_plain_best(res_dir, args.n)
    history, step_offset = load_existing_history(hist_path)
    global_best_board = {"hits": global_best, "col": global_best_key[0], "board": global_best_key[1], "gen": step_offset}
    write_live_state(
        res_dir, args.n, "running", step_offset, step_offset + args.gens,
        cum_evals, len(pool), history, global_best_board, None, None, plain_best,
        bucket_bests=b_bests, best_sparse=best_sparse,
    )

    bucket_caps = [sparse_cap, med_cap, int(args.n * args.n * 0.82), 0]

    for gen in range(1, args.gens + 1):
        g_t0 = time.time()
        tokens, geom, n_diverse = build_training_tensors(
            pool, args.n, max_train_boards=args.top_k, min_hamming=args.min_hamming
        )
        loss = train_generation(
            model, tokens, geom, device,
            epochs=args.epochs, batch_size=args.batch_size,
        )
        torch.save(model.state_dict(), ckpt_path)
        t_train = time.time() - g_t0

        # Build column distribution + balanced density buckets (25% each of the 4 MAP-Elites niches!)
        top_items = sorted(pool.items(), key=lambda kv: kv[1], reverse=True)[:100]
        top_cols = [c for (c, _b), _h in top_items]
        half_n = (args.n + 1) // 2
        cols = []
        dens_req = []
        for idx_s in range(args.samples):
            dens_req.append(idx_s % 4)
            if random.random() < 0.70 and top_cols:
                cols.append(random.choice(top_cols))
            else:
                cols.append(random.randrange(half_n))

        # Sample across 3 exploration-friendly temperatures to avoid re-cloning 428
        n_cold = int(args.samples * 0.35)
        n_mid = int(args.samples * 0.35)

        t_samp0 = time.time()
        cands = []
        cands.extend(model.sample_boards(args.n, cols[:n_cold], tier=0, dens_buckets=dens_req[:n_cold], temperature=0.90, device=device))
        cands.extend(model.sample_boards(args.n, cols[n_cold : n_cold + n_mid], tier=0, dens_buckets=dens_req[n_cold : n_cold + n_mid], temperature=1.12, device=device))
        cands.extend(model.sample_boards(args.n, cols[n_cold + n_mid :], tier=0, dens_buckets=dens_req[n_cold + n_mid :], temperature=1.38, device=device))
        t_samp = time.time() - t_samp0

        # Filter out both within-batch duplicates AND boards already in pool so 100% of compute explores new territory
        seen = set()
        unique_cands: list[tuple[int, str, int]] = []
        for (c, b), d_req in zip(cands, dens_req):
            if (c, b) not in seen and (c, b) not in pool:
                seen.add((c, b))
                cap = bucket_caps[d_req] if (d_req <= 1 and random.random() < 0.60) else 0
                unique_cands.append((c, b, cap))

        in_tsv = tmp_dir / f"gen{gen}_in_n{args.n}.tsv"
        out_tsv = tmp_dir / f"gen{gen}_out_n{args.n}.tsv"
        with in_tsv.open("w", encoding="utf-8") as f:
            for c, b, cap in unique_cands:
                f.write(f"{c}\t{b}\t{cap}\n")

        run_java_worker(["boost", str(args.n), str(in_tsv), str(out_tsv), str(args.sa_steps), str(args.threads)])

        raw_scores = []
        boost_scores = []
        new_best_this_gen = False
        best_raw_cand = (-1, 0, "")
        best_boost_cand = (-1, 0, "")

        with out_tsv.open("r", encoding="utf-8") as f:
            for idx_line, line in enumerate(f):
                raw_s, boost_s, col_s, board_str, ev_s = line.strip().split("\t")
                rh, bh, c, ev = int(raw_s), int(boost_s), int(col_s), int(ev_s)
                raw_scores.append(rh)
                boost_scores.append(bh)
                if rh > best_raw_cand[0] and idx_line < len(unique_cands):
                    best_raw_cand = (rh, unique_cands[idx_line][0], unique_cands[idx_line][1])
                if bh > best_boost_cand[0]:
                    best_boost_cand = (bh, c, board_str)
                cum_evals += ev
                key = (c, board_str)
                if key not in pool or bh > pool[key]:
                    pool[key] = bh
                if bh > global_best:
                    assert ref_sim_py(board_str, args.n, c) == bh
                    global_best = bh
                    new_best_this_gen = True
                    global_best_board = {"hits": bh, "col": c, "board": board_str, "gen": step_offset + gen}
                    best_path.write_text(
                        f"n={args.n}\nhits={bh}\ncol={c}\ngen={step_offset + gen}\ncum_evals={cum_evals}\n\n"
                        + format_board(board_str, args.n, c) + "\n",
                        encoding="utf-8",
                    )

        save_pool(pool, pool_path, args.n)
        b_bests, b_counts, best_sparse = bucket_summary(pool, args.n)
        raw_sorted = sorted(raw_scores, reverse=True)
        boost_sorted = sorted(boost_scores, reverse=True)
        raw_mean = float(np.mean(raw_scores))
        raw_top10 = float(np.mean(raw_sorted[:10]))
        raw_max = raw_sorted[0]
        boost_mean = float(np.mean(boost_scores))
        boost_top10 = float(np.mean(boost_sorted[:10]))
        boost_max = boost_sorted[0]
        elapsed = time.time() - t_start

        with hist_path.open("a", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow([
                gen, f"{elapsed:.1f}", cum_evals, f"{loss:.4f}",
                f"{raw_mean:.1f}", f"{raw_top10:.1f}", raw_max,
                f"{boost_mean:.1f}", f"{boost_top10:.1f}", boost_max,
                global_best, len(pool),
            ])

        history.append({
            "step": step_offset + gen,
            "gen": gen,
            "elapsed_sec": round(elapsed, 1),
            "cum_evals": cum_evals,
            "loss": round(loss, 4),
            "raw_mean": round(raw_mean, 1),
            "raw_top10": round(raw_top10, 1),
            "raw_max": raw_max,
            "boost_mean": round(boost_mean, 1),
            "boost_top10": round(boost_top10, 1),
            "boost_max": boost_max,
            "global_best": global_best,
            "pool_size": len(pool),
            "unique_samples": len(unique_cands),
        })
        write_live_state(
            res_dir,
            args.n,
            "running" if gen < args.gens else "done",
            step_offset + gen,
            step_offset + args.gens,
            cum_evals,
            len(pool),
            history,
            global_best_board,
            {"hits": best_raw_cand[0], "col": best_raw_cand[1], "board": best_raw_cand[2], "gen": step_offset + gen},
            {"hits": best_boost_cand[0], "col": best_boost_cand[1], "board": best_boost_cand[2], "gen": step_offset + gen},
            plain_best,
            bucket_bests=b_bests,
            best_sparse=best_sparse,
        )

        print(
            f"[Gen {gen:2d}/{args.gens}] loss={loss:.4f} (train {t_train:.1f}s, sample {t_samp:.1f}s) | "
            f"RAW: mean={raw_mean:.1f} top10={raw_top10:.1f} max={raw_max} | "
            f"BOOST: mean={boost_mean:.1f} max={boost_max} | NICHES={b_bests} | GLOBAL={global_best}"
            + ("  <<< NEW RECORD!" if new_best_this_gen else ""),
            flush=True,
        )
        if new_best_this_gen:
            top_key, top_hits = max(pool.items(), key=lambda kv: kv[1])
            print(format_board(top_key[1], args.n, top_key[0]), flush=True)


if __name__ == "__main__":
    main()
