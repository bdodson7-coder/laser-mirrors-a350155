from pathlib import Path
src=Path('Ports.java').read_text().replace('class Ports','class RingAudit').replace('static long calls;', 'static int peak;')
i=src.index('   if(stage==6');j=src.index('  }else if(stage==1)',i)
src=src[:i]+"""   if(stage==6)peak=Math.max(peak,h);
   if(stage==6)x=h;
   if(stage==2 || stage==10 || stage==14)dfs(s+v,0,h,par,stage+1,x,y);
   else dfs(n*s+u,1,h,par,stage+1,x,y);
  }else if(stage==7){
   if(p==v && par==0)dfs(s+start,0,0,0,8,x,h-x);
  }else if(stage==15){
   if(p==(n+1)*s+u && par==0){
    int score=3*x+2*y+(h-x);
    if(score>best){
     best=score;
     System.out.printf("m=%d top=%d,%d bottom=%d,%d inner=%d,%d,%d weight=%d%n",n,start,v,u,end,x,y,h-x,score);
     for(int i=1;i<=n;i++){
      for(int j=1;j<=n;j++)System.out.print("..BS".charAt(a[i*s+j]));
      System.out.println();
     }
    }
   }
"""+src[j:]
src=src.replace('stage==3?', 'stage%8==3?').replace('stage+1,0,0','stage+1,x,y').replace('best=0;', 'peak=best=0;').replace(' }}',' System.out.printf("FINAL m=%d peak=%d weight=%d%n",n,peak,best);\n }}')
Path('RingAudit.java').write_text(src)
