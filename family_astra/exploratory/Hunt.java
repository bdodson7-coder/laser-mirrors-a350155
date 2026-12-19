class Hunt {
 static int n,s,start,end,best; static int[] a,step;static long calls;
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
  if(stage==0 && d==0 && p-(n+1)*s>start){
   end=p-(n+1)*s;
   dfs(n*s+start,1,0,par,1,h,0);
  }else if(stage==1 && p==end && par==0){
   dfs(s+start,0,0,0,2,x,h);
  }else if(stage==2 && p==(n+1)*s+end){
   dfs(s+end,0,0,par,3,x,y);
  }else if(stage==3 && p==(n+1)*s+start && par==0){
   int score=4*x+2*y+h;
   if(score>best){best=score;System.out.println(n+" "+start+" "+end+" "+x+" "+y+" "+h+" "+score);
    for(int i=1;i<=n;i++){for(int j=1;j<=n;j++)System.out.print("..BS".charAt(a[i*s+j]));System.out.println();}
   }
  }
  // unwind deterministic path in reverse
  // handled recursively instead
 }
 public static void main(String[] args){
 for(n=3;n<=6;n++){s=n+2;a=new int[s*s];step=new int[]{s,-s,1,-1};java.util.Arrays.fill(a,-1);
 for(int i=1;i<=n;i++)for(int j=1;j<=n;j++)a[i*s+j]=1;
 best=0;for(start=1;start<n;start++)dfs(s+start,0,0,0,0,0,0);
 }}
}

