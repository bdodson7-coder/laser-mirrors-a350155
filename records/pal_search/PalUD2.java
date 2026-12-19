import java.util.concurrent.*; import java.util.concurrent.atomic.*;
// UD-axis time-reversal palindromes on n x n (n odd): pairs (r,c)<->(m-r,c) share SAME type; axis row free; midpoint = beam passing vertically through empty axis cell.
public class PalUD2 {
  static int N, M; static final int[] DR={1,0,-1,0}, DC={0,1,0,-1};
  static int[][] RF=new int[4][3];
  static AtomicLong leaves=new AtomicLong(); static volatile long deadline; static volatile boolean timedOut=false;
  static int best=0, bestCorner=0; static String bestS="", bestCS="";
  static int refl(int d,int m){int dr=DR[d],dc=DC[d],nr,nc; if(m==1){nr=dc;nc=dr;}else{nr=-dc;nc=-dr;} for(int k=0;k<4;k++) if(DR[k]==nr&&DC[k]==nc) return k; return -1;}
  static class W { long lv=0; int b=0,bc=0; String bs="",bcs=""; String tag;
    void run(int[] g,int[] m,int r,int c,int d,int h){
      while(true){
        if(r<0||r>=N||c<0||c>=N){ lv++; fin(m,h,r,c); return; }
        int p=r*N+c, v=g[p];
        if(v<0){
          if((lv&0xFFFFF)==0){ if(System.currentTimeMillis()>deadline) timedOut=true; }
          if(timedOut) return;
          int i=r, j=c, q=(M-i)*N+j;
          for(int s=0;s<3;s++){ int[] g2=g.clone(); g2[p]=s; g2[q]=s; int[] m2=m.clone(); m2[p]=s; m2[q]=s; run(g2,m2,r,c,d,h); if(timedOut) return; }
          return; }
        if(v>0){ d=RF[d][v]; g[p]=3-v; h++; }
        r+=DR[d]; c+=DC[d]; } }
    void fin(int[] g,int h,int r,int c){ int tot=2*h;
      int rr=Math.min(Math.max(r,0),N-1), cc=Math.min(Math.max(c,0),N-1);
      boolean corner=(rr==0||rr==N-1)&&(cc==0||cc==N-1);
      if(tot>b){b=tot;bs=tag+" exit("+r+","+c+")\n"+show(g);} if(corner&&tot>bc){bc=tot;bcs=tag+" exit("+r+","+c+")\n"+show(g);} } }
  static String show(int[] g){StringBuilder sb=new StringBuilder(); for(int i=0;i<N;i++){for(int j=0;j<N;j++){int v=g[i*N+j]; sb.append(v<0?'?':".\\/".charAt(v));} sb.append('\n');} return sb.toString();}
  public static void main(String[] a) throws Exception {
    N=Integer.parseInt(a[0]); M=N-1; long secs=Long.parseLong(a[1]); int threads=Integer.parseInt(a[2]);
    for(int d=0;d<4;d++){RF[d][1]=refl(d,1);RF[d][2]=refl(d,2);}
    deadline=System.currentTimeMillis()+secs*1000; long t0=System.currentTimeMillis();
    ExecutorService ex=Executors.newFixedThreadPool(threads); java.util.List<Future<W>> fs=new java.util.ArrayList<>();
    int ax=M/2;
    for(int c0=Integer.parseInt(a[3]);c0<=Integer.parseInt(a[3]);c0++) for(int d0 : new int[]{0}){ final int cc=c0, dd=d0;
      fs.add(ex.submit(() -> { W w=new W(); w.tag="mid=("+ax+","+cc+") dir="+(dd==0?"down":"up");
        int[] g=new int[N*N]; java.util.Arrays.fill(g,-1); g[ax*N+cc]=0;
        w.run(g, g.clone(), ax+DR[dd], cc, dd, 0); return w; })); }
    long L=0; for(Future<W> f: fs){ W w=f.get(); L+=w.lv; if(w.b>best){best=w.b;bestS=w.bs;} if(w.bc>bestCorner){bestCorner=w.bc;bestCS=w.bcs;} }
    ex.shutdown();
    System.out.println("n="+N+" UD-palindromes leaves="+L+" timedOut="+timedOut+" ms="+(System.currentTimeMillis()-t0));
    System.out.println("best any-port="+best+" "+bestS); System.out.println("best corner-port="+bestCorner+" "+bestCS);
  } }
