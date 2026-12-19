import java.util.*; import java.util.concurrent.*; import java.util.concurrent.atomic.*;
// Time-pinned neighborhood: pick a moment t on the trajectory (state just after hit t), edit k cells of the
// CURRENT config m_t, then run forward and time-reversed backward. Total = fwd + bwd. Every (m', state) is a real board.
// Generalises the palindrome trick (t = midpoint, m symmetric) to "near-palindromes" and arbitrary pins.
public class TimePin {
  static int N; static final int[] DR={1,0,-1,0}, DC={0,1,0,-1};
  static final int[][] RF={{0,0,0,0},{1,0,3,2},{3,2,1,0}}; // RF[type][dir]
  static int run(int[] g,int r,int c,int d,int[] exit){ int h=0;
    while(r>=0&&r<N&&c>=0&&c<N){ int p=r*N+c, v=g[p]; if(v!=0){ d=RF[v][d]; g[p]=3-v; h++; } r+=DR[d]; c+=DC[d]; }
    if(exit!=null){exit[0]=r;exit[1]=c;exit[2]=d;} return h; }
  static int[] parse(String[] rows){ int[] g=new int[N*N]; for(int i=0;i<N;i++) for(int j=0;j<N;j++) g[i*N+j]=".\\/".indexOf(rows[i].charAt(j)); return g; }
  static String show(int[] g,int col){ StringBuilder sb=new StringBuilder(); for(int j=0;j<=col;j++) sb.append(j==col?'V':' '); sb.append('\n');
    for(int i=0;i<N;i++){ for(int j=0;j<N;j++) sb.append(".\\/".charAt(g[i*N+j])); sb.append('\n'); } return sb.toString(); }
  static int[] swap(int[] g){ int[] s=new int[g.length]; for(int i=0;i<g.length;i++) s[i]=g[i]==0?0:3-g[i]; return s; }
  // rotate 90 deg clockwise: (r,c)->(c,N-1-r); '\' <-> '/'
  static int[] rot(int[] g){ int[] o=new int[N*N]; for(int r=0;r<N;r++) for(int c=0;c<N;c++){ int v=g[r*N+c]; o[c*N+(N-1-r)]=v==0?0:3-v; } return o; }
  // Build canonical (enter top, moving down) board from pinned state; returns {col, total} and fills out[]
  static int[] build(int[] m,int r,int c,int d,int[] out){
    int[] f=m.clone(); int hf=run(f,r+DR[d],c+DC[d],d,null);
    int[] b=swap(m); int[] ex=new int[3]; int hb=run(b,r,c,(d+2)%4,ex);
    int[] init=swap(b); int er=ex[0]-DR[ex[2]], ec=ex[1]-DC[ex[2]]; int ed=(ex[2]+2)%4; // entry cell & inward dir
    // rotate until ed == 0 (down). rotation cw maps dir: down->left? compute via cell mapping
    int[] g=init; for(int k=0;k<4&&ed!=0;k++){ g=rot(g); int nr=ec, nc=N-1-er; er=nr; ec=nc; ed=(ed+1)%4; }
    System.arraycopy(g,0,out,0,N*N); return new int[]{ec,hf+hb}; }
  public static void main(String[] a) throws Exception {
    String file=a[0]; int K=Integer.parseInt(a[1]); int threads=Integer.parseInt(a[2]);
    List<String> L=new ArrayList<>(); for(String s: java.nio.file.Files.readAllLines(java.nio.file.Paths.get(file))) if(s.trim().length()>0) L.add(s.replace("\r",""));
    int col=L.get(0).indexOf('V'); N=L.size()-1; int[] g0=parse(L.subList(1,L.size()).toArray(new String[0]));
    int base=run(g0.clone(),0,col,0,null); System.out.println("N="+N+" base="+base+" K="+K);
    // record pinned states after each hit
    List<int[]> cfg=new ArrayList<>(); List<int[]> st=new ArrayList<>();
    { int[] g=g0.clone(); int r=0,c=col,d=0; while(r>=0&&r<N&&c>=0&&c<N){ int p=r*N+c,v=g[p]; if(v!=0){ d=RF[v][d]; g[p]=3-v; cfg.add(g.clone()); st.add(new int[]{r,c,d}); } r+=DR[d]; c+=DC[d]; } }
    // sanity
    int[] tmp=new int[N*N]; for(int t=0;t<cfg.size();t+=97){ int[] s=st.get(t); int[] res=build(cfg.get(t),s[0],s[1],s[2],tmp); if(res[1]!=base) throw new RuntimeException("sanity "+t+" "+res[1]); }
    int NN=N*N; List<int[]> subsets=new ArrayList<>();
    if(K==2){ for(int x=0;x<NN;x++) for(int y=x+1;y<NN;y++) subsets.add(new int[]{x,y}); }
    else if(K==3){ for(int x=0;x<NN;x++) for(int y=x+1;y<NN;y++) for(int z=y+1;z<NN;z++) subsets.add(new int[]{x,y,z}); }
    else if(K==4){ for(int x=0;x<NN;x++) for(int y=x+1;y<NN;y++) for(int z=y+1;z<NN;z++) for(int w=z+1;w<NN;w++) subsets.add(new int[]{x,y,z,w}); }
    else if(K==1){ for(int x=0;x<NN;x++) subsets.add(new int[]{x}); }
    final int pw=(int)Math.pow(3,K); AtomicInteger next=new AtomicInteger(0); AtomicLong evals=new AtomicLong();
    final int[] best={base}; final String[] bestS={""}; long t0=System.currentTimeMillis();
    int T=cfg.size(); int[] hist=new int[2000];
    ExecutorService ex=Executors.newFixedThreadPool(threads); List<Future<?>> fs=new ArrayList<>();
    for(int th=0;th<threads;th++) fs.add(ex.submit(() -> { int[] m=new int[NN], f=new int[NN], b=new int[NN]; long ev=0; int[] out=new int[NN];
      int t; while((t=next.getAndIncrement())<T){ int[] m0=cfg.get(t); int[] s=st.get(t); int r=s[0],c=s[1],d=s[2];
        int[] sw0=swap(m0);
        for(int[] S: subsets){ for(int code=1;code<pw;code++){ int cc=code; boolean same=true;
            System.arraycopy(m0,0,f,0,NN); System.arraycopy(sw0,0,b,0,NN);
            for(int x: S){ int v=cc%3; cc/=3; if(v!=m0[x]) same=false; f[x]=v; b[x]=v==0?0:3-v; }
            if(same) continue;
            int tot=run(f,r+DR[d],c+DC[d],d,null)+run(b,r,c,(d+2)%4,null); ev++;
            if(tot>=base-0){ synchronized(best){ if(tot>best[0] || (tot>base && bestS[0].isEmpty())){
                  System.arraycopy(m0,0,m,0,NN); int cc2=code; for(int x: S){ m[x]=cc2%3; cc2/=3; }
                  int[] res=build(m,r,c,d,out); int chk=run(out.clone(),0,res[0],0,null);
                  best[0]=tot; bestS[0]="t="+t+" total="+tot+" verified="+chk+"\n"+show(out,res[0]); System.out.println("NEW "+bestS[0]); } } }
            if(tot>=base-20) synchronized(hist){ hist[tot]++; } } } }
      evals.addAndGet(ev); return null; }));
    for(Future<?> f: fs) f.get(); ex.shutdown();
    System.out.println("pins="+T+" evals="+evals.get()+" ms="+(System.currentTimeMillis()-t0)+" best="+best[0]);
    StringBuilder hs=new StringBuilder("near-top histogram:"); for(int v=base+50;v>=base-20;v--) if(hist[v]>0) hs.append(" "+v+":"+hist[v]); System.out.println(hs);
    System.out.println(bestS[0]);
  } }
