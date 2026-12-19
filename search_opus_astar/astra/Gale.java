import java.util.*;

/** Four rectangles in cyclic order around a singleton (odd)
 * or four disjoint squares (even). The second tiling is reflected. */
class Gale {
    static final int BASE=4096;
    static final class Table {
        final int h,w,count,states,scale;
        final int[] free,any,ports,step,bonus;
        final int[] shift={0,2,1,3};
        final int[] dx={-1,0,1,0},dy={0,1,0,-1};
        int full,maximum;
        static int join(int x,int y){
            return Math.max(x&65535,y&65535)|(Math.max(x>>>16,y>>>16)<<16);
        }
        int add(int x,int cost){
            int a=x&65535,b=x>>>16;
            if(a!=0 && (a+=cost)<=0)throw new AssertionError("underflow");
            if(b!=0 && (b+=cost)<=0)throw new AssertionError("underflow");
            if(Math.max(a,b)>=32768)throw new AssertionError("packing");
            maximum=Math.max(maximum,Math.max(a,b));
            return a|(b<<16);
        }
        Table(int n){this(n,0);} Table(int n,int skew){this(n,skew,false);} Table(int n,int skew,boolean hollow){this(n,skew,hollow,false);}
        final long[] send,receive;
        int lastPort;
        Table(int n,int skew,boolean hollow,boolean link){
            h=n/2;w=n-h;count=w*h;scale=h==w?1:2;
            states=1<<(2*count);
            free=new int[states];
            // At a decision the pending digit is unknown, so omit it.
            any=new int[4*count*(states/4)];
            ports=new int[w+h];
            send=link?new long[any.length]:null;
            receive=link?new long[states]:null;
            step=new int[4*count];bonus=new int[4*count];
            for(int i=0;i<count;i++){
                int r=i/w,c=i%w;
                for(int d=0;d<4;d++){
                    int a=r+dx[d],b=c+dy[d];
                    step[4*i+d]=a<0||b<0?-2:a>=h||b>=w?-1:a*w+b;
                    if(a==h&&b==h&&scale==2)bonus[4*i+d]=1;
                }
            }
            for(int i=0;i<h;i++)ports[i]=4*(i*w+w-1)+1;
            for(int i=0;i<w;i++)ports[h+i]=4*((h-1)*w+i)+2;
            // Internal seams. Two tiles account for the same crossing
            // with opposite signs. The center edge keeps its +1 bonus.
            if(scale==2)for(int i=0;i<h;i++){
                int price=(h==3&&i==0)?3:2;
                bonus[ports[i]]=-price;
                bonus[ports[h+i]]=price;
            }
            // Across each seam the adjacent tile has the opposite skew.
            for(int i=0;i<2*h;i++)bonus[ports[i]]+=skew;
            if(scale==2)bonus[ports[2*h]]=hollow?0:1+Integer.signum(skew);
            for(int m=states-1;m>=0;m--){
                if(missing(m)!=0)continue;
                full++;solve(m);
                if(link)for(int i=0;i<ports.length;i++){
                    int t=ports[i],v=advance(m,t,bonus[t]);
                    if((v&65535)!=0)receive[m]|=lane(v,i);
                }
                for(int t=0;t<4*count;t++){
                    int idx=slot(m,t);
                    int v=first(m,t);
                    any[idx]=join(any[idx],v);
                    if(link&&v!=0)send[idx]=maxPorts(send[idx],lane(v,lastPort));
                }
            }
            for(int m=states-1;m>=0;m--){
                int bit=missing(m);if(bit==0)continue;
                free[m]=merge(free,m,bit);
                if(link)receive[m]=mergePorts(receive,m,bit);
            }
            int block=states/4;
            for(int t=0;t<4*count;t++)for(int m=block-1;m>=0;m--){
                int bit=Integer.lowestOneBit(~(m|(m>>>1))&((block-1)/3));
                int i=t*block+m;
                if(bit!=0){
                    any[i]=merge(any,i,bit);
                    if(link)send[i]=mergePorts(send,i,bit);
                }
            }
        }
        // One nine-bit score per interface, zero for impossible.
        static long lane(int v,int i){
            int a=Math.max(v&65535,v>>>16)-BASE+8;
            if(a<=0||a>511)throw new AssertionError("port range");
            return (long)a<<(9*i);
        }
        static long maxPorts(long a,long b){
            long x=0;
            for(int i=0;i<63;i+=9)x|=Math.max((a>>>i)&511,(b>>>i)&511)<<i;
            return x;
        }
        static long mergePorts(long[] a,int i,int bit){
            return maxPorts(a[i+bit],maxPorts(a[i+2*bit],a[i+3*bit]));
        }
        static int merge(int[] a,int i,int bit){
            return join(a[i+bit],join(a[i+2*bit],a[i+3*bit]));
        }
        int missing(int m){return Integer.lowestOneBit(~(m|(m>>>1))&((states-1)/3));}
        int solve(int m){
            int v=free[m];
            if(v==-1)throw new AssertionError("cycle");
            if(v!=0)return v;
            free[m]=-1;
            v=BASE; // zero score, stop without external exit
            for(int t:ports)v=join(v,advance(m,t,bonus[t]));
            return free[m]=v;
        }
        int advance(int m,int t,int cost){
            int q=t>>2,d=t&3;
            for(;;){
                int bit=q*2,a=m>>bit&3;
                if(a==0)throw new AssertionError();
                d^=shift[a];
                if(a!=1){m^=1<<bit;cost+=scale;}
                t=q*4+d;q=step[t];d^=2;
                if(q==-2)return add(BASE<<16,cost);
                if(q==-1){
                    int result=add(solve(m),cost+bonus[t]);
                    if(send!=null)lastPort=(t&3)==1?(t>>2)/w:h+(t>>2)%w;
                    return result;
                }
            }
        }
        int direct;
        int slot(int m,int t){
            int mask=(1<<((t>>2)*2))-1;
            return t*(states/4)+(m&mask)+((m>>>2)&~mask);
        }
        int first(int m,int t){
            // A segment going directly outside earns nothing on other tiles.
            int v=advance(m,t,0);
            if((v&65535)!=0)return v;
            int hits=((v>>>16)-BASE)/scale;
            if(hits>direct)direct=hits;
            return 0;
        }
        int exact(int m,int t){
            if(((m>>>((t>>2)*2))&3)==0)return any[slot(m,t)];
            int b=missing(m);
            if(b==0)return first(m,t);
            return join(exact(m+b,t),join(exact(m+2*b,t),exact(m+3*b,t)));
        }
    }
    final int n,z,center;
    final Table tab;
    final Flow f;
    final int[] coord,mirror,local,index;
    final int[] v=new int[4];
    Gale(int n){this(n,new Table(n));} Gale(int n,Table shared){
        if(n<3||n>7)throw new IllegalArgumentException();
        this.n=n;f=new Flow(n);z=f.grid.length;
        center=n%2==0?-1:f.cells[n*n/2];
        tab=shared;
        coord=new int[8*tab.count];mirror=new int[8];
        local=new int[8*z];index=new int[2*z];
        for(int j=0;j<8;j++){
            int k=j%4;
            mirror[j]=(k&1)^(j/4);
            for(int i=0;i<tab.count;i++){
                int r=i/tab.w,c=i%tab.w;
                for(int a=0;a<k;a++){int tmp=r;r=c;c=n-1-tmp;}
                if(j>=4)c=n-1-c;
                int p=f.cells[r*n+c],l=p+(j/4)*z;
                coord[j*tab.count+i]=p;index[l]=j;
                for(int d=0;d<4;d++){
                    int dir=j>=4?(-d&3):d;
                    local[4*l+d]=4*i+((dir-k)&3);
                }
            }
        }
    }
    int encode(int j,int[] g){
        int a=0;
        for(int i=0;i<tab.count;i++){
            int x=g[coord[j*tab.count+i]];
            
            a|=x<<(2*i);
        }
        return mirror[j]==0?a:a^((a>>>1)&0x55555555);
    }
    // Select exactly one exterior exit in the four distinct rectangles.
    int total(int p,int exitTile){
        int best=p==center?-1:tab.direct;
        for(int a=0;a<4;a++){
            if(exitTile>=0&&a!=exitTile)continue;
            int x=v[a]>>>16,y=v[(a+1)&3]&65535,b=v[(a+2)&3]&65535,c=v[(a+3)&3]&65535;
            if(x==0||y==0||b==0||c==0)continue;
            best=Math.max(best,(x+y+b+c-4*BASE+(p==center?1:0))/tab.scale);
        }
        return best;
    }
    int bound(int[] g,int p,int d,int r,boolean precise,int exit){
        if(g[p]<0)return 0;
        for(int a=0;a<4;a++){
            int j=4*r+a,m=encode(j,g);
            if(p!=center&&index[p+r*z]==j){
                int t=local[(p+r*z)*4+d];
                v[a]=tab.exact(m,t);
            }else v[a]=tab.free[m];
        }
        return total(p,exit<0?-1:index[exit+r*z]%4);
    }
    int bound(int[] g,int p,int d){
        int u=bound(g,p,d,0,false,-1);
        return n%2==0?u:Math.min(u,bound(g,p,d,1,false,-1));
    }
    static final boolean EMPTY_FIRST=Boolean.getBoolean("emptyFirst");
    long nodes,leaves,cuts,tests;
    int best,gate,period;
    long deadline;
    void dfs(int p,int d,int h,int depth){
        if((++nodes&16383)==0&&System.nanoTime()>=deadline)throw new Flow.Stop();
        int mark=h;
        int[] g=f.grid;
        while(g[p]>0){
            int a=g[p]; d^=f.shifts[a];
            if(a!=1){g[p]^=1;f.undo[h++]=p;}
            p+=f.step[d];d^=2;
        }
        if(g[p]<0){leaves++;best=Math.max(best,h);}
        else{
            boolean cut=false;
            if(depth>=gate&&(depth-gate)%period==0){
                tests++;cut=h+bound(g,p,d,0,false,-1)<=best||
                    (n%2!=0&&h+bound(g,p,d,1,false,-1)<=best);
            }
            if(cut)cuts++;
            else{
                for(int a=1;a<=3;a++){g[p]=EMPTY_FIRST?a:(a==3?1:a+1);dfs(p,d,h,depth+1);}
                g[p]=0;
            }
        }
        while(h>mark)g[f.undo[--h]]^=1;
    }
    void run(int gate,int period,int seconds,int incumbent){
        if(gate<0||period<1||seconds<0||incumbent<0||incumbent>1000000)throw new IllegalArgumentException();
        for(int q:f.cells)f.grid[q]=0;
        this.gate=gate;this.period=period;best=incumbent;nodes=leaves=cuts=tests=0;
        long t=System.nanoTime();deadline=seconds==0?Long.MAX_VALUE:t+1000000000L*seconds;
        boolean done=false;
        try{
            for(int s=0;s<(n+1)/2;s++)dfs(f.cells[s],0,0,0);
            done=true;
        }catch(Flow.Stop timeout){}
        double sec=(System.nanoTime()-t)*1e-9;
        System.out.printf(Locale.ROOT,"n=%d gate=%d stride=%d initial=%d done=%b best=%d nodes=%d cuts=%d leaves=%d tests=%d sec=%.6f Mnodes/s=%.3f%n",
            n,gate,period,incumbent,done,best,nodes,cuts,leaves,tests,sec,nodes/1e6/sec);
        if(incumbent>0)System.out.printf("target=%d proved=%b%n",incumbent,done&&best==incumbent);
        if(done&&(nodes!=3*(nodes-leaves-cuts)+(n+1)/2||best<f.witness[n]))throw new AssertionError();
    }
    public static void main(String[] args){
        Thread.currentThread().setPriority(Thread.MIN_PRIORITY);
        long t=System.nanoTime();
        Gale b=new Gale(Integer.parseInt(args[0]));
        System.out.printf("emptyFirst=%b direct=%d%n",EMPTY_FIRST,b.tab.direct);
        System.out.printf("n=%d h=%d w=%d setup=%.4f full=%d largestScore=%d%n",b.n,b.tab.h,b.tab.w,(System.nanoTime()-t)*1e-9,b.tab.full,b.tab.maximum-BASE);
        for(int i=0;i<(b.n+1)/2;i++){
            int p=b.f.cells[i];
            System.out.printf("entry=%d coarse=%d precise=%d reflected=%d%n",i,b.bound(b.f.grid,p,0),
                b.bound(b.f.grid,p,0,0,true,-1),b.bound(b.f.grid,p,0,1,true,-1));
        }
        for(int i=1;i<args.length;i++){
            String[] a=args[i].split(",");
            b.run(Integer.parseInt(a[0]),Integer.parseInt(a[1]),Integer.parseInt(a[2]),Integer.parseInt(a[3]));
        }
    }
}








