import java.util.*;
import java.nio.file.*;

/** Deterministic probe of the Hamming ball around the 472 board, fixed entrance. */
class Nearby {
    final Flow f=new Flow(7);
    final int[] seed=f.grid.clone();
    final long[] count=new long[5];
    final int[] best=new int[5];
    int start;
    void visit(int from,int edits){
        int p=start,d=0,h=0;
        int[] g=f.grid;
        System.arraycopy(seed,0,g,0,g.length);
        while(g[p]>0){
            int a=g[p];d^=f.shifts[a];
            if(a!=1){g[p]^=1;h++;}
            p+=f.step[d];d^=2;
        }
        count[edits]++;best[edits]=Math.max(best[edits],h);
        if(h>472){
            System.out.println("candidate="+h);
            for(int i=0;i<49;i++){
                System.out.print("?.\\/".charAt(seed[f.cells[i]]));
                if(i%7==6)System.out.println();
            }
        }
        if(edits==4)return;
        for(int i=from;i<49;i++){
            int q=f.cells[i],a=seed[q];
            for(int v=1;v<=3;v++)if(v!=a){seed[q]=v;visit(i+1,edits+1);}
            seed[q]=a;
        }
    }
    public static void main(String[] args)throws Exception{
        Thread.currentThread().setPriority(Thread.MIN_PRIORITY);
        Nearby b=new Nearby();
        List<String> lines=Files.readAllLines(Path.of("board7.txt"));
        b.start=b.f.cells[lines.get(0).indexOf('V')];
        for(int i=0;i<49;i++)b.seed[b.f.cells[i]]="?.\\/".indexOf(lines.get(1+i/7).charAt(i%7));
        b.visit(0,0);
        if(b.best[0]!=472)throw new AssertionError();
        long expected=1;
        for(int i=0;i<5;i++){
            if(i>0)expected=expected*(50-i)*2/i;
            if(b.count[i]!=expected)throw new AssertionError();
            System.out.printf("edits=%d count=%d best=%d%n",i,b.count[i],b.best[i]);
        }
    }
}
