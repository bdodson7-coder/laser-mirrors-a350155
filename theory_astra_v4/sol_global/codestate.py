from crossing import lower
from scipy.optimize import linprog
F=(0,2,1)
def run(b):
    m=lower(b)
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
    ans=linprog([0]*6+[-1],A_ub=A,b_ub=R,bounds=(None,None),options={'threads':1})
    print(b,ans.x)
if __name__=='__main__':
    for b in [2.31267407,2.3126,2.31255,2.3125,2.31245,2.3124,2.3123,2.3122]:
      run(b)
