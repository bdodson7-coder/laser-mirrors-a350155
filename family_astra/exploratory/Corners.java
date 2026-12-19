class Corners {
 static int n,s,best; static int[] a,step; static long target;
 static void dfs(int p,int d,int h,long par){
  int m=a[p];
  if(m==-1){
   if(h>best){
    best=h;System.out.println(n+" "+h+" "+Long.bitCount(target));
    for(int i=1;i<=n;i++){for(int j=1;j<=n;j++){int k=i*s+j; System.out.print("..BS".charAt(a[k]));}System.out.println();}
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

 public static void main(String[] args){
 for(n=8;n<=8;n++){s=n+2;a=new int[s*s];step=new int[]{s,-s,1,-1};java.util.Arrays.fill(a,-1);
 String g=args[n-7];
 for(int i=1;i<=n;i++)for(int j=1;j<=n;j++)a[i*s+j]=".?BS".indexOf(g.charAt((i-1)*n+j-1));
 best=0;for(int start:new int[]{1,2,n-1,n}){System.out.println("start "+start);dfs(s+start,0,0,0);}
 }}
}
