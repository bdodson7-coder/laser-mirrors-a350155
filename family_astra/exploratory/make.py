from pathlib import Path
src=Path('Stair.java').read_text().replace('class Stair','class Reset').replace('for(n=5','for(n=6')
i=src.index('  a[p]=2;');j=src.index(' public static',i)
src=src[:i]+"""
  int old=a[p];
  if(old>1)return;
  if(old==1)for(int turn=2;turn<=3;turn++){
   a[p]=turn^1;stair(p+step[d^turn],d^turn,mask^(1L<<p),count+1);
  }
  a[p]=0;stair(p+step[d],d,mask,count);a[p]=old;
 }
"""+src[j:]
src=src.replace('count>=2*n-2','count>=10 && Long.bitCount(mask)==count && free()<=15').replace(' static void stair',' static int free(){int v=0;for(int i:a)if(i==1)v++;return v;}\n static void stair')
Path('Reset.java').write_text(src)
