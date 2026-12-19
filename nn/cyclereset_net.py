"""Train a compact C4/C6 ResetNet and run cycle-guided Java walks on its edits."""
from __future__ import annotations

import argparse
import csv
import os
import random
import re
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path
import sys

os.environ["OMP_NUM_THREADS"] = os.environ["MKL_NUM_THREADS"] = "1"
os.environ["OPENBLAS_NUM_THREADS"] = "1"
if __package__:
    # Existing project modules use sibling imports when launched as scripts.
    sys.path.insert(0, str(Path(__file__).resolve().parent))
if __name__ == "__main__" and os.name == "nt":
    import ctypes
    kernel = ctypes.windll.kernel32
    kernel.SetPriorityClass(-1, 0x40)  # IDLE_PRIORITY_CLASS, also inherited by java
    kernel.SetProcessAffinityMask(-1, 63)

import torch
from torch import nn
from torch.nn import functional as F

from infiller import (COL_BASE, DENS_BASE, SIZE_BASE, TIER_BASE, TOK_MASK,
                      PREFIX_LEN, build_ray_rel_matrix, trace_board_py)
from model import CHAR_TO_TOK, TOK_TO_CHAR, build_geom_features, density_bucket
from patternboost import (PROJECT_DIR, bucket_summary, load_existing_history,
                          load_plain_best, load_pool, ref_sim_py, write_live_state)
from resetnet import ResetNet

RES = PROJECT_DIR / "results"
TMP = PROJECT_DIR / "tmp"
POOL = PROJECT_DIR / "data/pool_n7.tsv"
CKPT = PROJECT_DIR / "checkpoints/cyclereset_n7.pt"
HIST = RES / "nn_history_n7.csv"
N = 7
T = PREFIX_LEN + N*N


class CycleNet(ResetNet):
    def __init__(self):
        super().__init__(d_model=96, n_heads=4, n_layers=3)
        # Global auxiliary regressions: length of C4/C6 replays and both depths.
        self.spring_head = nn.Linear(96, 4)
        self.spring_head.apply(self._init_weights)


@dataclass(frozen=True)
class Label:
    hits: int
    col: int
    flat: str
    mask4: int
    mask6: int
    l4: int
    l6: int
    depth: int
    mixed: int
    asym: int


def java(threads, *args):
    cmd = ["java", f"-XX:ActiveProcessorCount={threads}", "-XX:+UseSerialGC", "-Xmx512m",
           "CycleResetSearch", *map(str, args)]
    return subprocess.run(cmd, cwd=PROJECT_DIR, capture_output=True, text=True,
                          creationflags=getattr(subprocess, "IDLE_PRIORITY_CLASS", 0),
                          check=True).stdout


def refresh(labels, pool):
    todo = TMP / "cycle_unlabeled.tsv"
    out = TMP / "cycle_labels.tsv"
    with todo.open("w") as f:
        for key, hits in pool.items():
            if key not in labels:
                f.write(f"{hits}\t{key[0]}\t{key[1]}\n")
    if not todo.stat().st_size:
        return
    java(1, "--labels", todo, out)
    for row in out.read_text().splitlines():
        h, c, flat, *rest = row.split("\t")
        labels[int(c), flat] = Label(int(h), int(c), flat, *map(int, rest[:7]))


def choose(labels, top):
    ranked = list(labels.values())
    selected = {}
    # Include both types of broad repeats, deep compositions, and the hit leaders.
    for score in (lambda a: a.hits, lambda a: a.hits + a.l4,
                  lambda a: a.hits + 2*a.l6 + 20*a.asym,
                  lambda a: a.hits + 28*a.mixed + 12*a.depth + 20*a.asym):
        for a in sorted(ranked, key=score, reverse=True)[:top]:
            selected[a] = None
    return list(selected)


def encode(examples, device):
    geom = [build_geom_features(7, c, torch.device("cpu")) for c in range(7)]
    tokens, aux = [], []
    feats = torch.zeros(len(examples), T, 18)
    for i, a in enumerate(examples):
        h, trace, _ = trace_board_py(7, a.col, a.flat)
        if h != a.hits:
            raise ValueError("Java/Python trace mismatch")
        tokens.append([SIZE_BASE+6, TIER_BASE+int(h < 340), DENS_BASE+density_bucket(a.flat, 7),
                       COL_BASE+a.col, *[CHAR_TO_TOK[ch] for ch in a.flat]])
        feats[i, :, :8] = geom[a.col]
        # Two exact cycle masks, plus their orthogonal neighborhoods.
        for c, row in enumerate(trace):
            r, k = divmod(c, 7)
            near = sum(1 << (y*7+x) for y, x in ((r-1,k),(r+1,k),(r,k-1),(r,k+1))
                       if 0 <= y < 7 and 0 <= x < 7)
            row.extend([(a.mask4 >> c)&1, (a.mask6 >> c)&1,
                        int(bool(near & a.mask4)), int(bool(near & a.mask6))])
        feats[i, PREFIX_LEN:, 8:] = torch.tensor(trace)
        aux.append([a.l4/200, a.l6/150, a.depth/5, a.mixed/5])
    return torch.tensor(tokens, device=device), feats.to(device), torch.tensor(aux, device=device)


def masked(toks, feats):
    # 35% C4, 40% C6, 25% random, with fallback to the other available cycle.
    B = len(toks)
    rand = torch.rand(B, 1, device=toks.device)
    c4, c6, near4, near6 = feats[:, PREFIX_LEN:, 14:].unbind(-1)
    use6 = ((rand < .40) | ~c4.bool().any(1, keepdim=True)) & c6.bool().any(1, keepdim=True)
    weight = torch.where(use6, c6 + .26*near6, c4 + .26*near4)
    score = torch.rand_like(weight) + (rand < .75)*weight
    size = torch.randint(3, 12, (B, 1), device=toks.device)
    holes = score.argsort(1, descending=True).argsort(1) < size
    holes = F.pad(holes, (PREFIX_LEN, 0), value=False)
    ft = feats.clone()
    ft[:, :, 8:14].masked_fill_(holes.unsqueeze(-1), 0)
    return toks.masked_fill(holes, TOK_MASK), ft, holes


def train(model, opt, scaler, tensors, rel, args):
    model.train()
    toks, feats, aux = tensors
    losses = []
    for _ in range(args.epochs):
        for idx in torch.randperm(len(toks), device=toks.device).split(args.batch):
            x, ft, holes = masked(toks[idx], feats[idx])
            opt.zero_grad(set_to_none=True)
            with torch.amp.autocast("cuda", dtype=torch.float16):
                logits, pred = model(x, ft, rel)
                cell = F.cross_entropy(logits[holes], toks[idx][holes], label_smoothing=.03)
                reg = F.mse_loss(pred, aux[idx])
                loss = cell + .5*reg
            scaler.scale(loss).backward()
            scaler.unscale_(opt)
            nn.utils.clip_grad_norm_(model.parameters(), 1.)
            scaler.step(opt)
            scaler.update()
            losses.append(torch.stack([loss.detach(), reg.detach()]))
    stats = torch.stack(losses).mean(0)
    if not torch.isfinite(stats).all():
        raise ValueError("Nonfinite training loss")
    torch.save(model.state_dict(), CKPT)
    return stats.tolist()


@torch.no_grad()
def generate(model, examples, tensors, rel, args, pool):
    model.eval()
    toks, feats, _ = tensors
    leaders = sorted(range(len(examples)), key=lambda i: examples[i].hits, reverse=True)[:96]
    nested = sorted((i for i, a in enumerate(examples) if a.asym and a.mixed),
                    key=lambda i: examples[i].hits+examples[i].l6, reverse=True)[:192]
    parents = [random.choice(nested if nested and random.random()<.7 else leaders)
               for _ in range(args.samples)]
    edits = {}
    for start in range(0, len(parents), args.batch):
        idx = parents[start:start+args.batch]
        x, ft, holes = masked(toks[idx], feats[idx])
        x[:, 1] = TIER_BASE
        temp = random.choice([.82, 1., 1.25])
        for step in range(3):
            with torch.amp.autocast("cuda", dtype=torch.float16):
                logits, _ = model(x, ft, rel)
            probs = F.softmax(logits.float()/temp, dim=-1)
            values = torch.multinomial(probs.reshape(-1, 3), 1).view_as(x)
            conf = probs.gather(-1, values.unsqueeze(-1)).squeeze(-1)
            order = conf.masked_fill(~holes, -1).argsort(1, descending=True).argsort(1)
            fill = holes & (order < (holes.sum(1, keepdim=True)+2-step)//(3-step))
            x = torch.where(fill, values, x)
            holes &= ~fill
        for i, row in zip(idx, x[:, PREFIX_LEN:].tolist()):
            key = examples[i].col, "".join(TOK_TO_CHAR[v] for v in row)
            if key not in pool:
                edits[key] = None
    return list(edits)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gens", type=int, default=6)
    ap.add_argument("--samples", type=int, default=1024)
    ap.add_argument("--steps", type=int, default=9000)
    ap.add_argument("--threads", type=int, choices=range(1, 6), default=4)
    ap.add_argument("--epochs", type=int, default=4)
    ap.add_argument("--batch", type=int, default=64)
    ap.add_argument("--top", type=int, default=480)
    ap.add_argument("--seed", type=int, default=6472)
    args = ap.parse_args()
    if min(args.gens, args.samples, args.steps, args.epochs, args.batch, args.top) < 1:
        ap.error("all budgets must be positive")
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    random.seed(args.seed)
    torch.manual_seed(args.seed)
    device = torch.device("cuda")
    print("CycleNet", torch.cuda.get_device_name(0), args, flush=True)
    for folder in (RES, TMP, CKPT.parent):
        folder.mkdir(exist_ok=True)
    model = CycleNet().to(device)
    if CKPT.exists():
        model.load_state_dict(torch.load(CKPT, weights_only=True, map_location=device))
    rel = build_ray_rel_matrix(7, device)
    opt = torch.optim.AdamW(model.parameters(), lr=5e-4, weight_decay=.02)
    scaler = torch.amp.GradScaler("cuda")
    pool = load_pool(POOL)
    history, offset = load_existing_history(HIST)
    plain = load_plain_best(RES, 7)
    labels = {}
    start = time.monotonic()
    evaluations = 0
    best = None
    raw = boost = None

    def live(gen, status):
        nonlocal best
        (col, flat), h = max(pool.items(), key=lambda kv: kv[1])
        if best is None or h > best["hits"]:
            if ref_sim_py(flat, 7, col) != h:
                raise ValueError("Incumbent mismatch")
            best = dict(col=col, board=flat, hits=h, gen=offset+gen)
        buckets, _, sparse = bucket_summary(pool, 7)
        write_live_state(RES, 7, status, offset+gen, offset+args.gens, evaluations, len(pool),
                         history, best, raw, boost, plain, buckets, sparse)

    live(0, "running")
    for gen in range(1, args.gens+1):
        refresh(labels, pool)
        examples = choose(labels, args.top)
        tensors = encode(examples, device)
        loss, aux = train(model, opt, scaler, tensors, rel, args)
        edits = generate(model, examples, tensors, rel, args, pool)
        if not edits:
            raise RuntimeError("No novel edits")
        print(f"gen={gen} train={len(examples)} loss={loss:.5f} aux={aux:.5f} edits={len(edits)} "
              f"peak_cuda_MiB={torch.cuda.max_memory_allocated()/2**20:.1f}", flush=True)
        src = TMP / "cycle_edits.tsv"
        out = TMP / "cycle_boost.tsv"
        src.write_text("".join(f"{c}\t{b}\n" for c, b in edits))
        log = java(args.threads, "--boost", src, out, args.steps, args.threads, args.seed+gen*100)
        print(log.strip(), flush=True)
        evaluations += int(re.findall(r"evals=(\d+)", log)[-1])
        rows = [row.split("\t") for row in out.read_text().splitlines()]
        if len(rows) != len(edits):
            raise ValueError("Incomplete Java output")
        raw_hits, boosted_hits = ([int(r[c]) for r in rows] for c in (0, 1))
        ir = raw_hits.index(max(raw_hits))
        ib = boosted_hits.index(max(boosted_hits))
        raw = dict(hits=raw_hits[ir], col=edits[ir][0], board=edits[ir][1], gen=offset+gen)
        boost = dict(hits=boosted_hits[ib], col=int(rows[ib][2]), board=rows[ib][3], gen=offset+gen)
        for b in (raw, boost):
            if ref_sim_py(b["board"], 7, b["col"]) != b["hits"]:
                raise ValueError("Neural record mismatch")
        pool = load_pool(POOL)  # Java is the only pool writer.
        elapsed = round(time.monotonic()-start, 1)
        entry = dict(gen=gen, elapsed_sec=elapsed, cum_evals=evaluations, loss=round(loss, 5))
        for name, scores in (("raw", raw_hits), ("boost", boosted_hits)):
            top = sorted(scores, reverse=True)[:10]
            entry[name+"_mean"] = round(sum(scores)/len(scores), 1)
            entry[name+"_top10"] = round(sum(top)/len(top), 1)
            entry[name+"_max"] = top[0]
        entry.update(global_best=max(pool.values()), pool_size=len(pool))
        if not HIST.exists():
            HIST.write_text("gen,elapsed_sec,cum_evals,train_loss,raw_mean,raw_top10_mean,raw_max,"
                            "boost_mean,boost_top10_mean,boost_max,global_best,pool_size\n")
        with HIST.open("a", newline="") as f:
            csv.writer(f).writerow(entry.values())
        history.append(dict(step=offset+gen, **entry))
        live(gen, "done" if gen == args.gens else "running")
        report = (RES / "cycle_reset_neural_7x7.txt").read_text()
        for name, b in (("raw", raw), ("boost", boost)):
            report += (f"\nn=7\nhits={b['hits']}\ncol={b['col']}\ncategory={name}\n"
                       f"refSim=OK\n\n" + " "*b["col"] + "V\n"
                       + "\n".join(b["board"][i:i+7] for i in range(0,49,7)) + "\n")
        (RES / f"cycle_gen_{offset+gen}.txt").write_text(report)
        print(entry, flush=True)


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as exc:
        print(exc.stdout, exc.stderr, flush=True)
        raise

