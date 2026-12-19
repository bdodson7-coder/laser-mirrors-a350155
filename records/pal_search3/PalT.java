import java.util.*; import java.util.concurrent.*; import java.util.concurrent.atomic.*;
// Exhaustive transpose(D) time-reversal palindromes. Midpoint = hit on '/' at (k,k).
// Constraint at midpoint config: M[c][r]=flip(M[r][c]); diagonal cells except k empty; M[k][k]='\' after hit. hits=2h+1.
public class PalT {
  static int N; static final int[] DR={1,0,-1,0}, DC={0,1,0,-1}; // 0 D,1 R,2 U,3 L
  static final int[][] RF={{0,0,0,0},{1,0,3,2},{3,2,1,0}};
  static int fl(int v){ return v==0?0:3-v; }
  static AtomicLong L=new AtomicLong(); static int best=0; static String bestB="";
  static int[] initM(int k){ int[] g=new int[N*N]; Arrays.fill(g,-1); for(int j=0;j<N;j++) g[j*N+j]=0; g[k*N+k]=1; return g; }
  static class W { long lv=0; int b=0; int[] bm; int bk,bd;
    int k,d0; void run(int[] g,int[] m,int r,int c,int d,int h,int[] pre,int depth){
      while(true){ if(r<0||r>=N||c<0||c>=N){ lv++; if(2*h+1>b){ b=2*h+1; bm=m.clone(); } return; }
        int p=r*N+c, v=g[p];
        if(v<0){ int q=c*N+r; int lo=0,hi=2; if(depth<pre.length){ lo=hi=pre[depth]; }
          for(int s=lo;s<=hi;s++){ int[] g2=g.clone(), m2=m.clone(); g2[p]=s; g2[q]=fl(s); m2[p]=s; m2[q]=fl(s); run(g2,m2,r,c,d,h,pre,depth+1); } return; }
        if(v>0){ d=RF[v][d]; g[p]=3-v; h++; } r+=DR[d]; c+=DC[d]; } } }
  // reconstruct initial board + entry, rotate to top entry, sim
  static int[] simFrom(int[] g,int r,int c,int d,int[] out){ int h=0; while(r>=0&&r<N&&c>=0&&c<N){int p=r*N+c,v=g[p]; if(v>0){d=RF[v][d]; g[p]=3-v; h++;} r+=DR[d]; c+=DC[d];} out[0]=r;out[1]=c;out[2]=d; return new int[]{h}; }
  static String verify(int[] M,int k,int dout){ int[] g=M.clone(); for(int i=0;i<g.length;i++) if(g[i]<0) g[i]=0;
    int din=-1; for(int x=0;x<4;x++) if(RF[2][x]==dout) din=x;
    // pre-hit config: (k,k)='/'. reversed world: flip config, beam leaving (k,k) moving -din, (k,k) holds flip('/')='\'... but that's post-hit of reversed hit.
    int[] rw=new int[N*N]; for(int i=0;i<g.length;i++) rw[i]=fl(g[i]); rw[k*N+k]=1; // flip(pre '/')
    int rd=(din+2)%4; int[] o=new int[3]; simFrom(rw,k+DR[rd],k+DC[rd],rd,o);
    int[] init=new int[N*N]; for(int i=0;i<N*N;i++) init[i]=fl(rw[i]);
    int er=o[0]-DR[o[2]], ec=o[1]-DC[o[2]], ed=(o[2]+2)%4; // entry cell & dir
    // rotate so ed becomes Down(0): rotate board 90deg CW repeatedly; CW maps (r,c)->(c,N-1-r), dir D->L,R->D,U->R,L->U i.e. d->(d+3)%4
    int[] b=init; int rr=er,cc=ec,dd=ed; while(dd!=0){ int[] nb=new int[N*N]; for(int i=0;i<N;i++)for(int j=0;j<N;j++){ int v=b[i*N+j]; nb[j*N+(N-1-i)]= v==0?0:3-v; } b=nb; int t=rr; rr=cc; cc=N-1-t; dd=(dd+3)%4; }
    if(rr!=0) return "BADROW";
    int[] bb=b.clone(); int[] oo=new int[3]; int h=simFrom(bb,0,cc,0,oo)[0];
    StringBuilder sb=new StringBuilder(); for(int j=0;j<N;j++) sb.append(j==cc?'V':' '); sb.append('\n');
    for(int i=0;i<N;i++){ for(int j=0;j<N;j++) sb.append(".\\/".charAt(b[i*N+j])); sb.append('\n'); }
    return "sim="+h+"\n"+sb; }
  public static void main(String[] a) throws Exception { N=Integer.parseInt(a[0]); int threads=Integer.parseInt(a[1]), D=Integer.parseInt(a[2]);
    List<int[]> tasks=new ArrayList<>(); int P=(int)Math.pow(3,D);
    for(int k=0;k<N;k++) for(int dout=0;dout<4;dout++) for(int x=0;x<P;x++){ int[] t=new int[D+2]; t[0]=k;t[1]=dout; int y=x; for(int i=0;i<D;i++){t[i+2]=y%3;y/=3;} tasks.add(t);} 
    Collections.shuffle(tasks,new Random(3)); AtomicInteger next=new AtomicInteger(), done=new AtomicInteger(); long t0=System.currentTimeMillis();
    ExecutorService ex=Executors.newFixedThreadPool(threads); List<Future<?>> fs=new ArrayList<>();
    for(int th=0;th<threads;th++) fs.add(ex.submit(()->{ int i; while((i=next.getAndIncrement())<tasks.size()){ int[] t=tasks.get(i); int k=t[0],dout=t[1];
        W w=new W(); int[] g=initM(k); w.run(g,g.clone(),k+DR[dout],k+DC[dout],dout,0,Arrays.copyOfRange(t,2,t.length),0); L.addAndGet(w.lv); int dn=done.incrementAndGet();
        synchronized(PalT.class){ if(w.b>best){ best=w.b; bestB=verify(w.bm,k,dout); System.out.println("["+(System.currentTimeMillis()-t0)/1000+"s] best="+w.b+" k="+k+" dout="+dout+" "+bestB); }
          if(dn%Math.max(1,tasks.size()/20)==0) System.out.println("["+(System.currentTimeMillis()-t0)/1000+"s] done "+dn+"/"+tasks.size()+" leaves="+L.get()+" best="+best); } } return null; }));
    for(Future<?> f:fs) f.get(); ex.shutdown(); System.out.println("FINISHED N="+N+" leaves="+L.get()+" ms="+(System.currentTimeMillis()-t0)+" best="+best); }
}
