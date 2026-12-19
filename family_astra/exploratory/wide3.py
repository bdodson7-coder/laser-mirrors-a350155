from pathlib import Path
src=Path('Stair.java').read_text().replace('class Stair','class Corners')
i=src.index('   if(p==');j=src.index('    best=',i)
src=src[:i]+'   if(h>best){\n'+src[j:]
src=src[:src.index(' static void stair')]+"""
 public static void main(String[] args){
 for(n=8;n<=8;n++){s=n+2;a=new int[s*s];step=new int[]{s,-s,1,-1};java.util.Arrays.fill(a,-1);
 String g=args[n-7];
 for(int i=1;i<=n;i++)for(int j=1;j<=n;j++)a[i*s+j]=".?BS".indexOf(g.charAt((i-1)*n+j-1));
 best=0;for(int start:new int[]{1,2,n-1,n}){System.out.println("start "+start);dfs(s+start,0,0,0);}
 }}
}
"""
src=src.replace('a[k]^(int)(par>>>k&1)','a[k]')
Path('Corners.java').write_text(src)
from corners import *
for n in range(7,11):
 a=known(n) if n<=8 else wrap(known(n-2))
 print(''.join('?' if min(i,n-i-1)<3 and min(j,n-j-1)<3 else a[i][j] for i in range(n) for j in range(n)))


