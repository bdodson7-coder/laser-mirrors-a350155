class Reset {
 static int n,s,best; static int[] a,step; static long target;
 static void dfs(int p,int d,int h,long par){
  int m=a[p];
  if(m==-1){
   if(p==(n+1)*s+n && par==target && h>best){
    best=h;System.out.println(n+" "+h+" "+Long.bitCount(target));
    for(int i=1;i<=n;i++){for(int j=1;j<=n;j++){int k=i*s+j; System.out.print("..BS".charAt(a[k]^(int)(par>>>k&1)));}System.out.println();}
   }return;
  }
  if(m==1){
   a[p]=0;dfs(p+step[d],d,h,par);
   for(int i=2;i<4;i++){a[p]=i^1;dfs(p+step[d^i],d^i,h+1,par^(1L<<p));}
   a[p]=1;return;
  }
  if(m>0){par^=1L<<p;d^=m;a[p]^=1;h++;}
  dfs(p+step[d],d,h,par);a[p]=m;
 }
 static int free(){int v=0;for(int i:a)if(i==1)v++;return v;}
 static void stair(int p,int d,long mask,int count){
  if(a[p]<0){
   if(p==n && count>=10 && Long.bitCount(mask)==count && free()<=15){target=mask;dfs(s+1,0,0,0);}
   return;
  }

  int old=a[p];
  if(old>1)return;
  if(old==1)for(int turn=2;turn<=3;turn++){
   a[p]=turn^1;stair(p+step[d^turn],d^turn,mask^(1L<<p),count+1);
  }
  a[p]=0;stair(p+step[d],d,mask,count);a[p]=old;
 }
 public static void main(String[] args){
 for(n=6;n<=6;n++){s=n+2;a=new int[s*s];step=new int[]{s,-s,1,-1};java.util.Arrays.fill(a,-1);
 for(int i=1;i<=n;i++)for(int j=1;j<=n;j++)a[i*s+j]=1;
 best=0;stair(n*s+1,1,0,0);
 }}
}
