from crossing import v3,lower
from scipy.optimize import linprog
import json
F=(0,2,1)
def score(b,name):
    m=lower(b,name)
    A=[];R=[]
    for j in (1,-1):
      for (p,q),cost in m.items():
        old,dest=(F[p],q) if j==1 else (q,F[p])
        i=-j if old==2 else j
        row=[0]*6+[1]
        row[3*(i==-1)+old]+=1
        row[3*(j==-1)+dest]-=b**(-j)
        A.append(row)
        R.append(cost*b**max(0,-j))
    scale=max(map(abs,R))
    ans=linprog([0]*6+[-1],A_ub=A,b_ub=[v/scale for v in R],bounds=(None,None),options={'threads':1})
    return ans.x[-1],ans.x[:-1]*scale
for path in v3.glob('*.json'):
  try: base,shape,sym,_=json.loads(path.read_text())
  except:continue
  if not sym:continue
  try: high=score(2.3126,path.name)[0]
  except: continue
  if high>0:
    lo,hi=2,2.3126
    for i in range(25):
      m=(lo+hi)/2
      if score(m,path.name)[0]>0:hi=m
      else:lo=m
    print(path.name,shape,hi,flush=True)
  else:
    print(path.name,shape,None,high,flush=True)
