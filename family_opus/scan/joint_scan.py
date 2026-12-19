import sys, os, time, ctypes
ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x40)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from joint_designer import Joint, analyze
m = 5
labels = [(s, k) for s in 'TBLR' for k in (0, 1, 'c', -2, -1)]
maxc = int(sys.argv[1]) if len(sys.argv) > 1 else 10
t0 = time.time()
for P in [('T', 0), ('T', 1), ('T', 'c')]:
    for Q in labels:
        if Q == P: continue
        J = Joint(m, P, Q, labels, max_calls=maxc, max_resets=3)
        res = J.search()
        out = analyze(res)
        best = out[0][0] if out else 0
        print('P=%s Q=%s nodes=%d accepted=%d best_rho=%.3f t=%.0f' % (P, Q, J.nodes, len(out), best, time.time() - t0), flush=True)
        for rho, labs, A, H, mir, iface in out[:5]:
            if rho >= 3.99:
                print('   rho=%.3f' % rho, labs, A.tolist(), H, iface, sorted(mir.items()), flush=True)
print('DONE', time.time() - t0)
