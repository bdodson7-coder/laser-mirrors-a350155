from pathlib import Path
src=Path('Hunt.java').read_text().replace('class Hunt','class Relax')
i=src.index('  if(stage==0');j=src.index(' public static',i)
src=src[:i]+"""
  if(stage%2==0){
   if(d!=0 || p-(n+1)*s<=start)return;
   if(stage==0)end=p-(n+1)*s;
   if(p!=(n+1)*s+end)return;
   if(stage==6 && h>best){
    best=h;System.out.println(n+" "+start+" "+end+" "+h);
    for(int i=1;i<=n;i++){for(int j=1;j<=n;j++){int k=i*s+j;System.out.print("..BS".charAt(a[k]^(int)(par>>>k&1)));}System.out.println();}
   }
   if(stage==6)return;
   if(stage==2)dfs(s+end,0,h,par,stage+1,0,0);
   else dfs(n*s+start,1,h,par,stage+1,0,0);
  }else if(p==(stage==3?(n+1)*s+start:end))dfs(s+start,0,h,par,stage+1,0,0);
 }
"""+src[j:]
Path('Relax.java').write_text(src.replace('n<=6','n<=5'))
