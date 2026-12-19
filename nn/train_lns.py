"""
Trace-Guided Neural Large-Neighborhood Search (Neural LNS) with 5-Niche Isolation
for OEIS A350155 (Laser and Flipping Mirrors).

5 Isolated Niches (preventing the 2022 428 X-frame from dominating search/training):
  - Niche X (10% budget): boards within Hamming <= 14 of the 2022 428 X-frame
  - Niche 0 (20% budget): Non-X Sparse (<=27 mirrors, Hamming > 14 from 428)
  - Niche 1 (20% budget): Non-X Med-Sparse (28-34 mirrors, Hamming > 14 from 428)
  - Niche 2 (20% budget): Non-X Med-Dense (35-40 mirrors, Hamming > 14 from 428)
  - Niche 3 (30% budget): Non-X Dense (41+ mirrors, Hamming > 14 from 428)
  + 6% cross-niche ring/center crossover stitched by MirrorInfiller!

Usage:
  python nn/train_lns.py --n 7 --gens 80 --samples 2400 --sa-steps 40000 --threads 6
"""

from __future__ import annotations
import argparse
import csv
import random
import time
from pathlib import Path

import numpy as np
import torch

from model import (
    CHAR_TO_TOK,
    build_geom_features,
    density_bucket,
    flip_horizontal,
)
from infiller import (
    COL_BASE,
    DENS_BASE,
    PREFIX_LEN,
    SIZE_BASE,
    TIER_BASE,
    TOK_MASK,
    MirrorInfiller,
    build_ray_rel_matrix,
    sample_mask_indices,
    trace_board_py,
)
from patternboost import (
    PROJECT_DIR,
    PUBLISHED_BOARDS,
    bucket_summary,
    format_board,
    hamming_dist,
    load_existing_history,
    load_plain_best,
    load_pool,
    ref_sim_py,
    run_java_worker,
    save_pool,
    select_diverse_from_items,
    write_live_state,
)


def is_xframe_family(board_str: str, ref_board: str | None, ref_flip: str | None, thresh: int = 14) -> bool:
    if ref_board is None:
        return False
    return min(hamming_dist(board_str, ref_board), hamming_dist(board_str, ref_flip)) <= thresh


def partition_5_niches(
    pool: dict[tuple[int, str], int],
    n: int,
    ref_board: str | None,
    ref_flip: str | None,
    x_thresh: int = 14,
) -> list[list[tuple[tuple[int, str], int]]]:
    """
    Returns 5 niche lists:
      [0] Non-X Sparse, [1] Non-X Med-Sparse, [2] Non-X Med-Dense, [3] Non-X Dense, [4] X-Frame (428 family)
    """
    niches: list[list[tuple[tuple[int, str], int]]] = [[], [], [], [], []]
    for item in pool.items():
        bstr = item[0][1]
        if is_xframe_family(bstr, ref_board, ref_flip, x_thresh):
            niches[4].append(item)
        else:
            niches[density_bucket(bstr, n)].append(item)
    for lst in niches:
        lst.sort(key=lambda kv: kv[1], reverse=True)
    return niches


def ring_center_crossover(outer_b: str, inner_b: str, n: int) -> tuple[str, list[int]]:
    """
    Graft the outer 1-cell border of `outer_b` onto the inner (n-2)x(n-2) core of `inner_b`,
    and return (hybrid_board, seam_mask_indices) so MirrorInfiller stitches the seam!
    """
    chars = list(inner_b)
    seam: list[int] = []
    for r in range(n):
        for c in range(n):
            idx = r * n + c
            if r == 0 or r == n - 1 or c == 0 or c == n - 1:
                chars[idx] = outer_b[idx]
            elif r == 1 or r == n - 2 or c == 1 or c == n - 2:
                seam.append(idx)
    # Mask a subset of 10-12 seam cells for the infiller to stitch cleanly
    random.shuffle(seam)
    return "".join(chars), seam[: min(12, len(seam))]


def prepare_training_examples(
    niches: list[list[tuple[tuple[int, str], int]]],
    n: int,
    max_train_boards: int,
    min_hamming: int,
    trace_cache: dict[tuple[int, str], tuple[int, list[list[float]], torch.Tensor, list[int]]],
) -> list[tuple[int, str, int, int, torch.Tensor, list[int]]]:
    """
    Budgeted 5-niche training selection:
      Non-X Sparse 20%, Non-X Med-Sparse 20%, Non-X Med-Dense 20%, Non-X Dense 30%, X-Frame 10%.
    """
    # Focus on breaking symmetry around 472 (Niche 2: 35-40m, 50%) + C5 Dense (Niche 3: 41+m, 35%)
    quotas = [
        int(max_train_boards * 0.05),
        int(max_train_boards * 0.05),
        int(max_train_boards * 0.50),
        int(max_train_boards * 0.35),
        int(max_train_boards * 0.05),
    ]
    examples: list[tuple[int, str, int, int, torch.Tensor, list[int]]] = []
    for n_idx, (n_items, quota) in enumerate(zip(niches, quotas)):
        if not n_items or quota <= 0:
            continue
        chosen = select_diverse_from_items(n_items, quota, min_hamming)
        n_b = len(chosen)
        t0_cut = max(25, int(n_b * 0.12))
        t1_cut = max(80, int(n_b * 0.40))

        for rank, ((col, bstr), _hits) in enumerate(chosen):
            tier = 0 if rank < t0_cut else (1 if rank < t1_cut else 2)
            repeat = 2 if tier == 0 else 1
            d_tok = density_bucket(bstr, n)

            for cur_col, cur_bstr in ((col, bstr), flip_horizontal(n, col, bstr)):
                key = (cur_col, cur_bstr)
                tr = trace_cache.get(key)
                if tr is None:
                    hits_t, tf_list, vord = trace_board_py(n, cur_col, cur_bstr)
                    tr = (hits_t, tf_list, torch.tensor(tf_list, dtype=torch.float32), vord)
                    trace_cache[key] = tr
                for _ in range(repeat):
                    examples.append((cur_col, cur_bstr, tier, d_tok, tr[2], tr[3]))
    return examples


def train_infiller_generation(
    model: MirrorInfiller,
    examples: list[tuple[int, str, int, int, torch.Tensor, list[int]]],
    n: int,
    device: torch.device,
    epochs: int = 8,
    batch_size: int = 256,
    lr: float = 6e-4,
) -> float:
    model.train()
    seq_len = PREFIX_LEN + n * n
    rel_mat = build_ray_rel_matrix(n, device)
    geom_cpu = {c: build_geom_features(n, c, torch.device("cpu")) for c in range(n)}
    rng = random.Random()

    # Pre-encode base tokens & base feats once per generation (8x faster!)
    E = len(examples)
    base_toks = torch.empty((E, seq_len), dtype=torch.long)
    base_feats = torch.zeros((E, seq_len, 14), dtype=torch.float32)
    vorders: list[list[int]] = []
    for i, (col, bstr, tier, d_idx, tf_tensor, vord) in enumerate(examples):
        base_toks[i, 0] = SIZE_BASE + (n - 1)
        base_toks[i, 1] = TIER_BASE + tier
        base_toks[i, 2] = DENS_BASE + d_idx
        base_toks[i, 3] = COL_BASE + col
        for idx, ch in enumerate(bstr):
            base_toks[i, PREFIX_LEN + idx] = CHAR_TO_TOK[ch]
        base_feats[i, :, :8] = geom_cpu[col]
        base_feats[i, PREFIX_LEN:, 8:] = tf_tensor
        vorders.append(vord)

    opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=0.02)
    num_batches = max(1, (E + batch_size - 1) // batch_size)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=max(1, epochs * num_batches), eta_min=lr * 0.1)
    use_amp = device.type == "cuda"
    scaler = torch.amp.GradScaler("cuda", enabled=use_amp)

    order = list(range(E))
    last_loss = 0.0
    for _ep in range(epochs):
        rng.shuffle(order)
        ep_loss = 0.0
        steps = 0
        for start in range(0, E, batch_size):
            idxs = order[start : start + batch_size]
            B = len(idxs)
            idx_t = torch.tensor(idxs, dtype=torch.long)
            target_toks = base_toks[idx_t]
            masked_toks = target_toks.clone()
            feats = base_feats[idx_t].clone()
            mask_bool = torch.zeros((B, seq_len), dtype=torch.bool)

            for bi, ex_i in enumerate(idxs):
                m_idxs = sample_mask_indices(n, vorders[ex_i], rng)
                for m_idx in m_idxs:
                    pos = PREFIX_LEN + m_idx
                    masked_toks[bi, pos] = TOK_MASK
                    mask_bool[bi, pos] = True
                    feats[bi, pos, 8] = 0.0
                    feats[bi, pos, 12] = 0.0

            masked_toks = masked_toks.to(device, non_blocking=True)
            target_toks = target_toks.to(device, non_blocking=True)
            mask_bool = mask_bool.to(device, non_blocking=True)
            feats = feats.to(device, non_blocking=True)

            opt.zero_grad(set_to_none=True)
            with torch.amp.autocast("cuda", dtype=torch.float16, enabled=use_amp):
                loss = model.compute_masked_loss(masked_toks, target_toks, mask_bool, feats, rel_mat)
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


def main() -> None:
    ap = argparse.ArgumentParser(description="5-Niche Trace-Guided Neural LNS for OEIS A350155")
    ap.add_argument("--n", type=int, default=7, help="Board size n x n")
    ap.add_argument("--gens", type=int, default=80, help="Number of LNS generations")
    ap.add_argument("--samples", type=int, default=2400, help="Neural repairs per generation")
    ap.add_argument("--sa-steps", type=int, default=40000, help="Java local boost SA steps")
    ap.add_argument("--epochs", type=int, default=8, help="Infiller training epochs per gen")
    ap.add_argument("--batch-size", type=int, default=256, help="Training batch size")
    ap.add_argument("--top-k", type=int, default=2400, help="Total diverse elites across 5 niches")
    ap.add_argument("--min-hamming", type=int, default=6, help="Diversity threshold per niche")
    ap.add_argument("--decode-steps", type=int, default=4, help="Iterative MaskGIT unmasking steps")
    ap.add_argument("--threads", type=int, default=6, help="Java worker threads")
    ap.add_argument("--reset-weights", action="store_true", help="Start with fresh infiller weights")
    args = ap.parse_args()

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"=== 5-Niche Trace-Guided Neural LNS (MirrorInfiller) | n={args.n} | device={device} "
          f"({torch.cuda.get_device_name(0) if device.type == 'cuda' else 'CPU'}) ===", flush=True)

    data_dir = PROJECT_DIR / "data"
    ckpt_dir = PROJECT_DIR / "checkpoints"
    res_dir = PROJECT_DIR / "results"
    tmp_dir = PROJECT_DIR / "tmp"
    for d in (data_dir, ckpt_dir, res_dir, tmp_dir):
        d.mkdir(parents=True, exist_ok=True)

    pool_path = data_dir / f"pool_n{args.n}.tsv"
    ckpt_path = ckpt_dir / f"mirror_infiller_n{args.n}.pt"
    hist_path = res_dir / f"nn_history_n{args.n}.csv"
    best_path = res_dir / f"nn_best_n{args.n}.txt"

    pool = load_pool(pool_path)
    if not pool:
        raise RuntimeError(f"Pool {pool_path} is empty!")

    pub = PUBLISHED_BOARDS.get(args.n)
    ref_board = pub[2] if pub else None
    ref_flip = flip_horizontal(args.n, pub[1], pub[2])[1] if pub else None

    model = MirrorInfiller(d_model=192, n_heads=6, n_layers=6, dropout=0.1).to(device)
    print(f"MirrorInfiller parameters: {sum(p.numel() for p in model.parameters()):,}", flush=True)
    if ckpt_path.exists() and not args.reset_weights:
        model.load_state_dict(torch.load(ckpt_path, map_location=device, weights_only=True))
        print(f"Loaded infiller checkpoint from {ckpt_path}", flush=True)

    niches = partition_5_niches(pool, args.n, ref_board, ref_flip, x_thresh=14)
    niche_bests = [lst[0][1] if lst else 0 for lst in niches]
    niche_counts = [len(lst) for lst in niches]
    print(f"[5-Niche Pool] [NonX-Sparse, NonX-MedS, NonX-MedD, NonX-Dense, X-Frame] bests={niche_bests} | counts={niche_counts}", flush=True)

    b_bests, _b_counts, best_sparse = bucket_summary(pool, args.n)
    global_best_key, global_best = max(pool.items(), key=lambda kv: kv[1])
    plain_best = load_plain_best(res_dir, args.n)
    history, step_offset = load_existing_history(hist_path)
    global_best_board = {"hits": global_best, "col": global_best_key[0], "board": global_best_key[1], "gen": step_offset}
    sparse_cap = int(args.n * args.n * 0.56)
    med_cap = int(args.n * args.n * 0.70)
    bucket_caps = [sparse_cap, med_cap, int(args.n * args.n * 0.82), 0]

    trace_cache: dict[tuple[int, str], tuple[int, list[list[float]], torch.Tensor, list[int]]] = {}
    t_start = time.time()
    cum_evals = 0
    rng = random.Random()

    write_live_state(
        res_dir, args.n, "running", step_offset, step_offset + args.gens,
        cum_evals, len(pool), history, global_best_board, None, None, plain_best,
        bucket_bests=b_bests, best_sparse=best_sparse,
    )

    # Parent budget: 50% 472-family (Niche 2), 35% C5 Dense (Niche 3), 5% each for rest
    niche_weights = [0.05, 0.05, 0.50, 0.35, 0.05]

    for gen in range(1, args.gens + 1):
        g_t0 = time.time()
        niches = partition_5_niches(pool, args.n, ref_board, ref_flip, x_thresh=14)
        examples = prepare_training_examples(niches, args.n, args.top_k, args.min_hamming, trace_cache)
        loss = train_infiller_generation(
            model, examples, args.n, device,
            epochs=args.epochs, batch_size=args.batch_size,
        )
        torch.save(model.state_dict(), ckpt_path)
        t_train = time.time() - g_t0

        # Build diverse parent pools per niche
        parent_lists: list[list[tuple[int, str]]] = []
        for n_items in niches:
            div = select_diverse_from_items(n_items, 80, max(3, args.min_hamming - 1))
            parent_lists.append([k for k, _h in div])

        repair_reqs: list[tuple[int, str, list[list[float]], list[int], int]] = []
        for _ in range(args.samples):
            # 10% cross-niche ring/center crossover!
            if rng.random() < 0.10 and parent_lists[3] and (parent_lists[0] or parent_lists[4]):
                outer_pool = parent_lists[4] if (parent_lists[4] and rng.random() < 0.5) else parent_lists[0]
                col_o, b_o = outer_pool[rng.randrange(min(15, len(outer_pool)))]
                _col_i, b_i = parent_lists[3][rng.randrange(min(25, len(parent_lists[3])))]
                hybrid, seam_mask = ring_center_crossover(b_o, b_i, args.n)
                tr = trace_cache.get((col_o, hybrid))
                if tr is None:
                    hits_t, tf_list, vord = trace_board_py(args.n, col_o, hybrid)
                    tr = (hits_t, tf_list, torch.tensor(tf_list, dtype=torch.float32), vord)
                repair_reqs.append((col_o, hybrid, tr[1], seam_mask, density_bucket(hybrid, args.n)))
                continue

            # Weighted niche pick (90% non-X-frame, 10% X-frame!)
            u = rng.random()
            acc = 0.0
            n_idx = 3
            for i_w, w_val in enumerate(niche_weights):
                acc += w_val
                if u <= acc:
                    n_idx = i_w
                    break
            plist = parent_lists[n_idx] if parent_lists[n_idx] else parent_lists[3]
            rank_i = int((rng.random() ** 1.7) * len(plist))
            col, bstr = plist[min(rank_i, len(plist) - 1)]
            if rng.random() < 0.5:
                col, bstr = flip_horizontal(args.n, col, bstr)
            tr = trace_cache.get((col, bstr))
            if tr is None:
                hits_t, tf_list, vord = trace_board_py(args.n, col, bstr)
                tr = (hits_t, tf_list, torch.tensor(tf_list, dtype=torch.float32), vord)
                trace_cache[(col, bstr)] = tr
            m_idxs = sample_mask_indices(args.n, tr[3], rng)
            d_req = density_bucket(bstr, args.n)
            if rng.random() < 0.15:
                d_req = max(0, min(3, d_req + rng.choice([-1, 1])))
            repair_reqs.append((col, bstr, tr[1], m_idxs, d_req))

        t_samp0 = time.time()
        n1 = int(args.samples * 0.35)
        n2 = int(args.samples * 0.35)
        repaired = []
        repaired.extend(model.infill_batch(args.n, repair_reqs[:n1], temperature=0.85, steps=args.decode_steps, device=device))
        repaired.extend(model.infill_batch(args.n, repair_reqs[n1 : n1 + n2], temperature=1.10, steps=args.decode_steps, device=device))
        repaired.extend(model.infill_batch(args.n, repair_reqs[n1 + n2 :], temperature=1.40, steps=args.decode_steps, device=device))
        t_samp = time.time() - t_samp0

        seen = set()
        unique_cands: list[tuple[int, str, int]] = []
        for col, bstr, d_req in repaired:
            if (col, bstr) not in seen and (col, bstr) not in pool:
                seen.add((col, bstr))
                cap = bucket_caps[d_req] if (d_req <= 1 and rng.random() < 0.55) else 0
                unique_cands.append((col, bstr, cap))

        if not unique_cands:
            continue

        in_tsv = tmp_dir / f"lns_gen{gen}_in_n{args.n}.tsv"
        out_tsv = tmp_dir / f"lns_gen{gen}_out_n{args.n}.tsv"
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
        b_bests, _b_counts, best_sparse = bucket_summary(pool, args.n)
        niches_after = partition_5_niches(pool, args.n, ref_board, ref_flip, x_thresh=14)
        n5_bests = [lst[0][1] if lst else 0 for lst in niches_after]
        best_non_x = max(n5_bests[:4])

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
            res_dir, args.n, "running" if gen < args.gens else "done",
            step_offset + gen, step_offset + args.gens,
            cum_evals, len(pool), history, global_best_board,
            {"hits": best_raw_cand[0], "col": best_raw_cand[1], "board": best_raw_cand[2], "gen": step_offset + gen},
            {"hits": best_boost_cand[0], "col": best_boost_cand[1], "board": best_boost_cand[2], "gen": step_offset + gen},
            plain_best, bucket_bests=b_bests, best_sparse=best_sparse,
        )

        print(
            f"[5N-LNS {gen:2d}/{args.gens}] loss={loss:.4f} (tr {t_train:.1f}s, inf {t_samp:.1f}s, novel {len(unique_cands)}) | "
            f"RAW: mean={raw_mean:.1f} top10={raw_top10:.1f} max={raw_max} | "
            f"NonX=[{n5_bests[0]},{n5_bests[1]},{n5_bests[2]},{n5_bests[3]}] (best={best_non_x}) X={n5_bests[4]} | GLOBAL={global_best}"
            + ("  <<< NEW RECORD!" if new_best_this_gen else ""),
            flush=True,
        )
        if new_best_this_gen:
            top_key, top_hits = max(pool.items(), key=lambda kv: kv[1])
            print(format_board(top_key[1], args.n, top_key[0]), flush=True)


if __name__ == "__main__":
    main()
