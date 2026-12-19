import java.util.*;
public class Rep2{ public static void main(String[] a)throws Exception{ List<String> L=new ArrayList<>(); for(String s:java.nio.file.Files.readAllLines(java.nio.file.Paths.get(a[0]))) if(s.trim().length()>0)L.add(s);
 int N=L.size()-1, col=L.get(0).indexOf('V'); int[] g=new int[N*N]; for(int i=0;i<N;i++)for(int j=0;j<N;j++) g[i*N+j]=".\\/".indexOf(L.get(i+1).charAt(j));
 int[] DR={1,0,-1,0},DC={0,1,0,-1}; int[][] RF={{0,0,0,0},{1,0,3,2},{3,2,1,0}}; List<Integer> P=new ArrayList<>();
 int r=0,c=col,d=0; while(r>=0&&r<N&&c>=0&&c<N){int p=r*N+c,v=g[p]; if(v!=0){P.add(p); d=RF[v][d]; g[p]=3-v;} r+=DR[d];c+=DC[d];}
 int H=P.size(), min=Integer.parseInt(a[1]);
 for(int s=1;s<H;s++){ int run=0; for(int i=0;i+s<=H;i++){ boolean eq=i+s<H&&P.get(i).equals(P.get(i+s)); if(eq) run++; else { if(run>=min) System.out.println("shift "+s+": hits "+(i-run+1)+"-"+i+" == "+(i-run+1+s)+"-"+(i+s)+" (L="+run+")"); run=0; } } }
}}
