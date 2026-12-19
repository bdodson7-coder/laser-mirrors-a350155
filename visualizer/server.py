"""
Lightweight local HTTP server for the Live Laser Learning Visualizer.
Serves visualizer/index.html and /api/state (from results/live_state.json).

Usage:
  python visualizer/server.py --port 8765
"""

from __future__ import annotations
import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INDEX_HTML = Path(__file__).resolve().parent / "index.html"
GALLERY_HTML = Path(__file__).resolve().parent / "gallery.html"
LAB_HTML = Path(__file__).resolve().parent / "lab.html"
LIVE_STATE = ROOT / "results" / "live_state.json"

PUBLISHED_REF = {
    7: "\\\\...\\\\.\\\\.\\\\...\\\\\\..../.\\....\\\\/...\\\\.//.\\\\...//",
    8: "\\\\....\\\\.\\\\..\\\\...\\\\\\\\.....\\\\...../..\\....\\\\//...\\\\..//.\\\\....//",
}


def flip_h(board_str: str, n: int) -> str:
    out = []
    for r in range(n):
        for ch in board_str[r * n : (r + 1) * n][::-1]:
            out.append("/" if ch == "\\" else ("\\" if ch == "/" else "."))
    return "".join(out)


def load_landscape(n: int, limit: int = 1200) -> list[dict]:
    pool_path = ROOT / "data" / f"pool_n{n}.tsv"
    if not pool_path.exists():
        return []
    ref = PUBLISHED_REF.get(n)
    ref_f = flip_h(ref, n) if ref else None
    items = []
    # Pool is already saved sorted descending; read up to 6000 lines for instant response!
    with pool_path.open("r", encoding="utf-8") as f:
        for i_ln, line in enumerate(f):
            if i_ln >= 6000:
                break
            parts = line.strip().split("\t")
            if len(parts) != 3:
                continue
            hits, col, bstr = int(parts[0]), int(parts[1]), parts[2]
            if len(bstr) != n * n:
                continue
            items.append((hits, col, bstr))
    items.sort(key=lambda x: x[0], reverse=True)
    chosen = items[:400]
    rest = items[400:]
    if rest and limit > 400:
        stride = max(1, len(rest) // (limit - 400))
        chosen.extend(rest[::stride][: limit - 400])
    out = []
    for hits, col, bstr in chosen:
        d428 = min(hamming(bstr, ref), hamming(bstr, ref_f)) if ref else 99
        out.append({
            "hits": hits,
            "col": col,
            "mirrors": len(bstr) - bstr.count("."),
            "dist428": d428,
            "bucket": density_bucket(bstr, n),
            "board": bstr,
        })
    return out


def density_bucket(board_str: str, n: int) -> int:
    mirrors = len(board_str) - board_str.count(".")
    frac = mirrors / float(n * n)
    if frac <= 0.56:
        return 0
    if frac <= 0.70:
        return 1
    if frac <= 0.82:
        return 2
    return 3


def hamming(a: str, b: str) -> int:
    return sum(1 for x, y in zip(a, b) if x != y)


def load_top_boards(n: int, bucket_filter: str, limit: int = 24) -> list[dict]:
    pool_path = ROOT / "data" / f"pool_n{n}.tsv"
    if not pool_path.exists():
        return []
    items = []
    with pool_path.open("r", encoding="utf-8") as f:
        for i_ln, line in enumerate(f):
            if i_ln >= 5000:
                break
            parts = line.strip().split("\t")
            if len(parts) != 3:
                continue
            hits, col, bstr = int(parts[0]), int(parts[1]), parts[2]
            if len(bstr) != n * n:
                continue
            b_idx = density_bucket(bstr, n)
            if bucket_filter != "all" and str(b_idx) != bucket_filter:
                continue
            items.append((hits, col, bstr, b_idx))
    items.sort(key=lambda x: x[0], reverse=True)
    selected = []
    seen_boards: list[str] = []
    for hits, col, bstr, b_idx in items:
        if all(hamming(bstr, prev) >= 4 for prev in seen_boards):
            seen_boards.append(bstr)
            selected.append({
                "hits": hits,
                "col": col,
                "board": bstr,
                "bucket": b_idx,
                "mirrors": len(bstr) - bstr.count("."),
            })
            if len(selected) >= limit:
                break
    return selected


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt: str, *args) -> None:
        return  # quiet logs

    def _send(self, code: int, content_type: str, body: bytes) -> None:
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        from urllib.parse import urlparse, parse_qs
        parsed = urlparse(self.path)
        path = parsed.path
        if path in ("/", "/index.html"):
            self._send(200, "text/html; charset=utf-8", INDEX_HTML.read_bytes())
        elif path in ("/gallery", "/gallery.html"):
            self._send(200, "text/html; charset=utf-8", GALLERY_HTML.read_bytes())
        elif path in ("/lab", "/lab.html"):
            self._send(200, "text/html; charset=utf-8", LAB_HTML.read_bytes())
        elif path == "/api/landscape":
            n = 7
            if LIVE_STATE.exists():
                try:
                    n = int(json.loads(LIVE_STATE.read_text(encoding="utf-8")).get("n", 7))
                except Exception:
                    pass
            pts = load_landscape(n, 1600)
            self._send(200, "application/json; charset=utf-8", json.dumps({"n": n, "points": pts}).encode("utf-8"))
        elif path == "/api/top":
            qs = parse_qs(parsed.query)
            n = 7
            if LIVE_STATE.exists():
                try:
                    n = int(json.loads(LIVE_STATE.read_text(encoding="utf-8")).get("n", 7))
                except Exception:
                    pass
            bucket = qs.get("bucket", ["all"])[0]
            limit = min(48, max(4, int(qs.get("limit", ["24"])[0])))
            boards = load_top_boards(n, bucket, limit)
            self._send(200, "application/json; charset=utf-8", json.dumps({"n": n, "boards": boards}).encode("utf-8"))
        elif path == "/api/state":
            if LIVE_STATE.exists():
                try:
                    data = LIVE_STATE.read_bytes()
                    json.loads(data)  # ensure valid JSON
                    self._send(200, "application/json; charset=utf-8", data)
                    return
                except Exception:
                    pass
            fallback = json.dumps({"status": "waiting", "n": 7, "history": [], "boards": {}}).encode("utf-8")
            self._send(200, "application/json; charset=utf-8", fallback)
        else:
            self._send(404, "text/plain; charset=utf-8", b"Not Found")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8765)
    args = ap.parse_args()
    srv = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"Live Laser Visualizer running at http://{args.host}:{args.port}", flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()
