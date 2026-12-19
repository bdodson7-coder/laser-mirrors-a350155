import java.io.*; import java.util.*;

/**
 * Best-first / beam search over the full (non-symmetric) 7x7 lazy decision tree, ordered by
 * Astra's Hollow upper bound U (proof_astra/Hollow.java, copied verbatim into ./astra).
 *
 * Tree: exactly Astra's. Enter the top of column s (s = 0..3 covers all 28 ports by symmetry),
 * follow the ray; at the first visit of an unknown cell branch into empty, '\', '/'.
 * Grid codes (Flow): 0 unknown, 1 empty, 2 '\', 3 '/'. Mirrors flip (2<->3) on every hit.
 * A node is stored as its INITIAL board (2 bits/cell) plus entry column; the state is
 * recovered by deterministic replay (the lazy tree has no transpositions).
 *
 * Sound pruning: a node with hits + U <= INC (default 472) cannot beat INC and is discarded.
 * Ordering key = 16*hits + W16*U (W16=16 is A* order on f = hits + U).
 * mode=dive : pop the best node, then greedily follow its best child down to a leaf/cut,
 *             pushing the siblings (best-first with diving, like MIP branch-and-bound).
 * mode=dfs  : same diving, but the heap key is the decision depth, i.e. ordinary DFS (baseline).
 * mode=pure : pop best, push all surviving children (plain A* / best-first).
 * The heap is a beam: when it exceeds CAP the lowest-key half is dropped (NOT exhaustive;
 * the largest f ever dropped is logged as "droppedMaxF").
 *
 * Usage: java AStar <mode dive|pure> <W16> <seconds> <capMillions> <tag> [inc=472] [logLeavesAtLeast=381]
 */
public class AStar {
    static final int n=Integer.getInteger("n",7);
    final Hollow H; final int[] g, cells, step; final int z; final int[] cellOf;
    final int INC, W16, CAP, LOGMIN; final boolean dive, DFS; final String tag;
    // heap
    long[] A,B; int[] K,F; int size=0;
    long pops=0, expansions=0, childEvals=0, leaves=0, cutsN=0, culls=0, dropped=0, pushes=0;
    int droppedMaxF=0, bestLeaf=0, bestLeafEntry=-1; long bestLo, bestHi;
    long[] leafHist=new long[1200];
    final HashSet<String> logged=new HashSet<>();
    PrintWriter leafLog;
    final int[] undo=new int[1<<16];

    AStar(Hollow h,int inc,int w16,int capM,boolean dive,boolean dfs,String tag,int logMin) throws IOException {
        H=h; g=h.f.grid; cells=h.f.cells; step=h.f.step; z=g.length; INC=inc; W16=w16; CAP=capM*1000000; this.dive=dive; DFS=dfs; this.tag=tag; LOGMIN=logMin;
        cellOf=new int[z]; Arrays.fill(cellOf,-1); for(int i=0;i<n*n;i++) cellOf[cells[i]]=i;
        A=new long[CAP+64]; B=new long[CAP+64]; K=new int[CAP+64]; F=new int[CAP+64];
        leafLog=new PrintWriter(new FileWriter("out/leaves_"+tag+".txt",true),true);
    }
    // ---- board packing: cell i value 0..3 -> bits; entry s in B bits 50..51
    static int get(long lo,long hi,int i){ return i<32? (int)(lo>>>(2*i))&3 : (int)(hi>>>(2*(i-32)))&3; }
    static long setLo(long lo,int i,int v){ return i<32? (lo&~(3L<<(2*i)))|((long)v<<(2*i)) : lo; }
    static long setHi(long hi,int i,int v){ return i<32? hi : (hi&~(3L<<(2*(i-32))))|((long)v<<(2*(i-32))); }
    static int entry(long hi){ return (int)(hi>>>50)&3; }

    int P,D,Hh; // replayed state
    /** Load the initial board into the grid and run to the first unknown cell (or exit). Returns true at a decision. */
    boolean replay(long lo,long hi){
        for(int i=0;i<n*n;i++) g[cells[i]]=get(lo,hi,i);
        int p=cells[entry(hi)], d=0, h=0;
        while(g[p]>0){ int a=g[p]; d^=H.f.shifts[a]; if(a!=1){ g[p]^=1; h++; } p+=step[d]; d^=2; }
        P=p; D=d; Hh=h; return g[p]==0;
    }
    int bound(int p,int d){
        for(int j=0;j<8;j++) H.code[j]=H.encode(j,g);
        return Math.min(H.fast(p,d,0),H.fast(p,d,1));
    }
    // ---- heap ops (max-heap on K)
    static final int NOISE=Integer.getInteger("noise",0); static final long SEED=Long.getLong("seed",1); Random rng=new Random(SEED);
    void push(long a,long b,int k,int f){
        if(NOISE>0&&!DFS) k=Math.min(65535,k+rng.nextInt(NOISE+1));
        if(size>=CAP) cull();
        int i=size++; while(i>0){ int par=(i-1)>>1; if(K[par]>=k) break; A[i]=A[par];B[i]=B[par];K[i]=K[par];F[i]=F[par]; i=par; }
        A[i]=a;B[i]=b;K[i]=k;F[i]=f; pushes++;
    }
    void siftDown(int i){
        long a=A[i],b=B[i]; int k=K[i],f=F[i];
        while(true){ int c=2*i+1; if(c>=size) break; if(c+1<size&&K[c+1]>K[c]) c++; if(K[c]<=k) break; A[i]=A[c];B[i]=B[c];K[i]=K[c];F[i]=F[c]; i=c; }
        A[i]=a;B[i]=b;K[i]=k;F[i]=f;
    }
    long popA,popB; int popF;
    void pop(){ popA=A[0];popB=B[0];popF=F[0]; size--; if(size>0){ A[0]=A[size];B[0]=B[size];K[0]=K[size];F[0]=F[size]; siftDown(0);} pops++; }
    void cull(){
        int[] hist=new int[1<<16]; for(int i=0;i<size;i++) hist[K[i]]++;
        int keep=CAP/2, acc=0, t=(1<<16)-1; while(t>0&&acc+hist[t]<=keep){ acc+=hist[t]; t--; }
        int j=0; for(int i=0;i<size;i++){ if(K[i]>t){ A[j]=A[i];B[j]=B[i];K[j]=K[i];F[j]=F[i]; j++; } else { dropped++; if(F[i]>droppedMaxF) droppedMaxF=F[i]; } }
        size=j; for(int i=size/2-1;i>=0;i--) siftDown(i); culls++;
        System.out.printf(Locale.ROOT,"[%s] cull #%d keepKey>%d kept=%d droppedTotal=%d droppedMaxF=%d%n",tag,culls,t,size,dropped,droppedMaxF);
    }
    // ---- leaves
    void leaf(long lo,long hi,int h) throws IOException {
        leaves++; leafHist[Math.min(h,leafHist.length-1)]++;
        if(h>bestLeaf){ bestLeaf=h; bestLo=lo; bestHi=hi; bestLeafEntry=entry(hi);
            System.out.printf(Locale.ROOT,"[%s] t=%ds new best leaf %d (entry col %d)%n%s",tag,(System.nanoTime()-t0)/1000000000L,h,entry(hi),show(lo,hi)); }
        if(h>=LOGMIN){ String s=show(lo,hi); if(logged.add(s)){ leafLog.printf("score=%d col=%d tag=%s%n%s%n",h,entry(hi),tag,s); } }
        if(h>INC){
            try(PrintWriter pw=new PrintWriter(new FileWriter("out/FOUND_"+h+"_"+tag+"_"+System.currentTimeMillis()+".txt"))){ pw.printf("score=%d col=%d%n%s",h,entry(hi),show(lo,hi)); }
            System.out.printf("[%s] !!!!! FOUND %d > %d !!!!!%n%s",tag,h,INC,show(lo,hi));
        }
    }
    static String show(long lo,long hi){
        StringBuilder sb=new StringBuilder(); int s=entry(hi);
        for(int j=0;j<n;j++) sb.append(j==s?'V':' '); sb.append('\n');
        for(int r=0;r<n;r++){ for(int c=0;c<n;c++) sb.append("..\\/".charAt(get(lo,hi,r*n+c))); sb.append('\n'); }
        return sb.toString();
    }
    // ---- expansion
    long[] cA=new long[3], cB=new long[3]; int[] cK=new int[3], cF=new int[3], cQ=new int[3]; int nc;
    static int depth(long lo,long hi){ return Long.bitCount((lo|(lo>>>1))&0x5555555555555555L)+Long.bitCount((hi|(hi>>>1))&0x0005555555555555L); }
    /** Expand node (lo,hi), whose replayed state is at a decision. Fills surviving children. */
    void expand(long lo,long hi) throws IOException {
        expansions++; nc=0;
        int p0=P,d0=D,h0=Hh, ci=cellOf[p0];
        for(int v=1;v<=3;v++){
            childEvals++;
            long lo2=setLo(lo,ci,v), hi2=setHi(hi,ci,v);
            int top=0, p=p0, d=d0, h=h0; g[p]=v;
            while(g[p]>0){ int a=g[p]; d^=H.f.shifts[a]; if(a!=1){ g[p]^=1; undo[top++]=p; h++; } p+=step[d]; d^=2; }
            if(g[p]<0) leaf(lo2,hi2,h);
            else {
                int u=bound(p,d);
                if(h+u<=INC) cutsN++;
                else { cA[nc]=lo2; cB[nc]=hi2; cF[nc]=h+u; cK[nc]=16*h+W16*u; cQ[nc]=DFS?depth(lo2,hi2):cK[nc]; nc++; }
            }
            while(top>0){ int q=undo[--top]; g[q]^=1; }
            g[p0]=0;
        }
    }
    long t0;
    void run(long seconds) throws IOException {
        t0=System.nanoTime(); long deadline=t0+seconds*1000000000L, nextLog=t0+30000000000L;
        for(int ep=0; System.nanoTime()<deadline; ep++){
        rng=new Random(SEED+ep); size=0;
        System.out.printf("[%s] === episode %d seed=%d noise=%d (fresh beam from the 4 roots) ===%n",tag,ep,SEED+ep,NOISE);
        for(int s=0;s<4;s++){ long hi=((long)s)<<50; replay(0,hi); int u=bound(P,D); push(0,hi,DFS?0:16*Hh+W16*u,Hh+u);
            System.out.printf("[%s] root entry col %d: U=%d%n",tag,s,u); }
        while(size>0){
            if((pops&1023)==0){ long now=System.nanoTime(); if(now>deadline) break;
                if(now>nextLog){ nextLog=now+30000000000L; status(now); } }
            pop();
            if(!replay(popA,popB)) throw new AssertionError("stored node is not a decision");
            long lo=popA, hi=popB;
            while(true){
                expand(lo,hi);
                if(nc==0) break;
                if(!dive){ for(int i=0;i<nc;i++) push(cA[i],cB[i],cQ[i],cF[i]); break; }
                int b=0; if(NOISE>0&&!DFS) for(int i=0;i<nc;i++) cK[i]+=rng.nextInt(NOISE+1); for(int i=1;i<nc;i++) if(cK[i]>cK[b]) b=i;
                for(int i=0;i<nc;i++) if(i!=b) push(cA[i],cB[i],cQ[i],cF[i]);
                lo=cA[b]; hi=cB[b];
                if(!replay(lo,hi)) throw new AssertionError("child not a decision");
            }
        }
        if(DFS||NOISE==0) break; // deterministic modes: one episode only
        }
        status(System.nanoTime());
        System.out.printf("[%s] DONE heapEmpty=%b (empty heap with zero drops would be a proof that nothing beats %d)%n",tag,size==0,INC);
        StringBuilder hs=new StringBuilder(); for(int i=leafHist.length-1, shown=0;i>=0&&shown<25;i--) if(leafHist[i]>0){ hs.append(i).append(':').append(leafHist[i]).append(' '); shown++; }
        System.out.println("["+tag+"] top leaf histogram score:count  "+hs);
        leafLog.close();
    }
    void status(long now){
        double sec=(now-t0)*1e-9;
        int topF=size>0?F[0]:-1, maxF=0, minF=Integer.MAX_VALUE; for(int i=0;i<size;i++){ maxF=Math.max(maxF,F[i]); minF=Math.min(minF,F[i]); }
        System.out.printf(Locale.ROOT,"[%s] t=%.0fs pops=%d exp=%d childEvals=%d (%.2fM/s) leaves=%d cuts=%d heap=%d heapMaxF=%d heapMinF=%d topKeyF=%d dropped=%d droppedMaxF=%d bestLeaf=%d%n",
            tag,sec,pops,expansions,childEvals,childEvals/1e6/sec,leaves,cutsN,size,maxF,size>0?minF:-1,topF,dropped,droppedMaxF,bestLeaf);
    }
    public static void main(String[] a) throws Exception {
        Thread.currentThread().setPriority(Thread.MIN_PRIORITY);
        String mode=a[0]; int w16=Integer.parseInt(a[1]); long secs=Long.parseLong(a[2]); int capM=Integer.parseInt(a[3]); String tag=a[4];
        int inc=a.length>5?Integer.parseInt(a[5]):472, logMin=a.length>6?Integer.parseInt(a[6]):381;
        long t=System.nanoTime(); Hollow h=new Hollow(n);
        System.out.printf(Locale.ROOT,"[%s] Hollow tables built in %.1fs; mode=%s W16=%d cap=%dM inc=%d%n",tag,(System.nanoTime()-t)*1e-9,mode,w16,capM,inc);
        new AStar(h,inc,w16,capM,!mode.equals("pure"),mode.equals("dfs"),tag,logMin).run(secs);
    }
}
