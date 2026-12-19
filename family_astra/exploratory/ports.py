from pathlib import Path
src=Path('Relax.java').read_text().replace('class Relax','class Ports').replace('static int n','static int u,v; static int n')
src=src.replace('p-(n+1)*s<=start','p-(n+1)*s<=1').replace('if(stage==0)end=p-(n+1)*s;', '''if(stage==0){
    end=p-(n+1)*s;
    for(u=1;u<end;u++)dfs(n*s+u,1,h,par,1,0,0);
    return;
   }''').replace('s+end,0,h','s+v,0,h').replace('n*s+start,1','n*s+u,1').replace('}else if(p==(stage==3?(n+1)*s+start:end))','''}else if(stage==1){
   if(p>start && p<=n){v=p;dfs(s+start,0,h,par,2,0,0);}
  }else if(p==(stage==3?(n+1)*s+u:v))''').replace('+" "+h);','+" "+u+" "+v+" "+h);')
Path('Ports.java').write_text(src)
