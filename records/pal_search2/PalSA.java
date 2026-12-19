import java.util.*; import java.util.concurrent.*; import java.util.concurrent.atomic.*;
// UD time-reversal palindromes on N x N (odd or even N). Midpoint config m has m(r,c)==m(N-1-r,c).
// Odd N: midpoint = beam going down through empty axis cell (ax,s). Even N: beam crossing from row N/2-1 to N/2 in column s.
// Total hits = 2 * half-path hits. Modes:
//   sa   N secs threads [seedfile]  : simulated annealing over pair-units (half the variables)
//   ring core7file                  : 9x9 = 472 midpoint core (rows 1..7, col offset 0..2) + exhaustive lazy-DFS ring
public class PalSA {
  static int N; static final int[] DR={1,0,-1,0}, DC={0,1,0,-1};
  static final int[][] RF={{0,0,0,0},{1,0,3,2},{3,2,1,0}};
  static int run(int[] g,int r,int c,int d){ int h=0;
    while(r>=0&&r<N&&c>=0&&c<N){ int p=r*N+c, v=g[p]; if(v!=0){ d=RF[v][d]; g[p]=3-v; h++; } r+=DR[d]; c+=DC[d]; } return h; }
  static int[] swap(int[] g){ int[] s=new int[g.length]; for(int i=0;i<g.length;i++) s[i]=g[i]==0?0:3-g[i]; return s; }
  static int startRow(){ return (N%2==1)? (N-1)/2+1 : N/2; }
  static int half(int[] m,int s){ if(N%2==1 && m[((N-1)/2)*N+s]!=0) return -1; return run(m.clone(),startRow(),s,0); }
  // full board from midpoint: backward run on swapped config from the midpoint, going up
  static String full(int[] m,int s){ int[] b=swap(m); int r= (N%2==1)?(N-1)/2:N/2-1, c=s, d=2;
    while(r>=0&&r<N&&c>=0&&c<N){ int p=r*N+c,v=b[p]; if(v!=0){ d=RF[v][d]; b[p]=3-v; } r+=DR[d]; c+=DC[d]; }
    int[] init=swap(b); int er=r-DR[d], ec=c-DC[d], ed=(d+2)%4; int[] g=init;
    for(int k=0;k<4&&ed!=0;k++){ int[] o=new int[N*N]; for(int rr=0;rr<N;rr++) for(int cc=0;cc<N;cc++){ int v=g[rr*N+cc]; o[cc*N+(N-1-rr)]=v==0?0:3-v; } g=o; int nr=ec, nc=N-1-er; er=nr; ec=nc; ed=(ed+1)%4; }
    int chk=run(g.clone(),0,ec,0);
    StringBuilder sb=new StringBuilder("verified="+chk+" entry col="+ec+"\n"); for(int j=0;j<=ec;j++) sb.append(j==ec?'V':' '); sb.append('\n');
    for(int i=0;i<N;i++){ for(int j=0;j<N;j++) sb.append(".\\/".charAt(g[i*N+j])); sb.append('\n'); } return sb.toString(); }
  static String showM(int[] m){ StringBuilder sb=new StringBuilder(); for(int i=0;i<N;i++){ for(int j=0;j<N;j++) sb.append(m[i*N+j]<0?'?':".\\/".charAt(m[i*N+j])); sb.append('\n'); } return sb.toString(); }
  static void setU(int[] m,int r,int c,int v){ m[r*N+c]=v; m[(N-1-r)*N+c]=v; }

  public static void main(String[] a) throws Exception {
    if(a[0].equals("sa")) sa(a); else if(a[0].equals("ring")) ring(a); }

  static void sa(String[] a) throws Exception {
    N=Integer.parseInt(a[1]); long secs=Long.parseLong(a[2]); int threads=Integer.parseInt(a[3]);
    int H=(N+1)/2; // unit rows 0..H-1 (row H-1 is axis for odd N)
    long deadline=System.currentTimeMillis()+secs*1000; AtomicInteger gbest=new AtomicInteger(0); final String[] bs={""};
    ExecutorService ex=Executors.newFixedThreadPool(threads); List<Future<?>> fs=new ArrayList<>();
    for(int th=0;th<threads;th++){ final long seed=th*7919+System.nanoTime(); fs.add(ex.submit(() -> { SplittableRandom R=new SplittableRandom(seed);
      while(System.currentTimeMillis()<deadline){
        int[] m=new int[N*N]; for(int r=0;r<H;r++) for(int c=0;c<N;c++) setU(m,r,c,R.nextInt(3)); int s=R.nextInt(N);
        if(N%2==1) m[((N-1)/2)*N+s]=0;
        int cur=half(m,s), best=cur; long steps=4_000_000L*(N>=9?2:1); double T0=0.12,T1=0.01;
        for(long it=0;it<steps;it++){ double T=T0*Math.pow(T1/T0,(double)it/steps);
          int[] m2=m.clone(); int s2=s; int k=1+R.nextInt(3);
          for(int q=0;q<k;q++) setU(m2,R.nextInt(H),R.nextInt(N),R.nextInt(3));
          if(R.nextInt(50)==0) s2=R.nextInt(N);
          if(N%2==1) m2[((N-1)/2)*N+s2]=0;
          int v=half(m2,s2); if(v<0) continue;
          if(v>=cur || R.nextDouble()<Math.exp((Math.log(v+1)-Math.log(cur+1))/T)){ m=m2; s=s2; cur=v;
            if(v>best){ best=v; if(2*v>gbest.get()){ synchronized(bs){ if(2*v>gbest.get()){ gbest.set(2*v); bs[0]="total="+(2*v)+" start col="+s+"\nmidpoint:\n"+showM(m)+full(m,s); System.out.println("t+"+(secs*1000-(deadline-System.currentTimeMillis()))/1000+"s NEW "+(2*v)); } } } } }
          if(System.currentTimeMillis()>deadline) break; } }
      return null; })); }
    for(Future<?> f: fs) f.get(); ex.shutdown(); System.out.println("BEST "+bs[0]); }

  // ---------- ring: fixed 7x7 midpoint core inside 9x9, exhaustive over ring units ----------
  static long leaves; static int rbest; static String rbs="";
  static void dfs(int[] g,int[] m,int r,int c,int d,int h){
    while(true){ if(r<0||r>=N||c<0||c>=N){ leaves++; if(2*h>rbest){ rbest=2*h; rbs=showM(m); lastM=m.clone(); } return; }
      int p=r*N+c, v=g[p];
      if(v<0){ int q=(N-1-r)*N+c; for(int s=0;s<3;s++){ int[] g2=g.clone(), m2=m.clone(); g2[p]=s; g2[q]=s; m2[p]=s; m2[q]=s; dfs(g2,m2,r,c,d,h); } return; }
      if(v>0){ d=RF[v][d]; g[p]=3-v; h++; } r+=DR[d]; c+=DC[d]; } }
  static int[] lastM;
  static void ring(String[] a) throws Exception {
    // 1) recover 472 midpoint config
    List<String> L=new ArrayList<>(); for(String s: java.nio.file.Files.readAllLines(java.nio.file.Paths.get(a[1]))) if(s.trim().length()>0) L.add(s.replace("\r",""));
    N=7; int col=L.get(0).indexOf('V'); int[] g=new int[49]; for(int i=0;i<7;i++) for(int j=0;j<7;j++) g[i*7+j]=".\\/".indexOf(L.get(i+1).charAt(j));
    int tot=run(g.clone(),0,col,0); int[] m7=null; int s7=-1;
    { int[] w=g.clone(); int r=0,c=col,d=0,h=0; while(r>=0&&r<7&&c>=0&&c<7){ if(h==tot/2 && r==3 && (d==0||d==2) && w[r*7+c]==0){ m7=(d==0)?w.clone():swap(w); s7=c; break; }
        int p=r*7+c,v=w[p]; if(v!=0){ d=RF[v][d]; w[p]=3-v; h++; } r+=DR[d]; c+=DC[d]; } }
    boolean sym=true; for(int r=0;r<7;r++) for(int c=0;c<7;c++) if(m7[r*7+c]!=m7[(6-r)*7+c]) sym=false;
    System.out.println("472 total="+tot+" midpoint col="+s7+" symmetric="+sym+" half="+half(m7,s7)+"\n"+showM(m7));
    // 2) embed in 9x9
    N=9; int globalBest=0; String gb="";
    for(int flip=0;flip<2;flip++) for(int off=0;off<=2;off++){
      int[] base=new int[81]; Arrays.fill(base,-1);
      for(int r=0;r<7;r++) for(int c=0;c<7;c++){ int v=m7[r*7+(flip==0?c:6-c)]; if(flip==1&&v!=0) v=3-v; base[(r+1)*9+c+off]=v; }
      for(int s=0;s<9;s++){ int ax=4*9+s; if(base[ax]>0) continue; int[] b=base.clone(); b[ax]=0;
        leaves=0; rbest=0; rbs=""; dfs(b.clone(),b.clone(),5,s,0,0);
        System.out.println("flip="+flip+" off="+off+" start="+s+" leaves="+leaves+" best="+rbest);
        if(rbest>globalBest){ globalBest=rbest; int[] mm=lastM.clone(); for(int i=0;i<81;i++) if(mm[i]<0) mm[i]=0; gb="flip="+flip+" off="+off+" s="+s+" total="+rbest+"\n"+showM(lastM)+full(mm,s); } } }
    System.out.println("RING BEST "+gb); }
}
