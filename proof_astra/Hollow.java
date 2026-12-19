import java.util.*;
/** If the center is already empty, drop all center-crossing rewards. */
class Hollow extends Bolt {
    final Gale empty;
    Hollow(int n){this(n,new Table(n),n%2==1?new Table(n,0,true):null);}
    Hollow(int n,Table base,Table hollow){super(n,base);empty=hollow==null?null:new Gale(n,hollow);}
    boolean use(int[] g){return center>=0&&g[center]==1;}
    int fast(int p,int d,int r){return fast(p,d,r,use(f.grid)?empty.tab:tab);}
    int bound(int[] g,int p,int d,int r,boolean precise,int exit){
        return use(g)?empty.bound(g,p,d,r,precise,exit):super.bound(g,p,d,r,precise,exit);
    }
    public static void main(String[] args){
        Thread.currentThread().setPriority(Thread.MIN_PRIORITY);
        long t=System.nanoTime();
        Hollow b=new Hollow(Integer.parseInt(args[0]));
        System.out.printf(Locale.ROOT,"n=%d check=%b setup=%.4f direct=%d largestScore=%d%n",b.n,CHECK,(System.nanoTime()-t)*1e-9,b.tab.direct,b.tab.maximum-BASE);
        for(int i=1;i<args.length;i++){
            String[] a=args[i].split(",");
            Arrays.fill(b.code,0);
            b.run(0,1,Integer.parseInt(a[0]),Integer.parseInt(a[1]));
        }
    }
}
