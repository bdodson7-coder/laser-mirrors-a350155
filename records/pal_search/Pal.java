// Palindromic (180-deg time-reversal) 7x7 search: midpoint config anti-symmetric, beam at empty center.
public class Pal {
  static final int N=7, C=24; // center index 24
  static int[] orbitOf=new int[49]; static int[][] orbitCells=new int[24][2];
  static long leaves=0, deadline; static int best=0, bestCorner=0; static int[] bestG, bestCG; static int bestDir, bestCDir;
  static int startDir; static boolean timedOut=false;
  static final int[] DR={1,0,-1,0}, DC={0,1,0,-1}; // 0 down,1 right,2 up,3 left
  static int refl(int d,int m){ // m=1 '\' : (dr,dc)->(dc,dr); m=2 '/' : ->(-dc,-dr)
    int dr=DR[d],dc=DC[d],nr,nc; if(m==1){nr=dc;nc=dr;}else{nr=-dc;nc=-dr;}
    for(int k=0;k<4;k++) if(DR[k]==nr&&DC[k]==nc) return k; return -1; }
  static int[][] RF=new int[4][3];
  // g: -1 unassigned, 0 empty,1,2
  static void run(int[] g,int r,int c,int d,int h){
    while(true){
      if(r<0||r>=N||c<0||c>=N){ leaves++; finish(g,h,r,c,d); return; }
      int p=r*N+c, v=g[p];
      if(v<0){ // branch on orbit
        if((leaves&0xFFFFF)==0 && System.currentTimeMillis()>deadline){timedOut=true;return;}
        int o=orbitOf[p], a=orbitCells[o][0], b=orbitCells[o][1];
        for(int s=0;s<3;s++){
          if(timedOut) return;
          int[] g2=g.clone();
          if(s==0){g2[a]=0;g2[b]=0;} else {g2[a]=s; g2[b]=3-s;}
          run(g2,r,c,d,h);
        }
        return;
      }
      if(v>0){ d=RF[d][v]; g[p]=3-v; h++; }
      r+=DR[d]; c+=DC[d];
    }
  }
  static int[] cur0;
  static void finish(int[] g,int h,int r,int c,int d){
    int tot=2*h;
    // corner exit check (OEIS rule: entry at a corner along an edge)
    int rr=Math.min(Math.max(r,0),N-1), cc=Math.min(Math.max(c,0),N-1);
    boolean corner=(rr==0||rr==N-1)&&(cc==0||cc==N-1);
    if(tot>best){best=tot; bestG=g.clone(); bestDir=startDir;}
    if(corner&&tot>bestCorner){bestCorner=tot; bestCG=g.clone(); bestCDir=startDir;}
  }
  static String show(int[] g){ StringBuilder sb=new StringBuilder(); for(int i=0;i<N;i++){for(int j=0;j<N;j++){int v=g[i*N+j]; sb.append(v<0?'?':".\\/".charAt(v));} sb.append('\n');} return sb.toString(); }
  // reconstruct initial board: run backward from midpoint == run forward from mid with reversed dir? we just verify by simulating forward from entry.
  public static void main(String[] a){
    for(int d=0;d<4;d++){RF[d][1]=refl(d,1);RF[d][2]=refl(d,2);}
    int k=0; for(int p=0;p<49;p++){ if(p==C) continue; int q=48-p; if(p<q){orbitCells[k][0]=p;orbitCells[k][1]=q;orbitOf[p]=k;orbitOf[q]=k;k++;} }
    String mode=a[0]; long secs=Long.parseLong(a[1]);
    String[] mid={"/\\...\\/",".\\\\.\\\\.","..\\\\\\..","../.\\..","..///..",".//.//.","\\/.../\\"};
    int[] base=new int[49]; for(int p=0;p<49;p++) base[p]=-1; base[C]=0;
    for(int p=0;p<49;p++){int i=p/7,j=p%7; boolean outer=(i==0||i==6||j==0||j==6);
      boolean fix = mode.equals("ring")?outer : mode.equals("core")?!outer : false;
      if(fix) base[p]=".\\/".indexOf(mid[i].charAt(j)); }
    deadline=System.currentTimeMillis()+secs*1000; long t0=System.currentTimeMillis();
    for(startDir=0;startDir<4;startDir++){ run(base.clone(),3+DR[startDir],3+DC[startDir],startDir,0); }
    System.out.println("mode="+mode+" leaves="+leaves+" timedOut="+timedOut+" ms="+(System.currentTimeMillis()-t0));
    System.out.println("best any-port="+best+" dir="+bestDir+"\n"+show(bestG));
    System.out.println("best corner-port="+bestCorner+" dir="+bestCDir+"\n"+(bestCG==null?"none":show(bestCG)));
  }
}
