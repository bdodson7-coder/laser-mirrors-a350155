import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;

/** Independent from-zero proof. Split after 8 decisions, one mutable grid per worker. */
class Six extends Jet {
    static final AtomicInteger next=new AtomicInteger();
    static final List<Job> jobs=new ArrayList<>();
    record Job(int col,int[] grid,int[] original,int p,int d,int h){}
    static volatile int record;
    static final long start=System.nanoTime();
    static double sec(){return (System.nanoTime()-start)*1e-9;}
    final int[] original=new int[z];
    int col;
    final long[][] counts=new long[3][4];
    Six(Table shared){super(6,shared);}
    void save(int h){
        synchronized(Six.class){
            if(h<=record)return;
            record=h;
            StringBuilder b=new StringBuilder();
            for(int i:f.cells)b.append(".\\ /".replace(" ","").charAt(Math.max(1,original[i])-1));
            System.out.printf(Locale.ROOT,"sec=%.3f col=%d newBest=%d rows=%s%n",sec(),col,h,b);
        }
    }
    void search(int p,int d,int h,int split){
        if(split==0){jobs.add(new Job(col,f.grid.clone(),original.clone(),p,d,h));return;}
        int mark=h;
        nodes++;
        int[] g=f.grid;
        while(g[p]>0){
            int a=g[p];d^=f.shifts[a];
            if(a!=1){g[p]^=1;f.undo[h++]=p;}
            p+=f.step[d];d^=2;
        }
        if(g[p]<0){leaves++;if(h>record)save(h);}
        else if(h+bound(g,p,d,0,false,-1)<=record)cuts++;
        else{
            g[p]=original[p]=2;search(p,d,h,split-1);
            g[p]=original[p]=3;search(p,d,h,split-1);
            g[p]=original[p]=1;search(p,d,h,split-1);
            g[p]=original[p]=0;
        }
        while(h>mark)g[f.undo[--h]]^=1;
    }
    void tally(){
        long[] a=counts[col];a[0]+=nodes;a[1]+=cuts;a[2]+=leaves;nodes=cuts=leaves=0;
    }
    void work(){
        Thread.currentThread().setPriority(Thread.MIN_PRIORITY);
        for(int i;(i=next.getAndIncrement())<jobs.size();){
            Job j=jobs.get(i);col=j.col;
            System.arraycopy(j.grid,0,f.grid,0,z);System.arraycopy(j.original,0,original,0,z);
            search(j.p,j.d,j.h,-1);tally();counts[col][3]++;
            if(i%1000==0)System.out.printf(Locale.ROOT,"sec=%.3f job=%d/%d best=%d%n",sec(),i,jobs.size(),record);
        }
    }
    public static void main(String[] args){
        Thread.currentThread().setPriority(Thread.MIN_PRIORITY);
        System.out.println("n=6 initial=0 entry columns 0,1,2 workers=3");
        Table t=new Table(6);
        Six parent=new Six(t);
        for(int i=0;i<3;i++){parent.col=i;parent.search(parent.f.cells[i],0,0,8);parent.tally();}
        ExecutorService pool=Executors.newFixedThreadPool(3);
        List<Future<Six>> futures=new ArrayList<>();
        for(int k=0;k<3;k++)futures.add(pool.submit(()->{Six b=new Six(t);b.work();return b;}));
        pool.shutdown();
        try{
            for(Future<Six> future:futures){
                Six b=future.get();
                for(int i=0;i<3;i++)for(int k=0;k<4;k++)parent.counts[i][k]+=b.counts[i][k];
            }
        }catch(Exception e){throw new RuntimeException(e);}
        long jobsDone=0,total=0;
        for(int i=0;i<3;i++){
            long[] a=parent.counts[i];jobsDone+=a[3];total+=a[0];
            if(a[0]!=3*(a[0]-a[1]-a[2])+1)throw new AssertionError();
            System.out.printf("col=%d nodes=%d cuts=%d leaves=%d jobs=%d identity=PASS%n",i,a[0],a[1],a[2],a[3]);
        }
        if(jobsDone!=jobs.size())throw new AssertionError();
        System.out.printf(Locale.ROOT,"done=true exact=%d nodes=%d jobs=%d wallIncludingSetup=%.6f%n",record,total,jobsDone,sec());
    }
}
