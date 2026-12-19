import java.util.*;
public class Est{ public static void main(String[] a){ int N=Integer.parseInt(a[0]); int pr=Integer.parseInt(a[1]); int[] DR={1,0,-1,0},DC={0,1,0,-1}; int[][] RF={{0,0,0,0},{1,0,3,2},{3,2,1,0}};
 SplittableRandom R=new SplittableRandom(5); double tot=0; for(int s=0;s<(N+1)/2;s++){ double sum=0; for(int i=0;i<pr;i++){ int[] g=new int[N*N]; Arrays.fill(g,-1); int r=0,c=s,d=0; double w=1;
  while(r>=0&&r<N&&c>=0&&c<N){int p=r*N+c,v=g[p]; if(v<0){v=R.nextInt(3);g[p]=v;w*=3;} if(v>0){d=RF[v][d];g[p]=3-v;} r+=DR[d];c+=DC[d];} sum+=w;} tot+=sum/pr; }
 System.out.printf("N=%d full lazy tree est leaves (half cols) %.3g%n",N,tot);}}
