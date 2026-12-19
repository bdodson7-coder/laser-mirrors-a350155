"""Optional numerical discovery, using cut.dll and the HiGHS interface bundled with SciPy."""
import os,sys,ctypes as ct,random,json,time
if os.name=='nt': ct.windll.kernel32.SetPriorityClass(ct.c_void_p(-1),64)
for k in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS'): os.environ[k]='1'
import numpy as np
from scipy.optimize._highspy import _core as hs
from scipy.sparse import csr_matrix
from pathlib import Path
start=time.time()
def log(*a):print(round(time.time()-start,2),*a,flush=True)
tag,mode=sys.argv[1],int(sys.argv[2])
shapes={'s':'111/111/111','t':'111/111/111/010','a':'1110/1111/1110/0100','b':'1110/1110/1111/0010','c':'1110/1111/1111/0100','d':'1100/1110/0111/0011','e':'0110/1111/1111/0110','f':'1110/1111/1110/0110','r':'1111/1111/1111','g':'1110/1110/1111/0011','h':'1100/1110/1111/0011','i':'1111/1110/1100/1000','j':'0011/0111/1111/1110','k':'1110/1111/1111/0110','l':'1110/1111/1111/0111','m':'1111/1111/1111/1111'}
shape=shapes.get(tag,tag).split('/')
H,W=len(shape),len(shape[0])
sym=H==W and all(shape[i][j]==shape[j][i] for i in range(H) for j in range(H))
mask=int(''.join(shape)[::-1],2); m=mask.bit_count()
lib=ct.CDLL(str(Path('cut.dll').resolve()))
F=np.zeros((20000,8),np.int32)
K=lib.setup(H,W,mask,int(sym),mode,ct.c_void_p(F.ctypes.data))
keys=F[:K].tolist()
groups={}
for k,(o,i,j,*key) in enumerate(keys):
 if key[-1]!=2: groups.setdefault(tuple(key),[]).append(k)
M=sum(map(len,groups.values()))-len(groups)
log(tag,mode,sym,m,K,M)
pool=list(range(1<<m))
if sym:
 cells=[(i,j) for i,line in enumerate(shape) for j,q in enumerate(line) if q=='1']
 T=[cells.index((j,i)) for i,j in cells]
 pool=[s for s in pool if s<=sum((s>>i&1)<<k for i,k in enumerate(T))]
random.Random(47).shuffle(pool)
pool.remove((1<<m)-1);pool.insert(0,(1<<m)-1)
N=0
def grow(limit):
 global N
 while N<min(limit,len(pool)):lib.add(pool[N]);N+=1
prefix=tag.replace('/','-')+str(mode)
path=Path(prefix+'.npy')
C=np.load(path) if path.exists() else np.empty((0,K),np.int32)
source=Path(sys.argv[3])
W0={tuple(k): x for k,x in json.loads(source.read_text())[3]}
W0=np.array([W0.get(tuple(k),0) for k in keys])

from itertools import product
C=np.load("u_l2.npy")
keys0=np.arange(K)
pats=list(product(range(3),repeat=2))
offsets=[(-1,0),(-1,1),(1,0),(1,1),(0,-1),(0,2)]
index={tuple(k):j for j,k in enumerate(keys)}
depths=F[:K,1:3].sum(1)
def solve(q,shift,target):
 global C
 B=2.31267407
 model=hs._Highs()
 model.setOptionValue('output_flag',False)
 model.setOptionValue('threads',1)
 model.setOptionValue('presolve','off')
 model.setOptionValue('primal_feasibility_tolerance',1e-7)
 model.setOptionValue('dual_feasibility_tolerance',1e-7)
 model.addCols(2*K,np.ones(2*K),np.zeros(2*K),np.full(2*K,1e5),0,[],[],[])
 def add(rows,rhs):
  if not len(rows):return
  A=csr_matrix(np.hstack([rows,-rows]))
  model.addRows(len(rows),np.full(len(rows),-np.inf),rhs,A.nnz,A.indptr,A.indices,A.data)
 add(C,np.zeros(len(C)))
 # each term index has a precomputed contribution per position
 a=np.zeros((8,9,K))
 t=np.zeros((8,9,6,3,K))
 for k,(o,i,j,p,r,u,v,z) in enumerate(keys):
  if p<0:a[:i+j+2,:,k]=q**(i+j)
  elif z<0:a[:i+j+2,3*p+r,k]=q**(i+j)
  else:t[:i+j+2,3*p+r,offsets.index((u,v)),z,k]=q**(i+j)
 def minima(w):
  codes=(t@w).argmin(axis=3)
  g=a+t[np.arange(8)[:,None,None],np.arange(9)[None,:,None],np.arange(6)[None,None,:],codes].sum(axis=2)
  return g
 def separate(w):
  g=minima(w)
  bad=[]
  for z in range(-shift,8):
   y=-1-2*shift-z
   J=g[max(0,y+1)]*q**(-y)*B**(-shift)
   L=g[z+1]*q**(-z)*B**(-shift) if z<7 else g[0]*0
   x=J@w
   v=L@w
   for row in J+L[v.argmin()]:
    if row@w<target-1e-5:bad.append(row)
   if z<7:
    for row in L+J[x.argmin()]:
     if row@w<target-1e-5:bad.append(row)
  return np.unique(bad,axis=0)
 rows=np.zeros((1000,K),np.int32)
 grow(600)
 for it in range(400):
  model.setOptionValue('simplex_iteration_limit',18000)
  model.run()
  status=model.getModelStatus()
  if status!=hs.HighsModelStatus.kOptimal:
   log(q,shift,target,it,len(C),status);break
  x=np.array(model.getSolution().col_value)
  wt=x[:K]-x[K:]
  if x.sum()>800000:log('large',target,x.sum());break
  bad=separate(wt-W0)
  if len(bad):add(-bad,-bad@W0-target)
  while True:
   num=lib.cuts(ct.c_void_p(wt.ctypes.data),len(rows),ct.c_void_p(rows.ctypes.data),0,N,ct.c_double(5e-7))
   if num or len(bad) or N==len(pool):break
   grow(N*2)
  new=np.unique(rows[:num],axis=0)
  if it%5==0 or num==0:log(q,shift,target,it,N,len(C),len(new),len(bad),round(x.sum(),3))
  if num==0 and not len(bad):
   log('candidate',target)
   Path('opt_'+str(q)+'_'+str(shift)+'_'+str(target)+'.json').write_text(json.dumps([q,shape,sym,[[k,x] for k,x in zip(keys,wt) if abs(x)>1e-10]]))
   break
  if len(new)>110:
   v=new@wt/new.sum(1)
   new=new[np.argsort(v)[-110:]]
  if len(new):
   C=np.vstack([C,new]);add(new,np.zeros(len(new)))
for arg in sys.argv[4:]:
 q,sh,target=arg.split(',')
 solve(float(q),int(sh),int(target))
