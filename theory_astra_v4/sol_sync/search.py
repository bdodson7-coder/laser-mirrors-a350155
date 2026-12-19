"""Optional numerical discovery, using cut.dll and the HiGHS interface bundled with SciPy."""
import os,sys,ctypes as ct,random,json,time
if os.name=='nt': ct.windll.kernel32.SetPriorityClass(ct.c_void_p(-1),64)
for k in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS','BLIS_NUM_THREADS','NUMEXPR_NUM_THREADS'): os.environ[k]='1'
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
lib=ct.CDLL(str(Path('rich.dll').resolve()))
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
if not path.exists():
 oldlib=ct.CDLL(str(Path('../../theory_astra_v3/cut.dll').resolve()))
 F0=np.zeros_like(F)
 K0=oldlib.setup(H,W,mask,int(sym),2,ct.c_void_p(F0.ctypes.data))
 to_new={tuple(k):i for i,k in enumerate(keys)}
 old=np.vstack([np.load('../../theory_astra_v3/'+f) for f in ('sharp_l2.npy','l2.npy','u_l2.npy')])
 old=np.unique(old,axis=0)
 C=np.zeros((len(old),K),np.int32)
 C[:,[to_new[tuple(k)] for k in F0[:K0]]]=old
 log('warm cuts',len(C))
def solve(b):
 global C
 V=np.zeros((K,M))
 off=np.zeros(K)
 col=0
 depths=F[:K,1:3].sum(1)
 for key,ii in groups.items():
  pivot=max(ii,key=lambda k:depths[k])
  if key[0]==-1:off[pivot]=1
  for k in ii:
   if k==pivot:continue
   V[k,col]=1
   V[pivot,col]=-b**int(depths[k]-depths[pivot])
   col+=1
 model=hs._Highs()
 model.setOptionValue('output_flag',False)
 model.setOptionValue('threads',1)
 model.setOptionValue('presolve','off')
 model.setOptionValue('primal_feasibility_tolerance',1e-7)
 model.setOptionValue('dual_feasibility_tolerance',1e-7)
 model.addCols(2*M,np.ones(2*M),np.zeros(2*M),np.full(2*M,1e6),0,[],[],[])
 def add(rows):
  if not len(rows):return
  mat=rows@V
  A=csr_matrix(np.hstack([mat,-mat]))
  model.addRows(len(rows),np.full(len(rows),-np.inf),-rows@off,A.nnz,A.indptr,A.indices,A.data)
 add(C)
 rows=np.zeros((1000,K),np.int32)
 for it in range(1000):
  model.setOptionValue('simplex_iteration_limit',35000)
  model.run()
  status=model.getModelStatus()
  if status!=hs.HighsModelStatus.kOptimal:
   log(b,it,len(C),status);break
  x=np.array(model.getSolution().col_value)
  wt=V@(x[:M]-x[M:])+off
  if x.sum()>5500000:log('large',b,x.sum());break
  grow(1000)
  while True:
   num=lib.cuts(ct.c_void_p(wt.ctypes.data),len(rows),ct.c_void_p(rows.ctypes.data),it*61%N,N,ct.c_double(5e-7))
   if num or N==len(pool):break
   grow(N*2)
  new=np.unique(rows[:num],axis=0)
  if it%5==0 or num==0:log(b,it,N,len(C),len(new),round(x.sum(),3))
  if num==0:
   log('candidate',b)
   Path(prefix+'_'+str(b)+'.json').write_text(json.dumps([b,shape,sym,[[k,x] for k,x in zip(keys,wt) if abs(x)>1e-10]]))
   break
  if len(new)>140:
   v=new@wt/new.sum(1)
   new=new[np.argsort(v)[-140:]]
  if it%5==4 and len(C)>2400:
   slack=np.array(model.getSolution().row_value)+C@off
   keep=slack>=np.partition(slack,-1900)[-1900]
   rm=np.where(~keep)[0].astype(np.int32)
   model.deleteRows(len(rm),rm)
   C=C[keep]
  C=np.vstack([C,new])
  add(new)
  if it%20==19:np.save(path,C)
 np.save(path,C)
for a in sys.argv[3:]:solve(float(a))




