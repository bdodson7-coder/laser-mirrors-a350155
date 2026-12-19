public class Mid{ public static void main(String[] a)throws Exception{ java.util.List<String> L=java.nio.file.Files.readAllLines(java.nio.file.Paths.get(a[0]));
 int col=L.get(0).indexOf('V'); int[] g=new int[49]; for(int i=0;i<7;i++)for(int j=0;j<7;j++) g[i*7+j]=".\\/".indexOf(L.get(i+1).charAt(j));
 int[] DR={1,0,-1,0},DC={0,1,0,-1}; int[][] RF={{0,0,0,0},{1,0,3,2},{3,2,1,0}}; int r=0,c=col,d=0,h=0;
 while(r>=0&&r<7&&c>=0&&c<7){ int p=r*7+c,v=g[p]; if(h>=235&&h<=237) System.out.println("h="+h+" r="+r+" c="+c+" d="+d+" v="+v); if(v!=0){d=RF[v][d];g[p]=3-v;h++;} r+=DR[d];c+=DC[d]; } System.out.println(h);}}
