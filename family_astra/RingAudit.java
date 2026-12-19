/** Exhaustively audit the seven prescribed transfers and both whole-ring resets.
 * Columns start,v on top and u,end on bottom use one-based indexing.
 * Board codes: -1 boundary, 0 empty, 1 unknown, 2 backslash, 3 slash.
 * Directions: 0 down, 1 up, 2 right, 3 left. A mirror XORs the direction.
 * Stages 0..7 follow P R P S P R P R, stages 8..15 follow P R P S P R P S.
 * h counts inner hits since the most recent full reset, x is the seven-pass total,
 * y the first reset length. par records mirrors toggled an odd number of times.
 * Unknown cells branch on first contact and stay assigned through both trials.
 * Each recursive return restores the board. The padded 5x5 fits in a long.
 */
class RingAudit {
 static int u,v; static int n,s,start,end,best; static int[] a,step;static int peak;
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
   if(stage==6)peak=Math.max(peak,h);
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
  }else if(stage==1){
   if(p>start && p<=n){v=p;dfs(s+start,0,h,par,2,0,0);}
  }else if(p==(stage%8==3?(n+1)*s+u:v))dfs(s+start,0,h,par,stage+1,x,y);
 }
 public static void main(String[] args){
 for(n=3;n<=5;n++){s=n+2;a=new int[s*s];step=new int[]{s,-s,1,-1};java.util.Arrays.fill(a,-1);
 for(int i=1;i<=n;i++)for(int j=1;j<=n;j++)a[i*s+j]=1;
 peak=best=0;for(start=1;start<n;start++)dfs(s+start,0,0,0,0,0,0);
 System.out.printf("FINAL m=%d peak=%d weight=%d%n",n,peak,best);
 }}
}


