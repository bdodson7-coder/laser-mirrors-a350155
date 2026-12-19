"""Tighter 3x3 certificate: Perron weights of M3 = [[3,18,46],[2,9,18],[2,2,3]], gamma = 19773/1000.

The weights are the Perron vector of the cycle matrix M3 (see critical_cycles.py), scaled by 10^7 and
rounded.  psi and chi are both computed by exact integer Bellman-Ford started from zero, so E and H
are the least spreads possible for these weights and for theta = 13.
"""
import json, time
import numpy as np
from make_certificates import (edge_arrays, out_in_counts, int_longest_path_np, hits_certificate,
                               summary_entry, update_summary, CERT_DIR)

M = np.array([[3, 18, 46], [2, 9, 18], [2, 2, 3]], dtype=float)
ev, V = np.linalg.eig(M)
i = int(np.argmax(ev.real)); rho = ev[i].real; s = np.abs(V[:, i].real); s /= s[0]
print("rho(M3) =", repr(rho), " Perron vector", s)
N, P, src, dst, pin, pout, h = data = edge_arrays(3)
outc, inc = out_in_counts(3, pin, pout)
for p, q in [(19773, 1000), (19774, 1000)]:
    W = np.array([int(round(x * 10 ** 7)) for x in s], dtype=np.int64)
    c = q * (outc @ W) - p * (inc @ W)
    t = time.time()
    psi, it = int_longest_path_np(N, src, dst, c, max_iter=60000)
    print(f"gamma={p}/{q}: {'certified' if psi is not None else 'not converged'} after {it} BF rounds ({time.time()-t:.0f}s)", flush=True)
    if psi is not None:
        psi = [int(x) - int(min(psi)) for x in psi]
        cert = {"k": 3, "gamma_p": p, "gamma_q": q, "weights": [int(x) for x in W], "psi": psi,
                "spread_psi": max(psi) - min(psi), "bf_iterations": int(it)}
        th, th_star = hits_certificate(3, data)
        cert.update(th)
        name = f"cert_k3_g{p}_{q}.json"
        (CERT_DIR / name).write_text(json.dumps(cert))
        update_summary(name, summary_entry(cert, th_star))
        print("  E =", cert["spread_psi"] / q, " theta =", th["theta_n"] / th["theta_d"],
              f"(LP optimum {th_star})", " H =", th["spread_chi"] / th["theta_d"])
        break
