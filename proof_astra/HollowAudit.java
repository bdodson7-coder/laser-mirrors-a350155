import java.util.*;
import java.nio.file.*;

/** Enumerate first-visit choices independently by coordinates. An entire
 * class of boards has the same ray if only untouched cells differ. */
class HollowAudit {
    final Bolt b;
    final boolean empty;
    final int n,S;
    final int[] dx={-1,0,1,0},dy={0,1,0,-1};
    final int[] init,g;
    final int[][] min;
    int best,slack=100000,minLazy=100000;
    long paths,boards,frames,weightedFrames;
    HollowAudit(int n,boolean empty){
        this.empty=empty;
        this.n=n;b=new Bolt(n,new Gale.Table(n,0,empty));S=n+2;
        init=b.f.grid.clone();g=init.clone();
        min=n<=4?new int[4*b.tab.count+1][b.tab.states]:null;
        if(min!=null){
            for(int t=0;t<min.length;t++)for(int m=b.tab.states-1;m>=0;m--){
                int bit=b.tab.missing(m);
                if(bit==0)min[t][m]=t==0?b.tab.free[m]:b.tab.exact(m,t-1);
                else{
                    int x=min[t][m+bit],y=min[t][m+2*bit],z=min[t][m+3*bit];
                    min[t][m]=Math.min(x&65535,Math.min(y&65535,z&65535))|
                        (Math.min(x>>>16,Math.min(y>>>16,z>>>16))<<16);
                }
            }
        }
    }
    // Minimum over ALL completions on cells never touched by the ray,
    // checking the specific tile of the actual exit, not just the best exit.
    int lowerOverUntouched(int p,int d,int r,int exit){
        int l=p+r*b.z;
        for(int a=0;a<4;a++){
            int j=4*r+a,m=b.encode(j,g);
            int t=p!=b.center&&b.index[l]==j?1+b.local[4*l+d]:0;
            b.v[a]=min[t][m];
        }
        return b.total(p,b.index[exit+r*b.z]%4);
    }
    void packed(int[] state,int p,int d,int r,int floor){
        for(int j=4*r;j<4*r+4;j++)b.code[j]=b.encode(j,state);
        int v=b.fast(p,d,r);
        if(v<floor||(state[p]==0&&v!=b.bound(state,p,d,r,false,-1)))
            throw new AssertionError("packed lookup");
    }
    void checkFrame(int p,int d,int r,int m,int u,int need){
        packed(g,p,d,r,m);
        packed(b.f.grid,p,d,r,u);
    }
    void replay(int col,int hits,int exit,long copies,boolean witness){
        if(empty&&init[b.center]>1)return;
        paths++;boards+=copies;best=Math.max(best,hits);
        System.arraycopy(init,0,g,0,g.length);
        int[] lazy=b.f.grid;
        for(int q:b.f.cells)lazy[q]=0;
        int x=0,y=col,dir=2,h=0;
        while(x>=0&&x<n&&y>=0&&y<n){
            int p=(x+1)*S+y+1,d=dir^2,need=hits-h;
            frames++;weightedFrames+=copies;
            for(int r=0;r<2;r++){
                int m=witness?b.bound(g,p,d,r,true,exit):lowerOverUntouched(p,d,r,exit);
                int u=b.bound(lazy,p,d,r,true,exit);
                checkFrame(p,d,r,m,u,need);
                slack=Math.min(slack,m-need);minLazy=Math.min(minLazy,u-need);
                if(m<need||u<need||b.bound(lazy,p,d,r,false,-1)<u||
                    b.bound(g,p,d,r,false,-1)<m)throw new AssertionError("wind "+n+" "+frames+" "+need+" "+u+" "+m);
            }
            int v=g[p];if(v==0)throw new AssertionError();
            if(v!=1){
                dir=v==2?3-dir:dir^1;
                g[p]^=1;h++;
            }
            lazy[p]=g[p];x+=dx[dir];y+=dy[dir];
        }
        int out=(x+1)*S+y+1;
        if(h!=hits||out-S*dx[dir]-dy[dir]!=exit||b.bound(g,out,dir^2)!=0||
           b.bound(lazy,out,dir^2)!=0)throw new AssertionError("exit");
    }
    void enumerate(int col){
        System.arraycopy(init,0,g,0,g.length);
        int x=0,y=col,dr=1,dc=0,h=0,p=-1;
        while(x>=0&&x<n&&y>=0&&y<n){
            p=(x+1)*S+y+1;
            int v=g[p];
            if(v==0){
                for(int a=1;a<=3;a++){init[p]=a;enumerate(col);}
                init[p]=0;return;
            }
            if(v!=1){
                int tmp=dr;dr=v==2?dc:-dc;dc=v==2?tmp:-tmp;
                g[p]^=1;h++;
            }
            x+=dr;y+=dc;
        }
        long mult=1;for(int q:b.f.cells)if(init[q]==0&&(!empty||q!=b.center))mult*=3;
        replay(col,h,p,mult,n>=5);
    }
    void run()throws Exception{
        if(n<=4){
            for(int col=0;col<n;col++)enumerate(col);
            long count=n;for(int q:b.f.cells)count*=3;
            if(empty)count/=3;
            if(count!=boards)throw new AssertionError("coverage");
        }else{
            List<String> lines=Files.readAllLines(Path.of("board"+n+".txt"));
            for(int i=0;i<n*n;i++)init[b.f.cells[i]]=".\\/".indexOf(lines.get(i/n+1).charAt(i%n))+1;
            if(empty)init[b.center]=1;
            enumerate(lines.get(0).indexOf('V'));
        }
        if(paths==0)throw new AssertionError();
        if(!empty&&best!=b.f.witness[n])throw new AssertionError("score");
        System.out.printf("emptyCenter="+empty+" PASS n=%d score=%d paths=%d boardEntryPairs=%d frames=%d weightedFrames=%d + exits minSlack(full/lazy)=%d/%d%n",n,best,paths,boards,frames,weightedFrames,slack,minLazy);
    }
    public static void main(String[] args)throws Exception{
        Thread.currentThread().setPriority(Thread.MIN_PRIORITY);
        for(int n=3;n<=7;n++){
            new HollowAudit(n,false).run();
            if(n%2==1)new HollowAudit(n,true).run();
        }
    }
}









