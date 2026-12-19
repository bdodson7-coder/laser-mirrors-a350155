import java.util.*; import java.util.concurrent.*; import java.util.concurrent.atomic.*; import java.io.*;
/*
 * Allocation-free version of NearSym's exhaustive two-sided k-budget lazy DFS (undo stack instead of cloning).
 * Same tree, same semantics; WLOG hF >= hB prune (minF). Tasks are generated with NearSym's splitter, shuffled
 * with a fixed seed, and processed in order, so a partial run covers a uniform random sample of subtrees.
 * usage: java [-DminF=237] [-Dsplit=6] NsFast n UD|R180 k threads secs roots reportMin outFile [startTask]
 */
public class NsFast {
  static int N, NN, K, MINF, REPORT; static final int[] DR={1,0,-1,0}, DC={0,1,0,-1};
  static final int[][] RF={{0,0,0,0},{1,0,3,2},{3,2,1,0}};
  static int[] P; static volatile boolean timedOut=false; static volatile long deadline;
  static final ConcurrentHashMap<String,Integer> found=new ConcurrentHashMap<>(); static PrintWriter out;
  static final AtomicInteger globalBest=new AtomicInteger(0);

  static final class Wk {
    byte[] m=new byte[64], gF=new byte[64], gB=new byte[64]; int fR,fC,fD,bR,bC,bD;
    int[] undo=new int[1<<16]; int up=0; long nodes=0, leaves=0, bLeaves=0; int bestT=0, bestAny=0; long[] hist=new long[1200];
    int hF, eF0, eF1, eF2;
    void load(NearSym.St s){ for(int i=0;i<NN;i++){ m[i]=(byte)s.m[i]; gF[i]=(byte)s.gF[i]; gB[i]=(byte)s.gB[i]; }
      fR=s.fR; fC=s.fC; fD=s.fD; bR=s.bR; bC=s.bC; bD=s.bD; up=0; }
    void set(int x,int v){ m[x]=(byte)v; gF[x]=(byte)v; gB[x]=(byte)(v==0?0:3-v); }
    void clr(int x){ m[x]=-1; gF[x]=-1; gB[x]=-1; }
    // returns nothing; explores subtree from beam state in the given phase
    void dfs(int ph,int r,int c,int d,int h,int budget,boolean broke,int hFp,int ex0,int ex1){
      byte[] g = ph==0?gF:gB; int mark=up;
      while(true){
        if(r<0||r>=N||c<0||c>=N){
          if(ph==0){
            if(!broke){ leaves++; int tot=2*h; if(tot>=REPORT-0 && NearSym.corner(r,c)) palLeaf(tot); break; }
            if(h<MINF){ leaves++; break; }
            // switch to B phase
            dfs(1,bR,bC,bD,0,budget,true,h,r,c); break;
          }
          leaves++; bLeaves++; int tot=hFp+h; boolean valid=NearSym.corner(ex0,ex1)||NearSym.corner(r,c);
          if(valid){ hist[Math.min(tot,1199)]++; if(tot>bestT) bestT=tot; if(tot>=REPORT) record(tot); }
          else if(tot>bestAny) bestAny=tot;
          break;
        }
        int p=r*N+c, v=g[p];
        if(v<0){
          if((++nodes & 0xFFFFF)==0 && System.currentTimeMillis()>deadline) timedOut=true;
          if(timedOut) break;
          int q=P[p];
          if(q!=p && m[q]>=0){ int forb=NearSym.cv(m[q]);
            for(int x=0;x<3;x++) if(x!=forb){ set(p,x); dfs(ph,r,c,d,h,budget,broke,hFp,ex0,ex1); clr(p); if(timedOut) break; } }
          else {
            for(int x=0;x<3;x++){ set(p,x); if(q!=p) set(q,NearSym.cv(x)); dfs(ph,r,c,d,h,budget,broke,hFp,ex0,ex1); clr(p); if(q!=p) clr(q); if(timedOut) break; }
            if(q!=p && budget>0 && !timedOut) for(int x=0;x<3;x++){ set(p,x); dfs(ph,r,c,d,h,budget-1,true,hFp,ex0,ex1); clr(p); if(timedOut) break; }
          }
          break;
        }
        if(v>0){ d=RF[v][d]; g[p]=(byte)(3-v); h++; undo[up++]=p; }
        r+=DR[d]; c+=DC[d];
      }
      // undo flips made in this frame (current-phase grid)
      while(up>mark){ int p=undo[--up]; g[p]=(byte)(3-g[p]); }
    }
    void palLeaf(int tot){ if(tot>bestT) bestT=tot; }
    void record(int tot){
      NearSym.St s=new NearSym.St(); s.m=new int[NN]; for(int i=0;i<NN;i++) s.m[i]=m[i];
      s.fR=fR; s.fC=fC; s.fD=fD; s.bR=bR; s.bC=bC; s.bD=bD; s.gF=new int[NN]; s.gB=new int[NN];
      String b=NearSym.buildBoard(s,false,true,0,0,0);
      if(found.size()>20000 && tot<450) return;
      if(found.putIfAbsent(b,tot)==null){ synchronized(NsFast.class){ out.print("total="+tot+"\n"+b); out.flush();
          if(tot>globalBest.get()){ globalBest.set(tot); System.out.println("NEW "+tot+" t="+(System.currentTimeMillis()/1000)+"\n"+b); System.out.flush(); } } }
    }
  }
  public static void main(String[] a) throws Exception {
    N=Integer.parseInt(a[0]); NN=N*N; String cls=a[1]; K=Integer.parseInt(a[2]); int threads=Integer.parseInt(a[3]); long secs=Long.parseLong(a[4]);
    String roots=a[5]; REPORT=Integer.parseInt(a[6]); out=new PrintWriter(new FileWriter(a[7],true)); int start=a.length>8?Integer.parseInt(a[8]):0;
    MINF=Integer.parseInt(System.getProperty("minF","0")); int SPLIT=Integer.parseInt(System.getProperty("split","6"));
    NearSym.N=N; NearSym.NN=NN; NearSym.CLS=cls; NearSym.K=K; NearSym.setupPairs(); P=NearSym.P; NearSym.REPORT=1<<30;
    deadline=System.currentTimeMillis()+secs*1000; long t0=System.currentTimeMillis();
    // generate tasks with NearSym splitter (its shallow leaves are palindromes or short: scored there, ignored here)
    List<NearSym.St> tasks=new ArrayList<>(); NearSym.W gen=new NearSym.W(); gen.sink=tasks; gen.splitDepth=SPLIT;
    NearSym.deadline=Long.MAX_VALUE;
    for(String t: roots.split(",")){ int v=Integer.parseInt(t); gen.run(cls.equals("UD")?NearSym.root(v,0):NearSym.root(0,v)); }
    Collections.shuffle(tasks,new Random(7));
    System.out.println("tasks="+tasks.size()+" split="+SPLIT+" minF="+MINF+" start="+start+" genBest="+gen.bV); System.out.flush();
    AtomicInteger next=new AtomicInteger(start); AtomicInteger done=new AtomicInteger(); ExecutorService ex=Executors.newFixedThreadPool(threads);
    List<Future<Wk>> fs=new ArrayList<>(); AtomicLong totNodes=new AtomicLong();
    for(int th=0;th<threads;th++) fs.add(ex.submit(() -> { Wk w=new Wk(); int i;
      while(!timedOut && (i=next.getAndIncrement())<tasks.size()){ NearSym.St s=tasks.get(i); w.load(s);
        w.dfs(s.phase, s.r, s.c, s.d, s.h, s.budget, s.broke, s.hF, s.exF0, s.exF1);
        if(!timedOut){ int dn=done.incrementAndGet(); if(dn%Math.max(1,tasks.size()/200)==0){ System.out.println("progress "+dn+"/"+(tasks.size()-start)+" nextIdx="+next.get()+" t="+(System.currentTimeMillis()-t0)/1000+"s best="+globalBest.get()); System.out.flush(); } } }
      return w; }));
    long nodes=0, leaves=0, bl=0; int best=0, bestAny=0; long[] hist=new long[1200];
    for(Future<Wk> f: fs){ Wk w=f.get(); nodes+=w.nodes; leaves+=w.leaves; bl+=w.bLeaves; best=Math.max(best,w.bestT); bestAny=Math.max(bestAny,w.bestAny); for(int i=0;i<1200;i++) hist[i]+=w.hist[i]; }
    ex.shutdown();
    StringBuilder sb=new StringBuilder();
    sb.append(String.format("SUMMARY %s n=%d k=%d roots=%s minF=%d tasksDone=%d/%d (startIdx=%d, last claimed=%d) timedOut=%b nodes=%d leaves=%d Bleaves=%d ms=%d%n",
      cls,N,K,roots,MINF,done.get(),tasks.size()-start,start,Math.min(next.get(),tasks.size()),timedOut,nodes,leaves,bl,System.currentTimeMillis()-t0));
    sb.append("best two-sided valid total="+best+" (incl. palindromic leaves seen), best invalid any-port two-sided="+bestAny+"\n");
    sb.append("two-sided valid histogram top:"); int shown=0; for(int v=1199;v>=0&&shown<30;v--) if(hist[v]>0){ sb.append(" "+v+":"+hist[v]); shown++; } sb.append('\n');
    List<Map.Entry<String,Integer>> fl=new ArrayList<>(found.entrySet()); fl.sort((x,y)->y.getValue()-x.getValue());
    sb.append("distinct boards >= "+REPORT+": "+fl.size()+"\n"); for(int i=0;i<Math.min(5,fl.size());i++) sb.append(fl.get(i).getKey());
    System.out.print(sb); out.print(sb); out.close();
  }
}
