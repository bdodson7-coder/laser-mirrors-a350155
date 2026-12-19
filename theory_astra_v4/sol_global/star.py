from crossing import charges,D
from scipy.optimize import linprog
from scipy.sparse import coo_matrix
from itertools import product
import json, sys
F=(0,2,1)
keys={(sign,*c):i for i,(sign,c) in enumerate(product((1,-1),product(range(3),repeat=5)))}
def states(j,pat):
    g=dict(zip([(0,0),(0,1)]+D,pat))
    if j==-1:g={pos:F[a] for pos,a in g.items()}
    c=int(j==-1)
    center=F[g[0,c]]
    if center==0:dr,dc=0,j
    else:dr,dc=(j if center==1 else -j),0
    def state(c,center,dr,dc):
        cells=[g[-dr,c-dc],g[dr,c+dc]]
        cells+= [g[dc,c+dr],g[-dc,c-dr]]
        return keys[(dr+dc,center,*cells)]
    return state(c,center,dr,dc),state(1-c,g[0,1-c],0,j)
def run(b):
    t=charges(b)
    rr=[];cc=[];xx=[];R=[]
    for j in (1,-1):
      for pat in product(range(3),repeat=8):
        p,q,*rest=pat
        cost=t[-1,-1,0,0,-1]+t[p,q,0,0,-1]+sum(t[p,q,u,v,k] for (u,v),k in zip(D,rest))
        i,k=states(j,pat)
        rr.extend((len(R),)*3)
        cc.extend((i,k,len(keys)))
        xx.extend((1,-b**(-j),1))
        R.append(cost*b**max(0,-j))
    A=coo_matrix((xx,(rr,cc)),shape=(len(R),len(keys)+1)).tocsc()
    ans=linprog([0]*len(keys)+[-1],A_ub=A,b_ub=R,bounds=(None,None),options={'threads':1})
    print(b,ans.success,ans.x[-1] if ans.success else ans.message,flush=True)
    if ans.success and ans.x[-1]>0:
       with open(f'star_{b}.json','w') as h:json.dump([str(b),[round(x*1e12) for x in ans.x[:-1]]],h)
if __name__=='__main__':
    for arg in sys.argv[1:]:run(float(arg))
