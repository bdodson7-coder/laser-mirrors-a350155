import java.io.*; import java.util.*;
/**
 * Entry-column audit of the three time-reversal palindrome classes on n x n (n odd).
 * The search is rooted at the trajectory's time midpoint and runs the half-trajectory
 * outward until it exits ANYWHERE on the boundary. The entry port of the full board is
 * the symmetry image of that exit port, so every one of the 4n entry ports is covered.
 * We bucket the best score by the normalized entry column col = min(k, n-1-k), where k is
 * the exit cell's position along its side (this is the top-row column 0..(n-1)/2 after
 * rotating/reflecting the board so the beam enters at the top moving down).
 *
 * Classes: UD  (reflection in middle row + time reversal), midpoint = empty axis cell, beam vertical
 *          R180(180-degree rotation + time reversal),      midpoint = empty center, any direction
 *          T   (transpose + time reversal),                midpoint = hit on '/' at diagonal (k,k)
 * Usage: java PalCols <n> <UD|R180|T> <outfile>
 * Grid values: -1 unassigned, 0 '.', 1 '\', 2 '/'. Directions 0 D, 1 R, 2 U, 3 L.
 */
public class PalCols {
  static int N; static String cls;
  static final int[] DR={1,0,-1,0}, DC={0,1,0,-1};
  static final int[][] RF={{0,1,2,3},{1,0,3,2},{3,2,1,0}};
  static int fl(int v){ return v==0?0:3-v; }
  static int[] g, m, undo=new int[1<<16]; static int top=0;
  static long leaves=0; static int[] best; static String[] bestBoard; static long[] leavesCol;
  static int startA, startB; // class-specific start parameters
  static long t0;

  static int partner(int r,int c){ switch(cls){ case "UD": return (N-1-r)*N+c; case "R180": return (N-1-r)*N+(N-1-c); default: return c*N+r; } }
  static int pval(int s){ return cls.equals("UD")? s : fl(s); }

  static void run(int r,int c,int d,int h){
    int mark=top;
    while(true){
      if(r<0||r>=N||c<0||c>=N){ leaf(r,c,d,h); break; }
      int p=r*N+c, v=g[p];
      if(v<0){
        int q=partner(r,c);
        for(int s=0;s<3;s++){
          int ps=pval(s);
          if(q==p && ps!=s) continue; // self-paired cell must be symmetric
          g[p]=s; m[p]=s; g[q]=ps; m[q]=ps;
          run(r,c,d,h);
          g[p]=-1; m[p]=-1; g[q]=-1; m[q]=-1;
        }
        break;
      }
      if(v>0){ d=RF[v][d]; g[p]=3-v; undo[top++]=p; h++; }
      r+=DR[d]; c+=DC[d];
    }
    while(top>mark){ int p=undo[--top]; g[p]=3-g[p]; }
  }
  static void leaf(int r,int c,int d,int h){
    leaves++;
    int tot= cls.equals("T") ? 2*h+1 : 2*h;
    int k=(r<0||r>=N)? c : r; int col=Math.min(k,N-1-k);
    leavesCol[col]++;
    if(tot>best[col]){ best[col]=tot; bestBoard[col]=reconstruct(m.clone(), tot);
      System.out.printf("[%ds] col=%d new best=%d (start %d,%d)%n",(System.currentTimeMillis()-t0)/1000,col,tot,startA,startB); }
  }
  // Simulate in place from (r,c) moving d; returns {hits, exitR, exitC, exitDir}.
  static int[] sim(int[] b,int r,int c,int d){ int h=0; while(r>=0&&r<N&&c>=0&&c<N){ int p=r*N+c,v=b[p]; if(v>0){ d=RF[v][d]; b[p]=3-v; h++; } r+=DR[d]; c+=DC[d]; } return new int[]{h,r,c,d}; }
  // Build the full initial board from the midpoint configuration; rotate to a top entry with col<=(N-1)/2; re-simulate.
  static String reconstruct(int[] M,int tot){
    for(int i=0;i<M.length;i++) if(M[i]<0) M[i]=0;
    int[] rw=new int[N*N]; for(int i=0;i<N*N;i++) rw[i]=fl(M[i]);
    int[] o;
    if(cls.equals("T")){
      int k=startA, dout=startB, din=-1; for(int x=0;x<4;x++) if(RF[2][x]==dout) din=x;
      rw[k*N+k]=1; int rd=(din+2)%4; o=sim(rw,k+DR[rd],k+DC[rd],rd);
    } else {
      int mr,mc,d0; if(cls.equals("UD")){ mr=(N-1)/2; mc=startA; d0=startB; } else { mr=mc=(N-1)/2; d0=startA; }
      int rd=(d0+2)%4; o=sim(rw,mr,mc,rd);
    }
    int[] b=new int[N*N]; for(int i=0;i<N*N;i++) b[i]=fl(rw[i]);
    int er=o[1]-DR[o[3]], ec=o[2]-DC[o[3]], ed=(o[3]+2)%4;
    while(ed!=0){ int[] nb=new int[N*N]; for(int i=0;i<N;i++)for(int j=0;j<N;j++) nb[j*N+(N-1-i)]=fl(b[i*N+j]); b=nb; int t=er; er=ec; ec=N-1-t; ed=(ed+3)%4; }
    if(er!=0) return "BAD-ENTRY-ROW";
    if(ec>(N-1)/2){ int[] nb=new int[N*N]; for(int i=0;i<N;i++)for(int j=0;j<N;j++) nb[i*N+(N-1-j)]=fl(b[i*N+j]); b=nb; ec=N-1-ec; }
    int hits=sim(b.clone(),0,ec,0)[0];
    StringBuilder sb=new StringBuilder();
    sb.append("score=").append(tot).append(" resim=").append(hits).append(hits==tot?" OK":" MISMATCH").append(" col=").append(ec).append('\n');
    for(int j=0;j<N;j++) sb.append(j==ec?'V':' '); sb.append('\n');
    for(int i=0;i<N;i++){ for(int j=0;j<N;j++) sb.append(".\\/".charAt(b[i*N+j])); sb.append('\n'); }
    return sb.toString();
  }
  public static void main(String[] a) throws Exception {
    Thread.currentThread().setPriority(Thread.MIN_PRIORITY);
    N=Integer.parseInt(a[0]); cls=a[1]; String out=a[2]; int H=(N+1)/2;
    best=new int[H]; bestBoard=new String[H]; leavesCol=new long[H];
    g=new int[N*N]; m=new int[N*N]; t0=System.currentTimeMillis(); int mid=(N-1)/2;
    if(cls.equals("UD")){
      for(int c0=0;c0<N;c0++) for(int d0: new int[]{0,2}){ Arrays.fill(g,-1); Arrays.fill(m,-1); g[mid*N+c0]=0; m[mid*N+c0]=0; startA=c0; startB=d0;
        run(mid+DR[d0],c0,d0,0); System.out.printf("[%ds] UD mid col %d dir %d done, leaves=%d%n",(System.currentTimeMillis()-t0)/1000,c0,d0,leaves); }
    } else if(cls.equals("R180")){
      for(int d0=0;d0<4;d0++){ Arrays.fill(g,-1); Arrays.fill(m,-1); g[mid*N+mid]=0; m[mid*N+mid]=0; startA=d0;
        run(mid+DR[d0],mid+DC[d0],d0,0); System.out.printf("[%ds] R180 dir %d done, leaves=%d%n",(System.currentTimeMillis()-t0)/1000,d0,leaves); }
    } else {
      for(int k=0;k<N;k++) for(int dout=0;dout<4;dout++){ Arrays.fill(g,-1); Arrays.fill(m,-1);
        for(int j=0;j<N;j++){ g[j*N+j]=0; m[j*N+j]=0; } g[k*N+k]=1; m[k*N+k]=2; // post-hit '\', pre-hit (midpoint) '/'
        startA=k; startB=dout; run(k+DR[dout],k+DC[dout],dout,0); }
    }
    long ms=System.currentTimeMillis()-t0;
    try(PrintWriter pw=new PrintWriter(new FileWriter(out))){
      pw.printf("PalCols n=%d class=%s EXHAUSTIVE leaves=%d ms=%d%n",N,cls,leaves,ms);
      for(int c=0;c<H;c++) pw.printf("col=%d best=%d leaves=%d%n%s%n",c,best[c],leavesCol[c],bestBoard[c]==null?"(none)\n":bestBoard[c]);
    }
    System.out.printf("FINISHED n=%d class=%s leaves=%d ms=%d best per col=%s%n",N,cls,leaves,ms,Arrays.toString(best));
  }
}
