import sys, os, time, ctypes
ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x40)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from joint_frame import JF
m = 5; th = (0, 2, 0, 2)
labels = [(s, k) for s in 'TBLR' for k in (0, 1, 'c', -2, -1)]
t0 = time.time()
for P in [('B', k) for k in (0, 1, 'c', -2, -1)]:
    for Q in [(s, k) for s in 'BR' for k in (0, 1, 'c', -2, -1)]:
        J = JF(m, th, P, Q, labels, max_calls=10, node_limit=int(2e7), minM=2)
        try:
            res = J.search(); st = 'ok'
        except TimeoutError:
            res = J.results; st = 'TIMEOUT'
        print('P=%s Q=%s %s nodes=%d accepted=%d t=%.0f' % (P, Q, st, J.nodes, len(res), time.time() - t0), flush=True)
        for ring0, iface, rec in res[:10]:
            print('    ', rec, {k: v for k, v in iface.items() if v is not None}, sorted((c, v) for c, v in ring0.items() if v != '.'), flush=True)
print('DONE %.0f' % (time.time() - t0))
