import java.util.*;
/** Incremental packed rectangle states. Compare to Gale with -Dcheck=true. */
class Bolt extends Gale {
    static final boolean CHECK=Boolean.getBoolean("check");
    final int[] code=new int[8],bit=new int[2*z],back=new int[2*z];
    Bolt(int n){this(n,new Table(n));}
    Bolt(int n,Table t){
        super(n,t);
        for(int j=0;j<8;j++)for(int i=0;i<tab.count;i++){
            int q=coord[j*tab.count+i]+(j/4)*z;
            bit[q]=1<<(i*2);back[q]=bit[q]*(2+mirror[j]);
        }
    }
    void flip(int q){
        code[index[q]]^=bit[q];
        code[index[q+z]]^=bit[q+z];
    }
    void assign(int q){
        code[index[q]]^=back[q];
        code[index[q+z]]^=back[q+z];
    }
    // Active first. Every inactive tile has the option of doing nothing.
    int fast(int p,int d,int r){return fast(p,d,r,tab);}
    int fast(int p,int d,int r,Table tab){
        int l=p+r*z,j=p==center?4*r:index[l];
        int x=p==center?tab.free[code[j]]:tab.any[tab.slot(code[j],local[l*4+d])];
        int a=x&65535;
        if(a==0)return tab.direct;
        int y=tab.free[code[j^1]],u=tab.free[code[j^2]],v=tab.free[code[j^3]];
        int b=y&65535,c=u&65535,e=v&65535;
        if(((x|y|u|v)>>>16)==0)return p==center?-1:tab.direct;
        int gain=Math.max(Math.max((x>>>16)-a,(y>>>16)-b),Math.max((u>>>16)-c,(v>>>16)-e));
        int sum=a+b+c+e+gain-4*BASE+(p==center?1:0);
        return Math.max(p==center?-1:tab.direct,sum/tab.scale);
    }
    int packed(int p,int d,int r){
        int cap=fast(p,d,r);
        if(CHECK){
            for(int j=0;j<8;j++)if(code[j]!=encode(j,f.grid))throw new AssertionError("packing");
            if(cap!=bound(f.grid,p,d,r,false,-1))throw new AssertionError("cap");
        }
        return cap;
    }
    void dfs(int p,int d,int h,int depth){
        if((++nodes&16383)==0&&System.nanoTime()>=deadline)throw new Flow.Stop();
        int mark=h;
        int[] g=f.grid;
        while(g[p]>0){
            int a=g[p]; d^=f.shifts[a];
            if(a!=1){g[p]^=1;flip(p);f.undo[h++]=p;}
            p+=f.step[d];d^=2;
        }
        if(g[p]<0){leaves++;best=Math.max(best,h);}
        else{
            tests++;
            if(h+packed(p,d,0)<=best||(n%2!=0&&h+packed(p,d,1)<=best))cuts++;
            else{
                assign(p);g[p]=2;dfs(p,d,h,depth+1);
                flip(p);g[p]=3;dfs(p,d,h,depth+1);
                assign(p);g[p]=1;dfs(p,d,h,depth+1);
                flip(p);g[p]=0;
            }
        }
        while(h>mark){int q=f.undo[--h];g[q]^=1;flip(q);}
    }
    public static void main(String[] args){
        Thread.currentThread().setPriority(Thread.MIN_PRIORITY);
        long t=System.nanoTime();
        Bolt b=new Bolt(Integer.parseInt(args[0]));
        System.out.printf(Locale.ROOT,"n=%d check=%b setup=%.4f direct=%d largestScore=%d%n",b.n,CHECK,(System.nanoTime()-t)*1e-9,b.tab.direct,b.tab.maximum-BASE);
        for(int i=1;i<args.length;i++){
            String[] a=args[i].split(",");
            Arrays.fill(b.code,0);
            b.run(0,1,Integer.parseInt(a[0]),Integer.parseInt(a[1]));
        }
    }
}


