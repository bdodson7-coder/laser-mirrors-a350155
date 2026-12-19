import java.util.*;

/** Sample only surviving prefixes. No dead paths take up space on later frontiers. */
class Frontier extends WindEstimate {
    final Gale newer;
    Frontier(int n,int k,String mode,long seed){
        super(n,k,0,1,seed);
        newer=switch(mode){
            case "link"->new Link(n);
            case "wind"->null;
            case "bolt"->new Gale(n);
            case "hollow"->new Hollow(n);
            default->throw new IllegalArgumentException();
        };
    }
    double sample(){
        int count=(n+1)/2;
        double nodes=count,weight=1;
        for(int i=0;i<count;i++){
            State s=live[i];
            Arrays.fill(s.g,-1);for(int q:f.cells)s.g[q]=0;
            s.p=f.cells[i];s.d=s.h=0;
        }
        while(count>0){
            int next=0,alive=0;
            for(int i=0;i<count;i++){
                State s=live[i];
                int cap=newer==null?b.bound(s.g,s.p,s.d):newer.bound(s.g,s.p,s.d);
                if(s.h+cap<=f.witness[n])continue;
                alive++;
                for(int v=1;v<=3;v++){
                    State t=pool[next];copy(t,s);
                    if(advance(t,v))next++;
                }
            }
            nodes+=3.0*weight*alive;
            count=Math.min(next,K);
            if(next>K)weight*=(double)next/K;
            for(int i=0;i<count;i++){
                int j=next>K?rng.nextInt(i,next):i;
                State temp=pool[j];pool[j]=pool[i];pool[i]=temp;
                copy(live[i],pool[i]);
            }
        }
        return nodes;
    }
    public static void main(String[] args){
        Thread.currentThread().setPriority(Thread.MIN_PRIORITY);
        int n=Integer.parseInt(args[0]),k=Integer.parseInt(args[1]),rep=Integer.parseInt(args[2]);
        long seed=356400+n;
        Frontier e=new Frontier(n,k,args[3],seed);
        System.out.printf("mode=%s n=%d cutoff=%d K=%d reps=%d seed=%d%n",args[3],n,e.f.witness[n],k,rep,seed);
        double sum=0,sq=0;
        for(int i=1;i<=rep;i++){
            double a=e.sample();sum+=a;sq+=a*a;
            System.out.printf(Locale.ROOT,"rep=%d nodes=%.7g%n",i,a);
        }
        double mean=sum/rep,se=Math.sqrt(Math.max(0,sq/rep-mean*mean)/(rep-1));
        System.out.printf(Locale.ROOT,"mean=%.7g SE=%.4g%n",mean,se);
    }
}
