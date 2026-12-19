import java.util.*;
public class Rep{ public static void main(String[] a)throws Exception{ List<String> L=new ArrayList<>(); for(String s:java.nio.file.Files.readAllLines(java.nio.file.Paths.get(a[0]))) if(s.trim().length()>0)L.add(s);
 int N=L.size()-1, col=L.get(0).indexOf('V'); int[] g=new int[N*N]; for(int i=0;i<N;i++)for(int j=0;j<N;j++) g[i*N+j]=".\\/".indexOf(L.get(i+1).charAt(j));
 int[] DR={1,0,-1,0},DC={0,1,0,-1}; int[][] RF={{0,0,0,0},{1,0,3,2},{3,2,1,0}};
 List<int[]> hits=new ArrayList<>(); List<int[]> cfg=new ArrayList<>(); List<String> cross=new ArrayList<>();
 int r=0,c=col,d=0; int ax=(N-1)/2;
 while(r>=0&&r<N&&c>=0&&c<N){ int p=r*N+c,v=g[p];
   if(N%2==1&&r==ax&&v==0&&(d==0||d==2)) cross.add("h="+hits.size()+" c="+c+(d==0?"v":"^"));
   if(v!=0){ cfg.add(g.clone()); int dout=RF[v][d]; hits.add(new int[]{p,dout}); d=dout; g[p]=3-v;} r+=DR[d];c+=DC[d]; }
 int H=hits.size(); int bestL=0,bi=0,bj=0;
 for(int s=1;s<H;s++){ int run=0; for(int i=0;i+s<H;i++){ if(hits.get(i)[0]==hits.get(i+s)[0]&&hits.get(i)[1]==hits.get(i+s)[1]){run++; if(run>bestL){bestL=run;bi=i-run+1;bj=i-run+1+s;}} else run=0; } }
 int[] A=cfg.get(bi),B=cfg.get(bj); StringBuilder df=new StringBuilder(); for(int p=0;p<N*N;p++) if(A[p]!=B[p]) df.append(" ("+p/N+","+p%N+")"+".\\/".charAt(A[p])+">"+".\\/".charAt(B[p]));
 System.out.println(a[0]+": hits="+H+" longest repeat L="+bestL+" hits "+(bi+1)+"-"+(bi+bestL)+" == "+(bj+1)+"-"+(bj+bestL)+" B="+(H-2*bestL)+"; cfg diffs:"+df);
 System.out.println("  vertical empty axis-row crossings: "+cross);
}}
