import java.util.*;
/** Runs proof_astra's Frontier estimator unchanged, but at a chosen cutoff, so its
 *  estimate can be compared with exact GPU node counts at that cutoff. */
class FrontierAt {
    public static void main(String[] args){
        Thread.currentThread().setPriority(Thread.MIN_PRIORITY);
        int n=Integer.parseInt(args[0]),k=Integer.parseInt(args[1]),rep=Integer.parseInt(args[2]);
        String mode=args[3]; int cutoff=Integer.parseInt(args[4]);
        long seed=356400+n;
        Frontier e=new Frontier(n,k,mode,seed);
        e.f.witness[n]=cutoff;
        System.out.printf("mode=%s n=%d cutoff=%d K=%d reps=%d seed=%d%n",mode,n,cutoff,k,rep,seed);
        double sum=0,sq=0; long t=System.nanoTime();
        for(int i=1;i<=rep;i++){
            double a=e.sample();sum+=a;sq+=a*a;
            System.out.printf(Locale.ROOT,"rep=%d nodes=%.7g sec=%.1f%n",i,a,(System.nanoTime()-t)*1e-9);
        }
        double mean=sum/rep,se=Math.sqrt(Math.max(0,sq/rep-mean*mean)/(rep-1));
        System.out.printf(Locale.ROOT,"mean=%.7g SE=%.4g%n",mean,se);
    }
}
