import java.util.*; import java.util.concurrent.*; import java.util.concurrent.atomic.*; import java.io.*;
/*
 * Nearly-Symmetric Midpoint Search (Opus #2) for OEIS A350155.
 *
 * We pick a time-reversal midpoint state (beam position+direction) that is invariant under
 * G = (spatial symmetry s) o (time reversal = reverse beam + swap every '\' <-> '/').
 * The midpoint config m is grown LAZILY from both sides at once:
 *   F = forward half: beam leaves the midpoint and runs on m until it exits;
 *   B = backward half: beam leaves the midpoint reversed and runs on swap(m) until it exits.
 * Any (m, midpoint state) defines a real board: initial board = swap(B's final grid), beam enters by
 * reversing B's exit; total hits = hF + hB. It is a valid A350155 board iff the ENTRY end is a corner
 * port (all 8 corner ports are equivalent under the dihedral group); either end may serve as entry.
 * Symmetric pairs (p, s(p)) are coupled: m[s(p)] = cv(m[p]). A budget of k pairs may be BROKEN: when a
 * beam first touches an unassigned cell we may assign it alone, and its partner is later assigned a
 * value != the coupled one (2 choices). k = 0 reproduces the exact palindrome search.
 * Exhaustive DFS with time limit; supports Knuth random-probe tree-size estimation.
 *
 * Classes: UD (odd n: beam moving down through EMPTY axis cell (n/2,c0); even n: crossing the middle
 *          edge downward in column c0; pairs same char), R180 (odd n: beam through EMPTY center, dir
 *          down or right; pairs swapped char).
 */
public class NearSym {
  static int N, NN, K; static String CLS; static final int[] DR={1,0,-1,0}, DC={0,1,0,-1};
  static final int[][] RF={{0,0,0,0},{1,0,3,2},{3,2,1,0}}; // RF[type][dir]: '\'=1, '/'=2
  static int[] P; static boolean swapPair; // partner, coupled value rule
  static int cv(int s){ return (swapPair && s!=0) ? 3-s : s; }
  static int sw(int s){ return s==0?0:3-s; }
  static volatile long deadline; static volatile boolean timedOut=false;
  static int REPORT; static final int MINF=Integer.parseInt(System.getProperty("minF","0")); static final int MBD=Integer.parseInt(System.getProperty("mbd","1000")); static final ConcurrentHashMap<String,Integer> found=new ConcurrentHashMap<>();
  static final AtomicLong leavesAll=new AtomicLong();
  static final long[] hist=new long[4000]; static int bestValid=0, bestAny=0; static String bestValidS="", bestAnyS="";

  static final class St { int[] m,gF,gB; int r,c,d,h, hF, exF0,exF1,exF2, phase, budget; boolean broke; int depth; int fR,fC,fD,bR,bC,bD;
    St copy(){ St s=new St(); s.m=m.clone(); s.gF=gF.clone(); s.gB=gB.clone(); s.r=r; s.c=c; s.d=d; s.h=h; s.hF=hF;
      s.exF0=exF0; s.exF1=exF1; s.exF2=exF2; s.phase=phase; s.budget=budget; s.broke=broke; s.depth=depth; s.fR=fR; s.fC=fC; s.fD=fD; s.bR=bR; s.bC=bC; s.bD=bD; return s; } }

  // ----- worker -----
  static final class W { long lv=0; List<St> sink; int splitDepth=-1; Random rnd; boolean probe; double est; double weight;
    void run(St s){
      int[] g = s.phase==0 ? s.gF : s.gB;
      int r=s.r, c=s.c, d=s.d, h=s.h;
      while(true){
        if(r<0||r>=N||c<0||c>=N){
          if(s.phase==0){
            s.hF=h; s.exF0=r; s.exF1=c; s.exF2=d;
            if(!s.broke){ leaf(s, 2*h, r, c, d, true); return; }   // pure palindrome: B = s(F)
            if(h<MINF){ lv++; if(probe) est=weight; return; } // WLOG hF>=hB (F/B swap symmetry): B phase pointless
            s.phase=1; g=s.gB; r=s.bR; c=s.bC; d=s.bD; h=0; continue;
          }
          leaf(s, s.hF+h, r, c, d, false); return;
        }
        int p=r*N+c, v=g[p];
        if(v<0){
          if((++lv & 0x3FFFF)==0 && System.currentTimeMillis()>deadline) timedOut=true;
          if(timedOut) return;
          s.r=r; s.c=c; s.d=d; s.h=h;
          branch(s, p); return;
        }
        if(v>0){ d=RF[v][d]; g[p]=3-v; h++; }
        r+=DR[d]; c+=DC[d];
      }
    }
    void assign(St s,int x,int val){ s.m[x]=val; s.gF[x]=val; s.gB[x]=sw(val); }
    void branch(St s,int p){
      int q=P[p];
      List<St> kids=new ArrayList<>(9);
      if(q!=p && s.m[q]>=0){ // free half of a broken pair
        int forb=cv(s.m[q]);
        for(int v=0;v<3;v++) if(v!=forb){ St t=s.copy(); assign(t,p,v); kids.add(t); }
      } else {
        for(int v=0;v<3;v++){ St t=s.copy(); assign(t,p,v); if(q!=p) assign(t,q,cv(v)); kids.add(t); }
        if(q!=p && s.budget>0 && s.depth<MBD) for(int v=0;v<3;v++){ St t=s.copy(); assign(t,p,v); t.budget--; t.broke=true; kids.add(t); }
      }
      if(probe){ St t=kids.get(rnd.nextInt(kids.size())); weight*=kids.size(); t.depth++; run(t); return; }
      for(St t: kids){ t.depth=s.depth+1; if(t.depth==splitDepth){ sink.add(t); continue; } run(t); if(timedOut) return; }
    }
    // thread-local results
    int bV=0, bA=0; String bVS="", bAS=""; long[] hl=new long[4000];
    void leaf(St s,int tot,int r,int c,int d,boolean pal){
      lv++;
      if(probe){ est=weight; return; }
      boolean cB, cF=corner(s.exF0,s.exF1);
      int br,bc,bd;
      if(pal){ // B exit = mirror of F exit
        int[] e=mirrorExit(s.exF0,s.exF1,s.exF2); br=e[0]; bc=e[1]; bd=e[2];
      } else { br=r; bc=c; bd=d; }
      cB=corner(br,bc);
      boolean valid=cB||cF;
      if(valid){ hl[Math.min(tot,3999)]++; }
      if(!valid && tot>bA){ bA=tot; bAS="anyport total="+tot+" F-exit("+s.exF0+","+s.exF1+") B-exit("+br+","+bc+")"; }
      if(valid && (tot>bV || tot>=REPORT)){
        String board = buildBoard(s, pal, cB, br, bc, bd);
        if(tot>bV){ bV=tot; bVS=board; }
        if(tot>=REPORT && !pal) found.merge(board, tot, Math::max);
      }
    }
  }
  static boolean corner(int r,int c){ int rr=Math.min(Math.max(r,0),N-1), cc=Math.min(Math.max(c,0),N-1); return (rr==0||rr==N-1)&&(cc==0||cc==N-1); }
  // mirror exit under the spatial symmetry (only used for pure palindromes)
  static int[] mirrorExit(int r,int c,int d){
    if(CLS.equals("UD")){ int nd = (d==0)?2:(d==2)?0:d; return new int[]{N-1-r, c, nd}; }
    else { return new int[]{N-1-r, N-1-c, (d+2)%4}; }
  }
  // Canonical board string with entry at top of some column moving down; verified by direct sim.
  static String buildBoard(St s, boolean pal, boolean useB, int br, int bc, int bd){
    // Reconstruct full initial config by re-simulating from m (pal case needs B run anyway)
    int[] m=s.m.clone(); for(int i=0;i<NN;i++) if(m[i]<0) m[i]=0;
    int[] f=m.clone(); int[] exF=new int[3]; int hf=sim(f, s.fR, s.fC, s.fD, exF);
    int[] b=new int[NN]; for(int i=0;i<NN;i++) b[i]=sw(m[i]); int[] exB=new int[3]; int hb=sim(b, s.bR, s.bC, s.bD, exB);
    int[] init; int er,ec,ed;
    if(corner(exB[0],exB[1])){ init=new int[NN]; for(int i=0;i<NN;i++) init[i]=sw(b[i]); er=exB[0]-DR[exB[2]]; ec=exB[1]-DC[exB[2]]; ed=(exB[2]+2)%4; }
    else { init=new int[NN]; for(int i=0;i<NN;i++) init[i]=sw(f[i]); er=exF[0]-DR[exF[2]]; ec=exF[1]-DC[exF[2]]; ed=(exF[2]+2)%4; }
    int[] g=init; for(int k=0;k<4&&ed!=0;k++){ g=rot(g); int nr=ec, nc=N-1-er; er=nr; ec=nc; ed=(ed+3)%4; }
    if(ec==N-1){ int[] h2=new int[NN]; for(int r=0;r<N;r++) for(int c=0;c<N;c++) h2[r*N+(N-1-c)]=sw(g[r*N+c]); g=h2; ec=0; }
    int chk=sim(g.clone(), 0, ec, 0, null);
    if(chk!=hf+hb) return "MISMATCH chk="+chk+" hf+hb="+(hf+hb);
    StringBuilder sb=new StringBuilder(); sb.append("col=").append(ec).append(" hits=").append(chk).append(" brokenPairs=").append(countBroken(m)).append('\n');
    for(int j=0;j<=ec;j++) sb.append(j==ec?'V':' '); sb.append('\n');
    for(int i=0;i<N;i++){ for(int j=0;j<N;j++) sb.append(".\\/".charAt(g[i*N+j])); sb.append('\n'); }
    return sb.toString();
  }
  static int countBroken(int[] m){ int k=0; for(int p=0;p<NN;p++){ int q=P[p]; if(p<q && m[q]!=cv(m[p])) k++; } return k; }
  static int sim(int[] g,int r,int c,int d,int[] ex){ int h=0; while(r>=0&&r<N&&c>=0&&c<N){ int p=r*N+c,v=g[p]; if(v!=0){ d=RF[v][d]; g[p]=3-v; h++; } r+=DR[d]; c+=DC[d]; }
    if(ex!=null){ex[0]=r;ex[1]=c;ex[2]=d;} return h; }
  static int[] rot(int[] g){ int[] o=new int[NN]; for(int r=0;r<N;r++) for(int c=0;c<N;c++){ int v=g[r*N+c]; o[c*N+(N-1-r)]=v==0?0:3-v; } return o; }

  // ----- setup of a midpoint root -----
  static St root(int c0,int dir){
    St s=new St(); s.m=new int[NN]; Arrays.fill(s.m,-1); s.gF=s.m.clone(); s.gB=s.m.clone(); s.budget=K;
    if(CLS.equals("UD")){
      if(N%2==1){ int ax=N/2, p=ax*N+c0; s.m[p]=0; s.gF[p]=0; s.gB[p]=0; s.fR=ax+1; s.fC=c0; s.fD=0; s.bR=ax-1; s.bC=c0; s.bD=2; }
      else { s.fR=N/2; s.fC=c0; s.fD=0; s.bR=N/2-1; s.bC=c0; s.bD=2; }
    } else { int ctr=(N/2)*N+N/2; s.m[ctr]=0; s.gF[ctr]=0; s.gB[ctr]=0; s.fR=N/2+DR[dir]; s.fC=N/2+DC[dir]; s.fD=dir; s.bR=N/2-DR[dir]; s.bC=N/2-DC[dir]; s.bD=(dir+2)%4; }
    s.r=s.fR; s.c=s.fC; s.d=s.fD; return s;
  }
  static void setupPairs(){ P=new int[NN];
    for(int r=0;r<N;r++) for(int c=0;c<N;c++){ int p=r*N+c; P[p]= CLS.equals("UD") ? (N-1-r)*N+c : (N-1-r)*N+(N-1-c); }
    swapPair = CLS.equals("R180"); }

  public static void main(String[] a) throws Exception {
    N=Integer.parseInt(a[0]); NN=N*N; CLS=a[1]; K=Integer.parseInt(a[2]); int threads=Integer.parseInt(a[3]); long secs=Long.parseLong(a[4]);
    String roots=a[5]; REPORT=Integer.parseInt(a[6]); String mode=a.length>7?a[7]:"exh"; String out=a.length>8?a[8]:null;
    setupPairs();
    List<int[]> rootList=new ArrayList<>(); // {c0,dir}
    for(String t: roots.split(",")) rootList.add(CLS.equals("UD") ? new int[]{Integer.parseInt(t),0} : new int[]{0,Integer.parseInt(t)});
    if(mode.startsWith("probe")){ // Knuth estimate: probe:<samples>
      long S=Long.parseLong(mode.split(":")[1]);
      for(int[] rt: rootList){ W w=new W(); w.probe=true; w.rnd=new Random(12345+rt[0]*7+rt[1]); double sum=0, sum2=0; deadline=Long.MAX_VALUE;
        for(long i=0;i<S;i++){ w.weight=1; w.est=0; St s=root(rt[0],rt[1]); w.run(s); sum+=w.est; sum2+=w.est*w.est; }
        double mean=sum/S, sd=Math.sqrt(Math.max(0,sum2/S-mean*mean)/S);
        System.out.printf("probe %s n=%d k=%d root=%s: est leaves=%.3e (+- %.1e)%n", CLS,N,K,Arrays.toString(rt),mean,sd); }
      return; }
    deadline=System.currentTimeMillis()+secs*1000; long t0=System.currentTimeMillis();
    // split into tasks; leaves above the split depth are scored by the generator itself
    List<St> tasks=new ArrayList<>();
    int SPLIT = Integer.parseInt(System.getProperty("split","5"));
    W gen=new W(); gen.sink=tasks; gen.splitDepth=SPLIT;
    for(int[] rt: rootList){ gen.run(root(rt[0],rt[1])); }
    Collections.shuffle(tasks, new Random(7));
    System.out.println("tasks="+tasks.size()+" (split depth "+SPLIT+")");
    AtomicInteger next=new AtomicInteger(); ExecutorService ex=Executors.newFixedThreadPool(threads); List<Future<W>> fs=new ArrayList<>();
    AtomicLong done=new AtomicLong();
    for(int th=0;th<threads;th++) fs.add(ex.submit(() -> { W w=new W(); int i;
      while((i=next.getAndIncrement())<tasks.size()){ w.run(tasks.get(i)); if(timedOut) break; done.incrementAndGet(); }
      return w; }));
    long L=gen.lv; List<W> ws=new ArrayList<>(); ws.add(gen);
    for(Future<W> f: fs){ W w=f.get(); ws.add(w); L+=w.lv; } ex.shutdown();
    for(W w: ws){ if(w.bV>bestValid){bestValid=w.bV; bestValidS=w.bVS;} if(w.bA>bestAny){bestAny=w.bA; bestAnyS=w.bAS;} for(int i=0;i<4000;i++) hist[i]+=w.hl[i]; }
    StringBuilder rep=new StringBuilder();
    rep.append(String.format("%s n=%d k=%d roots=%s nodes~%d tasksDone=%d/%d timedOut=%b ms=%d%n",CLS,N,K,roots,L,done.get(),tasks.size(),timedOut,System.currentTimeMillis()-t0));
    rep.append("best valid (corner entry) = "+bestValid+"\n"+bestValidS+"\n");
    rep.append("best invalid any-port = "+bestAny+"  "+bestAnyS+"\n");
    rep.append("top of valid-total histogram:"); int shown=0; for(int v=3999;v>=0&&shown<25;v--) if(hist[v]>0){ rep.append(" "+v+":"+hist[v]); shown++; } rep.append('\n');
    List<Map.Entry<String,Integer>> fl=new ArrayList<>(found.entrySet()); fl.sort((x,y)->y.getValue()-x.getValue());
    rep.append("distinct NON-palindromic valid boards >= "+REPORT+": "+fl.size()+"\n");
    for(int i=0;i<Math.min(15,fl.size());i++) rep.append(fl.get(i).getKey()).append('\n');
    System.out.print(rep);
    if(out!=null) try(PrintWriter pw=new PrintWriter(new FileWriter(out,true))){ pw.print(rep); for(Map.Entry<String,Integer> e: fl) pw.print(e.getKey()); }
  }
}
