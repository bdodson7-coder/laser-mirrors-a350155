import java.util.Locale;

/** Prove a ceiling by dropping each possible exit as soon as its own bound suffices.
 * A timeout is inconclusive. No part of the sampling code is used here.
 */
public class Ceiling {
    final Flow f;
    final int n;
    final long end;
    long nodes,cases,eliminated;
    int target,largestTerminal;
    Ceiling(int n,int seconds){
        this.n=n;f=new Flow(n);end=System.nanoTime()+seconds*1000000000L;
    }
    void dfs(int p,int d,int h,int mask,int depth){
        if((++nodes&4095)==0 && System.nanoTime()>=end)throw new Flow.Stop();
        int mark=h;
        while(f.grid[p]>0) {
            int v=f.grid[p];d^=f.shifts[v];
            if(v!=1){f.grid[p]^=1;f.undo[h++]=p;}
            p+=f.step[d];d^=2;
        }
        if(f.grid[p]<0) {
            largestTerminal=Math.max(largestTerminal,h);
            if(h>target)throw new AssertionError("counterexample "+h);
        } else {
            for(int left=mask;left!=0;left&=left-1) {
                int j=Integer.numberOfTrailingZeros(left);
                cases++;
                int u=f.oneExit(p,d,f.boundary[j]);
                // Entry vertical. An odd total hit count entails horizontal exit.
                int total=h+u;
                if((total&1)!=((j/n)&1))total--;
                if(u<0 || total<=target){mask^=1<<j;eliminated++;}
            }
            if(mask!=0){
                for(int a=1;a<=3;a++){
                    f.grid[p]=a;
                    dfs(p,d,h,mask,depth+1);
                }
                f.grid[p]=0;
            }
        }
        while(h>mark)f.grid[f.undo[--h]]^=1;
    }
    public static void main(String[] args)throws Exception{
        Thread.currentThread().setPriority(Thread.MIN_PRIORITY);
        int n=Integer.parseInt(args[0]);
        Ceiling c=new Ceiling(n,Integer.parseInt(args[1]));
        c.f.verify();
        for(int s=0;s<(n+1)/2;s++)
            System.out.printf("entry=%d root=%d%n",s,c.f.bound(c.f.cells[s],0,Integer.MAX_VALUE));
        for(int i=2;i<args.length;i++){
            c.target=Integer.parseInt(args[i]);c.cases=c.eliminated=c.nodes=c.largestTerminal=0;
            long start=System.nanoTime();
            boolean complete=false;
            try{
                for(int s=0;s<(n+1)/2;s++)c.dfs(c.f.cells[s],0,0,(1<<(4*n))-1,0);
                complete=true;
            }catch(Flow.Stop ignored){}
            System.out.printf(Locale.ROOT,"n=%d ceiling=%d proved=%b nodes=%d cases=%d dropped=%d maxVisitedLeaf=%d sec=%.4f%n",
                n,c.target,complete,c.nodes,c.cases,c.eliminated,c.largestTerminal,(System.nanoTime()-start)*1e-9);
            if(!complete)break;
        }
    }
}
