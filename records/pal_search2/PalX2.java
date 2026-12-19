import java.util.*; import java.util.concurrent.*; import java.util.concurrent.atomic.*;
// Exhaustive lazy-DFS over UD time-reversal palindromes, any N (even N: midpoint between rows N/2-1 and N/2).
//   est N probes          : Knuth tree-size estimate per start column
//   run N threads splitDepth cols(e.g. 0,1,2,3) outFile : exhaustive, tasks = prefixes of first splitDepth decisions
public class PalX2 {
  static int N; static final int[] DR={1,0,-1,0}, DC={0,1,0,-1};
  static final int[][] RF={{0,0,0,0},{1,0,3,2},{3,2,1,0}};
  static int startRow(){ return (N%2==1)? (N-1)/2+1 : N/2; }
  static int[] init(int s){ int[] g=new int[N*N]; Arrays.fill(g,-1); if(N%2==1) g[((N-1)/2)*N+s]=0; return g; }
  static String showM(int[] m){ StringBuilder sb=new StringBuilder(); for(int i=0;i<N;i++){ for(int j=0;j<N;j++) sb.append(m[i*N+j]<0?'.':".\\/".charAt(m[i*N+j])); sb.append('\n'); } return sb.toString(); }
  static double knuth(int s,SplittableRandom R){ int[] g=init(s); int r=startRow(),c=s,d=0; double w=1;
    while(r>=0&&r<N&&c>=0&&c<N){ int p=r*N+c,v=g[p]; if(v<0){ v=R.nextInt(3); g[p]=v; g[(N-1-r)*N+c]=v; w*=3; } if(v>0){ d=RF[v][d]; g[p]=3-v; } r+=DR[d]; c+=DC[d]; } return w; }
  static int DMAX=1000, DMIN=4; static class W { long lv=0, cand=0; int b=0; int[] bm; volatile boolean stop=false;
    // prefix: forced choices for the first prefix.length branch points
    void run(int[] g,int[] m,int r,int c,int d,int h,int[] pre,int depth){ run2(g,m,r,c,d,h,pre,depth,new int[N*N],false); }
    void run2(int[] g,int[] m,int r,int c,int d,int h,int[] pre,int depth,int[] par,boolean two){
      while(true){ if(r<0||r>=N||c<0||c>=N){ lv++; if(2*h>b){ b=2*h; bm=m.clone(); } return; }
        int p=r*N+c, v=g[p];
        if(v<0){ int q=(N-1-r)*N+c; int lo=0,hi=2; if(depth<pre.length){ lo=hi=pre[depth]; }
          for(int s=lo;s<=hi;s++){ int[] g2=g.clone(), m2=m.clone(); g2[p]=s; g2[q]=s; m2[p]=s; m2[q]=s; run2(g2,m2,r,c,d,h,pre,depth+1,par.clone(),two); } return; }
        if(v>0){ d=RF[v][d]; g[p]=3-v; h++; par[p]^=1; if(!two && h>DMAX) return; }
        else if(!two && v==0 && h>=DMIN && (d&1)==0 && N%2==1 && r==(N-1)/2){ boolean ok=true;
          for(int rr=0;rr<(N-1)/2&&ok;rr++) for(int cc=0;cc<N;cc++) if(par[rr*N+cc]!=par[(N-1-rr)*N+cc]){ok=false;break;}
          if(ok){ two=true; cand++; } }
        r+=DR[d]; c+=DC[d]; } } }
  public static void main(String[] a) throws Exception {
    N=Integer.parseInt(a[1]);
    if(a[0].equals("est")){ int probes=Integer.parseInt(a[2]); SplittableRandom R=new SplittableRandom(1);
      double tot=0; for(int s=0;s<N;s++){ double sum=0; for(int i=0;i<probes;i++) sum+=knuth(s,R); System.out.printf("col %d est leaves %.3g%n",s,sum/probes); tot+=sum/probes; } System.out.printf("TOTAL est %.3g%n",tot); return; }
    int threads=Integer.parseInt(a[2]), D=Integer.parseInt(a[3]); DMAX=Integer.parseInt(a[6]); String[] cs=a[4].split(","); String out=a[5];
    List<int[]> tasks=new ArrayList<>(); int P=(int)Math.pow(3,D);
    for(String cstr: cs){ int s=Integer.parseInt(cstr); for(int k=0;k<P;k++){ int[] t=new int[D+1]; t[0]=s; int x=k; for(int i=0;i<D;i++){ t[i+1]=x%3; x/=3; } tasks.add(t); } }
    Collections.shuffle(tasks,new Random(7)); AtomicInteger next=new AtomicInteger(); AtomicInteger done=new AtomicInteger(); AtomicLong L=new AtomicLong();
    final int[] best={0}; long t0=System.currentTimeMillis();
    ExecutorService ex=Executors.newFixedThreadPool(threads); List<Future<?>> fs=new ArrayList<>();
    for(int th=0;th<threads;th++) fs.add(ex.submit(() -> { int i; while((i=next.getAndIncrement())<tasks.size()){ int[] t=tasks.get(i); int s=t[0];
        W w=new W(); int[] g=init(s); w.run(g,g.clone(),startRow(),s,0,0,Arrays.copyOfRange(t,1,t.length),0); L.addAndGet(w.lv);
        int dn=done.incrementAndGet();
        synchronized(best){ if(w.b>best[0]){ best[0]=w.b; String msg="best="+w.b+" col="+s+" midpoint (unvisited shown '.'):\n"+showM(w.bm);
              System.out.println("["+(System.currentTimeMillis()-t0)/1000+"s] "+msg);
              try{ java.nio.file.Files.writeString(java.nio.file.Paths.get(out), "N="+N+" "+msg); }catch(Exception e){} }
          if(dn%Math.max(1,tasks.size()/200)==0) System.out.println("["+(System.currentTimeMillis()-t0)/1000+"s] done "+dn+"/"+tasks.size()+" leaves="+L.get()+" best="+best[0]); } }
      return null; }));
    for(Future<?> f: fs) f.get(); ex.shutdown();
    System.out.println("FINISHED N="+N+" cols="+a[4]+" leaves="+L.get()+" ms="+(System.currentTimeMillis()-t0)+" best="+best[0]); }
}
