// Verifies boards with the project's LaserSearch.refSim (exact Java reference sim). Input: file with blocks "V-line + n rows".
import java.nio.file.*; import java.util.*;
public class VerifyRef { public static void main(String[] a) throws Exception {
  List<String> L=Files.readAllLines(Paths.get(a[0])); int n=Integer.parseInt(a[1]);
  for(int i=0;i<L.size();i++){ String s=L.get(i).replace("\r",""); if(s.trim().endsWith("V") && s.replace(" ","").equals("V") && i+n<L.size()){
      int col=s.indexOf('V'); String[] rows=new String[n]; for(int k=0;k<n;k++) rows[k]=L.get(i+1+k).replace("\r","");
      System.out.println("col="+col+" refSim="+LaserSearch.refSim(rows,col)+" first="+rows[0]); } } } }
