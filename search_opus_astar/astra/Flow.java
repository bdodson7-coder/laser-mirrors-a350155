import java.nio.file.*;
import java.util.*;

/** Java 17. No transposition table, no truncation, one search thread. */
public final class Flow {
    // Ports numbered U,R,D,L clockwise. A ray at p enters through port d.
    // ? = 0, empty = 1, backslash = 2, slash = 3.
    final int n, N, S;
    final int[] step, grid, boundary, cap, edge, walk;
    final int[] witness={0,1,6,18,49,120,233,472};
    final int[] shifts={2,2,1,3};
    final int[] cells;
    int best, gate, period, sweeps=1;
    long nodes, leaves, cuts, tests, cases;
    long deadline=Long.MAX_VALUE;
    static final class Stop extends RuntimeException { private static final long serialVersionUID=1L; }
    Flow(int n) {
        if(n<3 || n>7) throw new IllegalArgumentException();
        this.n=n; N=n*n; S=n+2;
        step=new int[]{-S,1,S,-1};
        grid=new int[S*S]; Arrays.fill(grid,-1);
        cells=new int[N]; boundary=new int[4*n];
        // Indices of the shared undirected edges incident to every cell.
        cap=new int[2*S*S]; edge=new int[4*S*S];
        walk=new int[4*N*5];
        for(int i=0;i<N;i++) {
            int x=i/n,y=i%n,p=(x+1)*S+y+1;
            cells[i]=p; grid[p]=0;
            edge[4*p]=2*p; edge[4*p+1]=2*p+1;
            edge[4*p+2]=2*(p+S);edge[4*p+3]=2*(p-1)+1;
            if(x==0)boundary[y]=edge[4*p];
            if(y==n-1)boundary[n+x]=edge[4*p+1];
            if(x==n-1)boundary[2*n+y]=edge[4*p+2];
            if(y==0)boundary[3*n+x]=edge[4*p+3];
        }
        for(int k=0;k<4;k++) for(int i=0;i<N;i++) {
            int r=i/n,c=i%n;
            if(k>=2) r=n-1-r;
            if(k==1 || k==2)c=n-1-c;
            int p=cells[r*n+c],j=(k*N+i)*5;
            walk[j]=p;
            for(int t=0;t<4;t++)walk[j+1+t]=edge[4*p+((k+t)&3)];
        }
    }
    // Each of four sweeps rotates local (U,R,D,L) by k. Given caps on U,L,
    // R <= L + 2U + bonus and D <= U + 2L + bonus. See README.
    int oneExit(int p,int d,int exit) {
        Arrays.fill(cap,10000000);
        for(int j:boundary)cap[j]=0;
        cap[exit]++;
        // At an internal cut the start stub belongs ONLY to p. Overcounting
        // it on both sides could invalidate a reverse update, so inject locally.
        int source=edge[4*p+d];
        for(int round=0;round<sweeps;round++){
            for(int k=0,j=0;k<4;k++) {
                int good=3-(k&1);
                for(int i=0;i<N;i++,j+=5) {
                    int q=walk[j],u=walk[j+1],r=walk[j+2],b=walk[j+3],l=walk[j+4];
                    int a=cap[u],f=cap[l],v=grid[q];
                    if(q==p){if(u==source)a++;if(l==source)f++;}
                    int right=f,down=a;
                    if(v!=1) {
                        int e=(v==0 || v==good)?1:0;
                        right+=2*a+e;down+=2*f+e;
                    }
                    if(q==p){if(r==source)right--;if(b==source)down--;}
                    if ((right|down)<0) return -1; // impossible exit
                    cap[r]=Math.min(cap[r],right);
                    cap[b]=Math.min(cap[b],down);
                }
            }
        }
        int h=0;
        for(int q:cells) if(grid[q]!=1) {
            int j=q*4;
            int vert=cap[edge[j]]+cap[edge[j+2]],hor=cap[edge[j+1]]+cap[edge[j+3]];
            if(q==p){if((d&1)==0)vert++;else hor++;}
            h+=Math.min(vert,hor);
        }
        return h;
    }
    int bound(int p,int d,int stop) {
        if(grid[p]<0)return 0;
        int max=0;
        for(int ex:boundary) {
            cases++;
            int h=oneExit(p,d,ex);
            if(h>stop)return Integer.MAX_VALUE;
            max=Math.max(max,h);
        }
        return max;
    }
    // Deterministic corridors are part of one node. Each first visit makes 3 children.
    final int[] undo=new int[100000];
    boolean prune(int p,int d,int h,int depth) {
        if(depth<gate || (depth-gate)%period!=0)return false;
        tests++;
        return bound(p,d,best-h)<=best-h;
    }
    void dfs(int p,int d,int h,int depth,int mark) {
        if((++nodes&4095)==0 && System.nanoTime()>=deadline)throw new Stop();
        int top=mark;
        while(grid[p]>0) {
            int v=grid[p];d^=shifts[v];
            if(v!=1){grid[p]^=1;undo[top++]=p;h++;}
            p+=step[d];d^=2;
        }
        if(grid[p]<0){leaves++;best=Math.max(best,h);}
        else if(prune(p,d,h,depth)){cuts++;}
        else {
            for(int v=1;v<=3;v++) {
                grid[p]=v;dfs(p,d,h,depth+1,top);
            }
            grid[p]=0;
        }
        while(top>mark)grid[undo[--top]]^=1;
    }
    void verify() throws Exception {
        List<String> lines=Files.readAllLines(Path.of("board"+n+".txt"));
        int start=lines.get(0).indexOf('V');
        int[] full=grid.clone();
        for(int i=0;i<N;i++)full[cells[i]]="?.\\/".indexOf(lines.get(1+i/n).charAt(i%n));
        // Independent replay uses travel direction, not incident port.
        int travel=2, p=cells[start],h=0,frames=0,lo=1000000,minFull=lo;
        int root=bound(p,0,Integer.MAX_VALUE);
        while(full[p]!=-1) {
            int d=travel^2;
            int u=bound(p,d,Integer.MAX_VALUE);
            lo=Math.min(lo,u+h-witness[n]);
            int[] tmp=grid.clone();
            System.arraycopy(full,0,grid,0,grid.length);
            minFull=Math.min(minFull,bound(p,d,Integer.MAX_VALUE)+h-witness[n]);
            System.arraycopy(tmp,0,grid,0,grid.length);
            if(lo<0 || minFull<0)throw new AssertionError("underestimate at "+frames);
            int v=full[p];if(v<1)throw new AssertionError();
            if(v!=1) {
                travel= v==2 ? 3-travel : travel^1;
                full[p]^=1;h++;
            }
            grid[p]=full[p]; p+=step[travel]; frames++;
        }
        if(h!=witness[n] || bound(p,travel^2,Integer.MAX_VALUE)!=0)throw new AssertionError(h);
        System.out.printf("verified n=%d h=%d frames=%d + exit root=%d minSlack(lazy/full)=%d/%d%n",n,h,frames,root,lo,minFull);
        for(int q:cells)grid[q]=0;
        best=h;cases=0;
    }
    void run(int seconds) {
        long t=System.nanoTime();
        if(seconds>0)deadline=t+(long)seconds*1000000000L;
        boolean done=false;
        try{
            for(int s=0;s<(n+1)/2;s++)dfs(cells[s],0,0,0,0);
            done=true;
        }catch(Stop timeout){}
        double sec=(System.nanoTime()-t)*1e-9;
        System.out.printf(Locale.ROOT,"n=%d gate=%d period=%d sweeps=%d done=%b best=%d nodes=%d leaves=%d tests=%d cuts=%d exitCases=%d sec=%.6f Mnodes/s=%.3f%n",
            n,gate,period,sweeps,done,best,nodes,leaves,tests,cuts,cases,sec,nodes/1e6/sec);
        if(done && (nodes!=3*(nodes-leaves-cuts)+(n+1)/2 || best<witness[n]))throw new AssertionError();
    }
    public static void main(String[] args)throws Exception{
        Thread.currentThread().setPriority(Thread.MIN_PRIORITY);
        for(String arg:args) {
            String[] a=arg.split(",");
            Flow f=new Flow(Integer.parseInt(a[0]));
            if(a.length>4)f.sweeps=Integer.parseInt(a[4]);
            f.verify();
            if(a.length==1)continue;
            f.gate=Integer.parseInt(a[1]);f.period=Integer.parseInt(a[2]);
            if(f.period<=0 || f.sweeps<=0)throw new IllegalArgumentException();
            if(f.gate>f.N || f.n<=5)f.best=0;
            f.run(Integer.parseInt(a[3]));
        }
    }
}


