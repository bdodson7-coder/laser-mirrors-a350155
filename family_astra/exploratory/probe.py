import re
def known(n):
 return re.findall('"([^"]*)"',next(x for x in open('../LaserSearch.java') if '{%s, 0,'%n in x and 'String[]' in x).replace('\\\\','B').replace('/','S'))
def trace(a,r=0,c=0,d=0):
 n=len(a); a=list(map(list,a))
 while 0<=r<n and 0<=c<n:
  m=a[r][c]
  if m!='.':
   yield r,c,d
   d^=2+(m=='S');a[r][c]='B' if m=='S' else 'S'
  r+=(1,-1,0,0)[d];c+=(0,0,1,-1)[d]
 yield r,c,d
def inspect(a,k=1):
 n=len(a); t=list(trace(a));print(*a,sep='\n');print(len(t)-1,t[-1])
 z=-1
 for i,(r,c,d) in enumerate(t):
  if min(r,c,n-1-r,n-1-c)<k:
   if i>z+1: print('[',t[z+1],i-z-1,t[i-1],']',end=' ')
   print(str(r)+str(c)+'DURL'[d],end=' ');z=i
 print()
if __name__=='__main__':
 for n in (7,8):inspect(known(n))
