import java.util.*; import java.io.*;
/*
 * NRPA over the two-sided nearly-symmetric lazy tree (same tree as NearSym, sampled instead of enumerated).
 * Move code = (cell, phase F/B, incoming dir, option) where option: 0-2 symmetric value, 3-5 broken (this cell
 * only), 6-8 value for the free half of an already-broken pair. Score = total if a corner-port end exists,
 * else total/2 (invalid boards are only stepping stones). One single-threaded process per invocation.
 * usage: java NsNrpa n UD|R180 k secs roots level iters reportMin outFile seed
 */
public class NsNrpa {
  static int N, NN, K; static final int[] DR={1,0,-1,0}, DC={0,1,0,-1};
  static final int[][] RF={{0,0,0,0},{1,0,3,2},{3,2,1,0}};
  static int CODES; static Random rnd; static int ITERS; static long deadline;
  static int REPORT; static PrintWriter out; static HashMap<String,Integer> seen=new HashMap<>();
  static int bestValid=0; static String bestBoard=""; static long rollouts=0;
  static int[] rootC; // for the current root
  static NearSym.St rootSt;

  static final class Seq { int n; int[] code=new int[64]; int[][] legal=new int[64][]; double score; int total; boolean valid;
    void add(int c,int[] lg){ if(n==code.length){ code=Arrays.copyOf(code,n*2); legal=Arrays.copyOf(legal,n*2);} code[n]=c; legal[n]=lg; n++; }
    Seq copy(){ Seq s=new Seq(); s.n=n; s.code=code.clone(); s.legal=legal.clone(); s.score=score; s.total=total; s.valid=valid; return s; } }

  static int code(int p,int ph,int d,int opt){ return ((p*2+ph)*4+d)*9+opt; }

  // one rollout guided by policy w; returns sequence with score
  static Seq rollout(double[] w){
    rollouts++;
    NearSym.St s=rootSt.copy(); Seq q=new Seq();
    int[] g=s.gF; int r=s.r,c=s.c,d=s.d,h=0,ph=0,hF=0, eF0=0,eF1=0; int budget=K;
    double[] pr=new double[9]; int[] opts=new int[9];
    while(true){
      if(r<0||r>=N||c<0||c>=N){
        if(ph==0){ hF=h; eF0=r; eF1=c; ph=1; g=s.gB; r=s.bR; c=s.bC; d=s.bD; h=0; continue; }
        int tot=hF+h; boolean valid=NearSym.corner(eF0,eF1)||NearSym.corner(r,c);
        q.total=tot; q.valid=valid; q.score= valid? tot : tot*0.5;
        if(valid && tot>=REPORT) record(s,tot);
        return q;
      }
      int p=r*N+c, v=g[p];
      if(v<0){
        int pq=NearSym.P[p]; int no=0;
        if(pq!=p && s.m[pq]>=0){ int forb=NearSym.cv(s.m[pq]); for(int x=0;x<3;x++) if(x!=forb) opts[no++]=6+x; }
        else { for(int x=0;x<3;x++) opts[no++]=x; if(pq!=p && budget>0) for(int x=0;x<3;x++) opts[no++]=3+x; }
        int[] lg=new int[no]; double z=0; for(int i=0;i<no;i++){ lg[i]=code(p,ph,d,opts[i]); pr[i]=Math.exp(w[lg[i]]); z+=pr[i]; }
        double u=rnd.nextDouble()*z; int pick=no-1; for(int i=0;i<no;i++){ u-=pr[i]; if(u<=0){pick=i;break;} }
        int opt=opts[pick]; q.add(lg[pick], lg);
        int val=opt%3; set(s,p,val);
        if(opt<3){ if(pq!=p) set(s,pq,NearSym.cv(val)); }
        else if(opt<6){ budget--; }
        continue; // re-read cell
      }
      if(v>0){ d=RF[v][d]; g[p]=3-v; h++; }
      r+=DR[d]; c+=DC[d];
    }
  }
  static void set(NearSym.St s,int x,int v){ s.m[x]=v; s.gF[x]=v; s.gB[x]=NearSym.sw(v); }
  static void record(NearSym.St s,int tot){
    // s.m is the full midpoint config chosen (unassigned -> 0 in buildBoard)
    NearSym.St t=rootSt.copy(); t.m=s.m.clone();
    String b=NearSym.buildBoard(t,false,true,0,0,0);
    if(b.startsWith("MISMATCH")){ System.out.println("!! "+b); return; }
    Integer old=seen.putIfAbsent(b,tot);
    if(old==null){ out.print("total="+tot+" root="+Arrays.toString(rootC)+"\n"+b); out.flush();
      if(tot>bestValid){ bestValid=tot; bestBoard=b; System.out.println("NEW BEST "+tot+" @"+(System.currentTimeMillis()/1000)+" rollouts="+rollouts+"\n"+b); } }
  }
  static void adapt(double[] w, Seq best, double alpha){
    double[] nw=w; // in-place variant using old values for normalisation
    for(int i=0;i<best.n;i++){
      int[] lg=best.legal[i]; double z=0; for(int c: lg) z+=Math.exp(w[c]);
      double[] e=new double[lg.length]; for(int j=0;j<lg.length;j++) e[j]=Math.exp(w[lg[j]])/z;
      nw[best.code[i]]+=alpha; for(int j=0;j<lg.length;j++) nw[lg[j]]-=alpha*e[j];
    }
  }
  static Seq nrpa(int level,double[] w){
    if(level==0) return rollout(w);
    Seq best=null; double[] wl=w.clone();
    for(int i=0;i<ITERS;i++){
      if(System.currentTimeMillis()>deadline) break;
      Seq s=nrpa(level-1, wl);
      if(best==null || s.score>=best.score) best=s.copy();
      adapt(wl,best,1.0);
    }
    return best==null?rollout(w):best;
  }
  public static void main(String[] a) throws Exception {
    N=Integer.parseInt(a[0]); NN=N*N; String cls=a[1]; K=Integer.parseInt(a[2]); long secs=Long.parseLong(a[3]);
    String[] roots=a[4].split(","); int level=Integer.parseInt(a[5]); ITERS=Integer.parseInt(a[6]); REPORT=Integer.parseInt(a[7]);
    out=new PrintWriter(new FileWriter(a[8],true)); long seed=Long.parseLong(a[9]); rnd=new Random(seed);
    NearSym.N=N; NearSym.NN=NN; NearSym.CLS=cls; NearSym.K=K; NearSym.setupPairs();
    CODES=NN*2*4*9; long end=System.currentTimeMillis()+secs*1000; int restart=0; long t0=System.currentTimeMillis();
    double breakBias = Double.parseDouble(System.getProperty("breakBias","-1.0"));
    while(System.currentTimeMillis()<end){
      String rt=roots[restart%roots.length]; restart++;
      rootC = cls.equals("UD") ? new int[]{Integer.parseInt(rt),0} : new int[]{0,Integer.parseInt(rt)};
      rootSt=NearSym.root(rootC[0],rootC[1]);
      double[] w=new double[CODES];
      for(int i=0;i<CODES;i++){ int opt=i%9; if(opt>=3&&opt<6) w[i]=breakBias; }
      deadline=Math.min(end, System.currentTimeMillis()+Long.parseLong(System.getProperty("restartSecs","600"))*1000);
      Seq b=nrpa(level,w);
      System.out.println("restart "+restart+" root="+rt+" best="+b.total+" valid="+b.valid+" globalBest="+bestValid+" rollouts="+rollouts+" t="+(System.currentTimeMillis()-t0)/1000+"s");
    }
    System.out.println("FINAL bestValid="+bestValid+" rollouts="+rollouts+"\n"+bestBoard);
    out.close();
  }
}
