from crossing import v3,D,ctypes as ct
from scipy.optimize import linprog
from scipy.sparse import csr_matrix,hstack,vstack
import numpy as np
import json,random,sys,time
from itertools import product
tag=sys.argv[1]
shape=['1110','1111','1111','0111'] if tag=='l' else ['1111']*4
lib=ct.CDLL(str((v3/'cut.dll').resolve()))
F=np.zeros((20000,8),np.int32)
K=lib.setup(4,4,int(''.join(shape)[::-1],2),1,2,ct.c_void_p(F.ctypes.data))
keys=F[:K].tolist()
group={}
for k,(_,i,j,*key) in enumerate(keys):group.setdefault(tuple(key),[]).append((k,i+j))
assert tag=='l'
C=np.load(v3/'sharp_l2.npy')
assert C.shape[1]==K
N=0
pool=list(range(2**sum(line.count('1') for line in shape)))
random.Random(47).shuffle(pool)
pool.remove((1<<14)-1)
pool.insert(0,(1<<14)-1)
def grow(n):
  global N
  while N<n:
    lib.add(pool[N])
    N+=1
def constraints(b):
  A=[]
  rhs=[]
  def row():
    return np.zeros(2*K+60)
  def charge(out,key,c):
    for k,d in group.get(key,[]):
      out[k]+=c*b**d
      out[K+k]-=c*b**d
  for I,(p,q) in enumerate(product(range(3),repeat=2)):
    for J,(u,v) in enumerate(D):
      for k in range(3):
        new=row()
        charge(new,(p,q,u,v,k),-1)
        new[2*K+6*I+J]=1
        A.append(new)
        rhs.append(0)
    for j in (1,-1):
      new=row()
      old,dest=((0,2,1)[p],q) if j==1 else (q,(0,2,1)[p])
      i=-j if old==2 else j
      coeff=b**max(0,-j)
      charge(new,(-1,-1,0,0,-1),-coeff)
      charge(new,(p,q,0,0,-1),-coeff)
      new[2*K+6*I:2*K+6*I+6]=-coeff
      new[2*K+54+3*(i==-1)+old]+=1
      new[2*K+54+3*(j==-1)+dest]-=b**(-j)
      A.append(new)
      rhs.append(-1)
  return csr_matrix(A),np.array(rhs)
def run(b):
  global C
  A,R=constraints(b)
  rows=np.zeros((300,K),np.int32)
  cost=np.r_[np.ones(2*K),np.zeros(60)]
  for n in range(100):
    L=csr_matrix(C)
    mat=vstack((A,hstack((L,-L,csr_matrix((len(C),60))))),format='csc')
    ans=linprog(cost,A_ub=mat,b_ub=np.r_[R,np.zeros(len(C))],bounds=[(0,1e8)]*(2*K)+[(None,None)]*60,options={'threads':1})
    print(b,n,ans.message,ans.fun,flush=True)
    if not ans.success or ans.fun>1e7:return
    wts=ans.x[:K]-ans.x[K:2*K]
    grow(1024)
    k=lib.cuts(ct.c_void_p(wts.ctypes.data),len(rows),ct.c_void_p(rows.ctypes.data),0,N,ct.c_double(1e-7))
    if not k:
      path=f'candidate_{b}.json'
      with open(path,'w') as f:json.dump([str(b),shape,True,[[key,int(np.floor(w))] for key,w in zip(keys,wts*10**8) if int(np.floor(w))]],f)
      with open(f'token_{b}.json','w') as f:json.dump([int(round(x*1e8)) for x in ans.x[-6:]],f)
      print(path,flush=True)
      return
    C=np.unique(np.vstack((C,rows[:k])),axis=0)
for b in sys.argv[2:]:
  run(float(b))
