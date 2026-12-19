import sys, os, time, ctypes
ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x40)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from thick_designer import Thick, analyze, PASSES_2022
m = int(sys.argv[1]); maxc = int(sys.argv[2]); minM = int(sys.argv[3]); lim = int(float(sys.argv[4]))
t0 = time.time()
T = Thick(m, 2, PASSES_2022, max_calls=maxc, min_M=minM, node_limit=lim, max_steps=3000)
try:
    res = T.search(); status = 'complete'
except TimeoutError:
    res = T.results; status = 'TIMEOUT'
out = analyze(T, res)
print(status, 'nodes', T.nodes, 'accepted', len(out), 'time %.1f' % (time.time() - t0), flush=True)
for rho, A, H, mir in out[:30]:
    print('rho=%.3f' % rho, A.tolist(), H)
    print('   ', sorted(mir.items()))
