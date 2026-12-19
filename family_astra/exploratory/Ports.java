class Ports {
 static int u,v; static int n,s,start,end,best; static int[] a,step;static long calls;
 static void dfs(int p,int d,int h,long par,int stage,int x,int y){
  if(a[p]>=0){
   int m=a[p];if(m==1){
    a[p]=0;dfs(p+step[d],d,h,par,stage,x,y);
    for(int i=2;i<4;i++){a[p]=i^1;dfs(p+step[d^i],d^i,h+1,par^(1L<<p),stage,x,y);}
    a[p]=1;return;
   }
   if(m>0){par^=1L<<p;d^=m;a[p]^=1;h++;}
   dfs(p+step[d],d,h,par,stage,x,y);if(m>0)a[p]^=1;return;
  }

  if(stage%2==0){
   if(d!=0 || p-(n+1)*s<=1)return;
   if(stage==0){
    end=p-(n+1)*s;
    for(u=1;u<end;u++)dfs(n*s+u,1,h,par,1,0,0);
    return;
   }
   if(p!=(n+1)*s+end)return;
   if(stage==6 && h>best){
    best=h;System.out.println(n+" "+start+" "+end+" "+u+" "+v+" "+h);
    for(int i=1;i<=n;i++){for(int j=1;j<=n;j++){int k=i*s+j;System.out.print("..BS".charAt(a[k]^(int)(par>>>k&1)));}System.out.println();}
   }
   if(stage==6)return;
   if(stage==2)dfs(s+v,0,h,par,stage+1,0,0);
   else dfs(n*s+u,1,h,par,stage+1,0,0);
  }else if(stage==1){
   if(p>start && p<=n){v=p;dfs(s+start,0,h,par,2,0,0);}
  }else if(p==(stage==3?(n+1)*s+u:v))dfs(s+start,0,h,par,stage+1,0,0);
 }
 public static void main(String[] args){
 for(n=3;n<=5;n++){s=n+2;a=new int[s*s];step=new int[]{s,-s,1,-1};java.util.Arrays.fill(a,-1);
 for(int i=1;i<=n;i++)for(int j=1;j<=n;j++)a[i*s+j]=1;
 best=0;for(start=1;start<n;start++)dfs(s+start,0,0,0,0,0,0);
 }}
}

