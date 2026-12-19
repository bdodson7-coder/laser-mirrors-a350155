"""
HalfMirrorGPT: PatternBoost Neural Network operating directly in Up-Down Time-Reversal
Palindrome space (top half of G_mid: H = (n+1)//2 rows = H*n cells!).

Reduces 8x8 from 64 cells -> 32 cells (10^15x smaller!) and 9x9 from 81 -> 45 cells,
guaranteeing every neural-network board is a valid time-reversible palindrome,
verified 100% independently by LaserSearch.refSim and streamed live to http://127.0.0.1:8765.

Usage:
  python nn/palindrome_nn.py --n 8 --gens 60 --seed 4000 --samples 2400 --sa-steps 25000 --threads 6
"""

from __future__ import annotations
import argparse
import csv
import json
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
    CHAR_TO_TOK,
    COL_BASE,
    DENS_BASE,
    PREFIX_LEN,
    SIZE_BASE,
    TIER_BASE,
    TOK_TO_CHAR,
    MirrorGPT,
    count_mirrors,
)
from patternboost import (
    PROJECT_DIR,
    PUBLISHED_BOARDS,
    format_board,
    hamming_dist,
    load_plain_best,
    ref_sim_py,
    write_live_state,
)


def half_dims(n: int) -> tuple[int, int]:
    H = (n + 1) // 2
    return H, H * n


def half_density_bucket(half_str: str) -> int:
    frac = count_mirrors(half_str) / float(len(half_str))
    if frac <= 0.56:
        return 0
    if frac <= 0.70:
        return 1
    if frac <= 0.82:
        return 2
    return 3


def flip_half_h(n: int, c_mid: int, half_str: str) -> tuple[int, str]:
    H = (n + 1) // 2
    out = []
    for r in range(H):
        row = half_str[r * n : (r + 1) * n][::-1]
        for ch in row:
            out.append("/" if ch == "\\" else ("\\" if ch == "/" else "."))
    return (n - 1 - c_mid), "".join(out)


def build_half_geom(n: int, c_mid: int, device: torch.device) -> torch.Tensor:
    H, M = half_dims(n)
    seq_len = PREFIX_LEN + M
    feats = torch.zeros((seq_len, 8), dtype=torch.float32, device=device)
    denom_c = max(1.0, float(n - 1))
    denom_r = max(1.0, float(H - 1))
    half_c = denom_c / 2.0
    for idx in range(M):
        r = idx // n
        c = idx % n
        rn = r / denom_r
        cn = c / denom_c
        border_dist = min(r, c, n - 1 - c) / max(1.0, half_c)
        axis_dist = (H - 1 - r) / max(1.0, denom_r)
        diag_main = (r - c) / denom_c
        diag_anti = (r + c - denom_c) / denom_c
        center_c = (c - half_c) / max(1.0, half_c)
        rel_col = (c - c_mid) / denom_c
        feats[PREFIX_LEN + idx, 0] = rn
        feats[PREFIX_LEN + idx, 1] = cn
        feats[PREFIX_LEN + idx, 2] = border_dist
        feats[PREFIX_LEN + idx, 3] = axis_dist
        feats[PREFIX_LEN + idx, 4] = diag_main
        feats[PREFIX_LEN + idx, 5] = diag_anti
        feats[PREFIX_LEN + idx, 6] = center_c
        feats[PREFIX_LEN + idx, 7] = rel_col
    return feats


def run_pal_worker(cmd_args: list[str]) -> None:
    cmd = ["java", "-XX:+UseParallelGC", "-cp", str(PROJECT_DIR), "PalWorker"] + cmd_args
    proc = subprocess.run(cmd, cwd=str(PROJECT_DIR), capture_output=True, text=True)
    if proc.returncode != 0:
        print("PalWorker failed:", proc.stderr, file=sys.stderr)
        raise RuntimeError(f"PalWorker failed with code {proc.returncode}")
    if proc.stdout.strip():
        print("  " + proc.stdout.strip().replace("\n", "\n  "), flush=True)


@torch.no_grad()
def sample_half_boards(
    model: MirrorGPT,
    n: int,
    c_mids: list[int],
    dens_reqs: list[int],
    temperature: float,
    device: torch.device,
    batch_size: int = 256,
) -> list[tuple[int, str]]:
    model.eval()
    H, M = half_dims(n)
    seq_len = PREFIX_LEN + M
    geom_cache = {c: build_half_geom(n, c, device) for c in set(c_mids)}
    use_amp = device.type == "cuda"
    out: list[tuple[int, str]] = []

    for start in range(0, len(c_mids), batch_size):
        cc = c_mids[start : start + batch_size]
        dd = dens_reqs[start : start + batch_size]
        B = len(cc)
        seq = torch.empty((B, seq_len), dtype=torch.long, device=device)
        seq[:, 0] = SIZE_BASE + (n - 1)
        seq[:, 1] = TIER_BASE + 0
        for i, (c, d) in enumerate(zip(cc, dd)):
            seq[i, 2] = DENS_BASE + d
            seq[i, 3] = COL_BASE + c
        geom = torch.stack([geom_cache[c] for c in cc], dim=0)

        with torch.amp.autocast("cuda", dtype=torch.float16, enabled=use_amp):
            for t in range(PREFIX_LEN, seq_len):
                logits = model.forward(seq[:, :t], geom[:, :t, :])[:, -1, :].float()
                if temperature != 1.0:
                    logits = logits / max(1e-5, temperature)
                probs = torch.softmax(logits, dim=-1)
                seq[:, t] = torch.multinomial(probs, num_samples=1).squeeze(-1)

        seq_cpu = seq.cpu().tolist()
        for i, c in enumerate(cc):
            hstr = "".join(TOK_TO_CHAR[t] for t in seq_cpu[i][PREFIX_LEN:])
            out.append((c, hstr))
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description="HalfMirrorGPT Palindrome PatternBoost")
    ap.add_argument("--n", type=int, default=8)
    ap.add_argument("--gens", type=int, default=60)
    ap.add_argument("--seed", type=int, default=3500)
    ap.add_argument("--samples", type=int, default=2400)
    ap.add_argument("--sa-steps", type=int, default=25000)
    ap.add_argument("--epochs", type=int, default=10)
    ap.add_argument("--top-k", type=int, default=2000)
    ap.add_argument("--min-hamming", type=int, default=5)
    ap.add_argument("--threads", type=int, default=6)
    ap.add_argument("--fresh", action="store_true")
    args = ap.parse_args()

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    H, M = half_dims(args.n)
    print(f"=== HalfMirrorGPT (UD Palindrome NN) | n={args.n} (half={H}x{args.n}={M} cells) | {device} ===", flush=True)

    data_dir = PROJECT_DIR / "data"
    ckpt_dir = PROJECT_DIR / "checkpoints"
    res_dir = PROJECT_DIR / "results"
    tmp_dir = PROJECT_DIR / "tmp"
    for d in (data_dir, ckpt_dir, res_dir, tmp_dir):
        d.mkdir(parents=True, exist_ok=True)

    # Half-board pool: (cMid, halfStr) -> (fullHits, fullCol, fullBoardStr)
    pal_pool_path = data_dir / f"pal_pool_n{args.n}.tsv"
    full_pool_path = data_dir / f"pool_n{args.n}.tsv"
    ckpt_path = ckpt_dir / f"half_mirror_gpt_n{args.n}.pt"
    best_path = res_dir / f"pal_nn_best_n{args.n}.txt"

    pal_pool: dict[tuple[int, str], tuple[int, int, str]] = {}
    if pal_pool_path.exists() and not args.fresh:
        for ln in pal_pool_path.read_text(encoding="utf-8").splitlines():
            p = ln.strip().split("\t")
            if len(p) == 5:
                pal_pool[(int(p[1]), p[2])] = (int(p[0]), int(p[3]), p[4])

    model = MirrorGPT(d_model=192, n_heads=6, n_layers=6, dropout=0.1).to(device)
    if ckpt_path.exists() and not args.fresh:
        model.load_state_dict(torch.load(ckpt_path, map_location=device, weights_only=True))

    t_start = time.time()
    cum_evals = 0
    if len(pal_pool) < args.seed // 2:
        print(f"--- Gen 0: seeding {args.seed} half-board UD palindromes ---", flush=True)
        seed_out = tmp_dir / f"pal_seed_n{args.n}.tsv"
        run_pal_worker(["seed", str(args.n), str(args.seed), str(args.sa_steps), str(args.threads), str(seed_out)])
        for ln in seed_out.read_text(encoding="utf-8").splitlines():
            fh, cm, hs, fc, fs, ev = ln.strip().split("\t")
            cum_evals += int(ev)
            key = (int(cm), hs)
            val = (int(fh), int(fc), fs)
            if key not in pal_pool or val[0] > pal_pool[key][0]:
                pal_pool[key] = val

    def save_pools() -> tuple[list[int], dict | None]:
        # Save half-board pool & full-board pool (for gallery/lab!)
        by_b: list[list[tuple[tuple[int, str], tuple[int, int, str]]]] = [[], [], [], []]
        bests = [0, 0, 0, 0]
        best_sp = None
        for k, v in pal_pool.items():
            bi = half_density_bucket(k[1])
            by_b[bi].append((k, v))
            if v[0] > bests[bi]:
                bests[bi] = v[0]
                if bi == 0:
                    best_sp = {"hits": v[0], "col": v[1], "board": v[2], "mirrors": count_mirrors(v[2])}
        kept = []
        for lst in by_b:
            lst.sort(key=lambda kv: kv[1][0], reverse=True)
            kept.extend(lst[:5000])
        kept.sort(key=lambda kv: kv[1][0], reverse=True)
        with pal_pool_path.open("w", encoding="utf-8") as f:
            for (cm, hs), (fh, fc, fs) in kept:
                f.write(f"{fh}\t{cm}\t{hs}\t{fc}\t{fs}\n")
        with full_pool_path.open("w", encoding="utf-8") as f:
            for (_cm, _hs), (fh, fc, fs) in kept:
                f.write(f"{fh}\t{fc}\t{fs}\n")
        return bests, best_sp

    b_bests, best_sparse = save_pools()
    best_entry = max(pal_pool.items(), key=lambda kv: kv[1][0])
    global_best = best_entry[1][0]
    global_best_board = {"hits": global_best, "col": best_entry[1][1], "board": best_entry[1][2], "gen": 0}
    plain_best = load_plain_best(res_dir, args.n)
    history: list[dict] = []
    geom_cpu = {c: build_half_geom(args.n, c, torch.device("cpu")) for c in range(args.n)}
    print(f"[Gen 0] unique={len(pal_pool)} | best={global_best} | niches={b_bests}", flush=True)
    write_live_state(
        res_dir, args.n, "running", 0, args.gens, cum_evals, len(pal_pool),
        history, global_best_board, None, None, plain_best,
        bucket_bests=b_bests, best_sparse=best_sparse,
    )

    for gen in range(1, args.gens + 1):
        g_t0 = time.time()
        # Select Hamming-diverse top half-boards across all 4 density buckets
        by_b: list[list[tuple[tuple[int, str], tuple[int, int, str]]]] = [[], [], [], []]
        for item in pal_pool.items():
            by_b[half_density_bucket(item[0][1])].append(item)
        tok_list, geom_list = [], []
        per_b = max(150, args.top_k // 4)
        for bi, lst in enumerate(by_b):
            lst.sort(key=lambda kv: kv[1][0], reverse=True)
            chosen = []
            seen_s: list[str] = []
            for item in lst:
                hs = item[0][1]
                if all(hamming_dist(hs, prev) >= args.min_hamming for prev in seen_s):
                    seen_s.append(hs)
                    chosen.append(item)
                    if len(chosen) >= per_b:
                        break
            t0_c = max(30, int(len(chosen) * 0.12))
            t1_c = max(90, int(len(chosen) * 0.40))
            for rank, ((cm, hs), _v) in enumerate(chosen):
                tier = 0 if rank < t0_c else (1 if rank < t1_c else 2)
                rep = 2 if tier == 0 else 1
                fcm, fhs = flip_half_h(args.n, cm, hs)
                for _ in range(rep):
                    tok_list.append([SIZE_BASE + (args.n - 1), TIER_BASE + tier, DENS_BASE + bi, COL_BASE + cm] + [CHAR_TO_TOK[ch] for ch in hs])
                    geom_list.append(geom_cpu[cm])
                    tok_list.append([SIZE_BASE + (args.n - 1), TIER_BASE + tier, DENS_BASE + bi, COL_BASE + fcm] + [CHAR_TO_TOK[ch] for ch in fhs])
                    geom_list.append(geom_cpu[fcm])

        tokens = torch.tensor(tok_list, dtype=torch.long)
        geom = torch.stack(geom_list, dim=0)
        ds = TensorDataset(tokens, geom)
        loader = DataLoader(ds, batch_size=256, shuffle=True)
        model.train()
        opt = torch.optim.AdamW(model.parameters(), lr=6e-4, weight_decay=0.02)
        sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=max(1, args.epochs * len(loader)), eta_min=6e-5)
        use_amp = device.type == "cuda"
        scaler = torch.amp.GradScaler("cuda", enabled=use_amp)
        last_loss = 0.0
        for _ep in range(args.epochs):
            tot_l, stp = 0.0, 0
            for bt, bg in loader:
                bt, bg = bt.to(device, non_blocking=True), bg.to(device, non_blocking=True)
                opt.zero_grad(set_to_none=True)
                with torch.amp.autocast("cuda", dtype=torch.float16, enabled=use_amp):
                    loss = model.compute_loss(bt, bg, label_smoothing=0.05)
                scaler.scale(loss).backward()
                scaler.unscale_(opt)
                torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
                scaler.step(opt)
                scaler.update()
                sched.step()
                tot_l += float(loss.item())
                stp += 1
            last_loss = tot_l / max(1, stp)
        torch.save(model.state_dict(), ckpt_path)
        t_tr = time.time() - g_t0

        # Sample across all 4 density niches & 3 temperatures
        half_c = (args.n + 1) // 2
        c_mids = [random.randrange(half_c) for _ in range(args.samples)]
        d_reqs = [i % 4 for i in range(args.samples)]
        n1, n2 = int(args.samples * 0.40), int(args.samples * 0.35)
        t_s0 = time.time()
        cands = []
        cands.extend(sample_half_boards(model, args.n, c_mids[:n1], d_reqs[:n1], 0.85, device))
        cands.extend(sample_half_boards(model, args.n, c_mids[n1 : n1 + n2], d_reqs[n1 : n1 + n2], 1.08, device))
        cands.extend(sample_half_boards(model, args.n, c_mids[n1 + n2 :], d_reqs[n1 + n2 :], 1.35, device))
        t_s = time.time() - t_s0

        seen = set()
        novel = []
        for cm, hs in cands:
            if (cm, hs) not in seen and (cm, hs) not in pal_pool:
                seen.add((cm, hs))
                novel.append((cm, hs))
        if not novel:
            continue

        in_tsv = tmp_dir / f"pal_g{gen}_in_n{args.n}.tsv"
        out_tsv = tmp_dir / f"pal_g{gen}_out_n{args.n}.tsv"
        with in_tsv.open("w", encoding="utf-8") as f:
            for cm, hs in novel:
                f.write(f"{cm}\t{hs}\n")

        run_pal_worker(["boost", str(args.n), str(in_tsv), str(out_tsv), str(args.sa_steps), str(args.threads)])

        raw_sc, boost_sc = [], []
        new_rec = False
        best_raw = (-1, 0, "")
        for ln in out_tsv.read_text(encoding="utf-8").splitlines():
            rf, bf, cm, hs, fc, fs, ev = ln.strip().split("\t")
            rh, bh, cmi, fci, evi = int(rf), int(bf), int(cm), int(fc), int(ev)
            raw_sc.append(rh)
            boost_sc.append(bh)
            cum_evals += evi
            if rh > best_raw[0]:
                best_raw = (rh, fci, fs)
            key = (cmi, hs)
            if key not in pal_pool or bh > pal_pool[key][0]:
                pal_pool[key] = (bh, fci, fs)
            if bh > global_best:
                assert ref_sim_py(fs, args.n, fci) == bh
                global_best = bh
                new_rec = True
                global_best_board = {"hits": bh, "col": fci, "board": fs, "gen": gen}
                best_path.write_text(
                    f"n={args.n}\nhits={bh}\ncol={fci}\ngen={gen}\ncum_evals={cum_evals}\n\n"
                    + format_board(fs, args.n, fci) + "\n",
                    encoding="utf-8",
                )

        b_bests, best_sparse = save_pools()
        raw_sorted = sorted(raw_sc, reverse=True)
        boost_sorted = sorted(boost_sc, reverse=True)
        elapsed = time.time() - t_start
        history.append({
            "step": gen,
            "gen": gen,
            "elapsed_sec": round(elapsed, 1),
            "cum_evals": cum_evals,
            "loss": round(last_loss, 4),
            "raw_mean": round(float(np.mean(raw_sc)), 1),
            "raw_top10": round(float(np.mean(raw_sorted[:10])), 1),
            "raw_max": raw_sorted[0],
            "boost_mean": round(float(np.mean(boost_sc)), 1),
            "boost_top10": round(float(np.mean(boost_sorted[:10])), 1),
            "boost_max": boost_sorted[0],
            "global_best": global_best,
            "pool_size": len(pal_pool),
        })
        write_live_state(
            res_dir, args.n, "running" if gen < args.gens else "done",
            gen, args.gens, cum_evals, len(pal_pool), history, global_best_board,
            {"hits": best_raw[0], "col": best_raw[1], "board": best_raw[2], "gen": gen},
            None, plain_best, bucket_bests=b_bests, best_sparse=best_sparse,
        )
        print(
            f"[PAL-NN {gen:2d}/{args.gens}] loss={last_loss:.4f} (tr {t_tr:.1f}s, smp {t_s:.1f}s, nov {len(novel)}) | "
            f"RAW: mean={np.mean(raw_sc):.1f} top10={np.mean(raw_sorted[:10]):.1f} max={raw_sorted[0]} | "
            f"BOOST: mean={np.mean(boost_sc):.1f} max={boost_sorted[0]} | NICHES={b_bests} | GLOBAL={global_best}"
            + ("  <<< NEW RECORD!" if new_rec else ""),
            flush=True,
        )
        if new_rec:
            print(format_board(global_best_board["board"], args.n, global_best_board["col"]), flush=True)


if __name__ == "__main__":
    main()
