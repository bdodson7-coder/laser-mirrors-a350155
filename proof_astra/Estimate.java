import java.util.*;

/** Unbiased tree-size estimates by uniform resampling of live prefixes at each depth. */
public class Estimate {
    final Flow f;
    final int K, n, gate, stride;
    final SplittableRandom rng;
    static class State {
        final int[] g;
        int p,d,h; boolean cut;
        State(Flow f){g=new int[f.grid.length];}
    }
    final State[] live,pool;
    Estimate(int n,int K,int gate,int stride,long seed){
        this.n=n;this.K=K;this.gate=gate;this.stride=stride;f=new Flow(n);
        rng=new SplittableRandom(seed);
        live=new State[K];pool=new State[3*K];
        for(int i=0;i<K;i++)live[i]=new State(f);
        for(int i=0;i<3*K;i++)pool[i]=new State(f);
    }
    void copy(State to,State from) {
        System.arraycopy(from.g,0,to.g,0,to.g.length);
        to.p=from.p;to.d=from.d;to.h=from.h;to.cut=from.cut;
    }
    boolean advance(State s,int v) {
        int[] g=s.g;int p=s.p,d=s.d;
        g[p]=v;
        while(g[p]>0) {
            int a=g[p];d^=f.shifts[a];
            if(a!=1){g[p]^=1;s.h++;}
            p+=f.step[d];d^=2;
        }
        s.p=p;s.d=d;
        return g[p]==0;
    }
    // Return estimates of raw nodes, pruned nodes, tests, cuts, exit cases, leaves.
    double[] trial(boolean details){
        int count=(n+1)/2;
        double raw=count,pruned=count,weight=1,tests=0,cuts=0,cases=0;
        for(int i=0;i<count;i++){
            State s=live[i];
            Arrays.fill(s.g,-1);for(int q:f.cells)s.g[q]=0;
            s.p=f.cells[i];s.d=s.h=0;s.cut=false;
        }
        for(int depth=0;count>0;depth++) {
            int next=0,alive=0,rejected=0,before=0;
            int[] upper=details && depth%5==0 ? new int[count]:null;
            boolean check=depth>=gate && (depth-gate)%stride==0;
            long prior=f.cases;
            for(int i=0;i<count;i++) {
                State s=live[i];
                if(upper!=null){
                    System.arraycopy(s.g,0,f.grid,0,s.g.length);
                    long saved=f.cases;
                    upper[i]=s.h+f.bound(s.p,s.d,Integer.MAX_VALUE);
                    f.cases=saved;
                }
                if(!s.cut){
                    before++;
                    if(check){
                        System.arraycopy(s.g,0,f.grid,0,s.g.length);
                        if(f.bound(s.p,s.d,f.witness[n]-s.h)<=f.witness[n]-s.h){
                            s.cut=true;rejected++;
                        }
                    }
                    if(!s.cut)alive++;
                }
                for(int v=1;v<=3;v++){
                    State t=pool[next];copy(t,s);
                    if(advance(t,v))next++;
                }
            }
            if(upper!=null){
                Arrays.sort(upper);
                int pass=0;
                for(int u:upper)if(u<=f.witness[n])pass++;
                System.out.printf("quantiles depth=%d count=%d cut=%d p50=%d p90=%d p99=%d%n",
                    depth,count,pass,upper[count/2],upper[count*9/10],upper[count*99/100]);
            }
            if(check)tests+=before*weight;
            cases+=weight*(f.cases-prior);cuts+=weight*rejected;
            if(details)System.out.printf(Locale.ROOT,"depth=%d rawPrior=%.5g live=%.5g before=%.5g rejected=%.5g after=%.5g%n",
                  depth,raw,weight*count,weight*before,weight*rejected,weight*alive);
            raw+=3.0*weight*count;pruned+=3.0*weight*alive;
            count=Math.min(next,K);
            for(int i=0;i<count;i++){
                int j=next>K?rng.nextInt(i,next):i;
                State temp=pool[j];pool[j]=pool[i];pool[i]=temp;
                copy(live[i],pool[i]);
            }
            if(next>K)weight*=(double)next/K;
        }
        return new double[]{raw,pruned,tests,cuts,cases,(2*raw+(n+1)/2)/3};
    }
    public static void main(String[] args) throws Exception {
        Thread.currentThread().setPriority(Thread.MIN_PRIORITY);
        int n=Integer.parseInt(args[0]),k=Integer.parseInt(args[1]),rep=Integer.parseInt(args[2]);
        int gate=Integer.parseInt(args[3]),stride=Integer.parseInt(args[4]);
        long seed=20261217+n;
        long t=System.nanoTime();
        Estimate e=new Estimate(n,k,gate,stride,seed);
        e.f.verify();
        double[] sum=new double[6],sq=new double[6];
        System.out.printf("n=%d K=%d reps=%d gate=%d stride=%d seed=%d%n",n,k,rep,gate,stride,seed);
        for(int i=1;i<=rep;i++){
            double[] a=e.trial(i==1);
            System.out.printf(Locale.ROOT,"rep=%d raw=%.6g pruned=%.6g tests=%.6g cuts=%.6g cases=%.6g leaves=%.6g elapsed=%.3f%n",
                i,a[0],a[1],a[2],a[3],a[4],a[5],(System.nanoTime()-t)*1e-9);
            for(int j=0;j<6;j++){sum[j]+=a[j];sq[j]+=a[j]*a[j];}
        }
        for(int j=0;j<6;j++){
            double mean=sum[j]/rep;
            double se=Math.sqrt(Math.max(0,sq[j]/rep-mean*mean)/(rep-1));
            System.out.printf(Locale.ROOT,"%s mean=%.6g SE=%.3g%n",
              "raw pruned tests cuts cases leaves".split(" ")[j],mean,se);
        }
    }
}
