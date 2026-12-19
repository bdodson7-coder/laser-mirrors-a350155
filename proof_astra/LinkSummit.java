import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;

/** Deterministic threshold proof in parallel. */
class LinkSummit extends Link {
    record Job(int col,int[] grid,int p,int d,int h){}
    static final AtomicInteger next=new AtomicInteger();
    static final List<Job> jobs=new ArrayList<>();
    static final long start=System.nanoTime();
    static double sec(){return (System.nanoTime()-start)*1e-9;}
    final long[][] counts=new long[4][4];
    final int target;
    LinkSummit(Table t,Table e,int target){
        super(t,e);this.target=target;best=target;deadline=Long.MAX_VALUE;
    }
    // Exact unpruned top 8 levels. Terminal prefixes finish here.
    void split(int col,int p,int d,int h,int depth){
        if(depth==8){jobs.add(new Job(col,f.grid.clone(),p,d,h));return;}
        int mark=h;
        nodes++;
        int[] g=f.grid;
        while(g[p]>0){
            int a=g[p];d^=f.shifts[a];
            if(a!=1){g[p]^=1;f.undo[h++]=p;}
            p+=f.step[d];d^=2;
        }
        if(g[p]<0){leaves++;if(h>target)throw new AssertionError("counterexample "+h);}
        else{
            for(int v=1;v<=3;v++){g[p]=v;split(col,p,d,h,depth+1);}
            g[p]=0;
        }
        while(h>mark)g[f.undo[--h]]^=1;
    }
    void tally(int col){
        long[] a=counts[col];a[0]+=nodes;a[1]+=cuts;a[2]+=leaves;nodes=cuts=leaves=0;
    }
    void work(){
        Thread.currentThread().setPriority(Thread.MIN_PRIORITY);
        for(int i;(i=next.getAndIncrement())<jobs.size();){
            Job j=jobs.get(i);
            System.arraycopy(j.grid,0,f.grid,0,z);
            for(int k=0;k<8;k++)code[k]=encode(k,f.grid);
            dfs(j.p,j.d,j.h,8);
            if(best!=target)throw new AssertionError("counterexample "+best);
            tally(j.col);counts[j.col][3]++;
            if(i%2000==0)System.out.printf(Locale.ROOT,"sec=%.3f job=%d/%d%n",sec(),i,jobs.size());
        }
    }
    public static void main(String[] args){
        Thread.currentThread().setPriority(Thread.MIN_PRIORITY);
        int target=Integer.parseInt(args[0]),workers=Integer.parseInt(args[1]);
        if(workers<1||workers>2||target<472||target>1000)throw new IllegalArgumentException();
        System.out.printf("n=7 target=%d workers=%d check=%b%n",target,workers,CHECK);
        Table t=new Table(7,0,false,true),e=new Table(7,0,true,true);
        LinkSummit parent=new LinkSummit(t,e,target);
        for(int i=0;i<4;i++){parent.split(i,parent.f.cells[i],0,0,0);parent.tally(i);}
        System.out.printf(Locale.ROOT,"setup=%.4f jobs=%d direct=%d largestScore=%d%n",sec(),jobs.size(),t.direct,t.maximum-BASE);
        long stop=start+89_900_000_000L;
        ExecutorService pool=Executors.newFixedThreadPool(workers);
        List<Future<LinkSummit>> futures=new ArrayList<>();
        for(int k=0;k<workers;k++)futures.add(pool.submit(()->{LinkSummit b=new LinkSummit(t,e,target);b.deadline=stop;try{b.work();}catch(Flow.Stop timeout){System.out.printf("timeout sec=%.3f completedNodes=%d%n",sec(),Arrays.stream(b.counts).mapToLong(a->a[0]).sum());}return b;}));
        pool.shutdown();
        try{
            for(Future<LinkSummit> future:futures){
                LinkSummit b=future.get();
                for(int i=0;i<4;i++)for(int k=0;k<4;k++)parent.counts[i][k]+=b.counts[i][k];
            }
        }catch(Exception ex){throw new RuntimeException(ex);}
        if(Arrays.stream(parent.counts).mapToLong(a->a[3]).sum()!=jobs.size()){System.out.println("done=false proved=false");return;}
        long jobsDone=0,total=0;
        for(int i=0;i<4;i++){
            long[] a=parent.counts[i];jobsDone+=a[3];total+=a[0];
            if(a[0]!=3*(a[0]-a[1]-a[2])+1)throw new AssertionError();
            System.out.printf("col=%d nodes=%d cuts=%d leaves=%d jobs=%d identity=PASS%n",i,a[0],a[1],a[2],a[3]);
        }
        if(jobsDone!=jobs.size())throw new AssertionError();
        System.out.printf(Locale.ROOT,"done=true proved=true upper=%d nodes=%d jobs=%d wallIncludingSetup=%.6f%n",target,total,jobsDone,sec());
    }
}


