from crossing import charges,D,v3
from itertools import product
from scipy.optimize import linprog
import sys
names=['primary.json','correction.json','int_l2_2.315.json','int_l2_2.32.json','int_u_l2_2.315_10000.0.json','int_u_sharp_l2_2.313_32000.0.json']
F=(0,2,1)
def run(b,names):
    T=[charges(b,name) for name in names]
    N=len(T)
    ij=list(product(range(3),repeat=2))
    A=[];R=[]
    for I,(p,q) in enumerate(ij):
      for K,(u,v) in enumerate(D):
        for k in range(3):
          row=[-t[p,q,u,v,k] for t in T]+[0]*61
          row[N+6*I+K]=1
          A.append(row)
      for j in (1,-1):
        old,dest=(F[p],q) if j==1 else (q,F[p])
        i=-j if old==2 else j
        ratio=b**max(0,-j)
        row=[-ratio*(t[-1,-1,0,0,-1]+t[p,q,0,0,-1]) for t in T]+[0]*60+[1]
        for K in range(6):row[N+6*I+K]=-ratio
        row[N+54+3*(i==-1)+old]+=1
        row[N+54+3*(j==-1)+dest]-=b**(-j)
        A.append(row)
    ans=linprog([0]*(N+60)+[-1],A_ub=A,b_ub=[0]*len(A),A_eq=[[1]*N+[0]*61],b_eq=[1],bounds=[(0,None)]*N+[(None,None)]*61,options={'threads':1})
    print(b,ans.x[-1],ans.x[:N],ans.x[-7:-1], flush=True)
if __name__=='__main__':
    for a in sys.argv[1:]:run(float(a),names)
