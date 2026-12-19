import java.nio.file.*; import java.util.*;
/** Re-scores every 'V' + n-row block in a file with LaserSearch.refSim (compile with -cp ..). Usage: java -cp .;.. VerifyRef file [n] */
public class VerifyRef { public static void main(String[] a) throws Exception {
  int n=a.length>1?Integer.parseInt(a[1]):7; List<String> L=Files.readAllLines(Path.of(a[0]));
  for(int i=0;i+n<L.size();i++){ String l=L.get(i); if(l.trim().equals("V")){ int col=l.indexOf('V'); String[] rows=new String[n];
    for(int r=0;r<n;r++){ String x=L.get(i+1+r); while(x.length()<n) x+="."; rows[r]=x.substring(0,n);} 
    System.out.println("col="+col+" javaRefSim="+LaserSearch.refSim(rows,col)+" row0="+rows[0]); } } } }
