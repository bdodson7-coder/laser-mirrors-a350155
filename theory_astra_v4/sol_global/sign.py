from crossing import lower
from scipy.optimize import linprog
def run(b):
    m=lower(b)
    A=[];R=[]
    for j in (1,-1):
      for (p,q),cost in m.items():
        i=-j if (p==1 if j==1 else q==2) else j
        row=[0,0,1]
        row[i==-1]+=1
        row[j==-1]-=b**(-j)
        A.append(row)
        R.append(cost*b**max(0,-j))
    ans=linprog([0,0,-1],A_ub=A,b_ub=R,bounds=(None,None),options={'threads':1})
    print(b,ans.x)
for b in [2.31267407,2.31267,2.31265,2.31263,2.31262,2.3126,2.3125]:
    run(b)
