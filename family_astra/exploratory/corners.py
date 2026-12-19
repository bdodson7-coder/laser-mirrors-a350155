from probe import *
def wrap(a):
 return ['BB'+'.'*(len(a)-2)+'BB']+['.'+x+'.' for x in a]+['BB'+'.'*(len(a)-2)+'SS']
def run(a):
 t=list(trace(a)); return len(t)-1,t[-1]
if __name__=='__main__':
 from itertools import combinations,product
 for n in [7,8,9,10]:
  a=known(n) if n<9 else wrap(known(n-2))
  best=run(a)[0]
  coords=[(i,j) for i in (0,1,n-2,n-1) for j in (0,1,n-2,n-1)]
  for k in range(1,5):
   for subset in combinations(coords,k):
    for vals in product(*[set('BS.')-{a[i][j]} for i,j in subset]):
     b=list(map(list,a))
     for (i,j),v in zip(subset,vals):b[i][j]=v
     for c in (0,1,n-2,n-1):
      h=len(list(trace(b,0,c)))-1
      if h>best:print(n,h,c,subset,vals,flush=True);best=h
