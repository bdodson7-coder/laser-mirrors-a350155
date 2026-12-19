import java.util.*;

/** Match the first seam departure to the next tile's first arrival. */
class Link extends Hollow {
    Link(Table a,Table b){super(7,a,b);}
    Link(int n){super(n,new Table(n,0,false,true),n%2==0?null:new Table(n,0,true,true));}
    static int freeMax(int v){return Math.max(v&65535,v>>>16)-BASE;}
    static int pair(long a,long b,int h){
        int best=-10000;
        for(int i=0;i<h;i++,a>>>=9,b>>>=9){
            int x=(int)a&511,y=(int)b&511;
            if(x!=0&&y!=0)best=Math.max(best,x+y-16);
        }
        return best;
    }
    int cap(int[] g,int p,int d,int r){
        Table t=use(g)?empty.tab:tab;
        int old=super.fast(p,d,r,t);
        int shortPath=2*t.direct+(center>=0?1:0);
        if(p==center||old<=shortPath)return old;
        int l=p+r*z,j=index[l],h=t.h,s=9*h;
        long out=t.send[t.slot(code[j],local[4*l+d])];
        int right=4*r+((j+1)&3),left=4*r+((j+3)&3),opp=j^2;
        int a=freeMax(t.free[code[right]]),b=freeMax(t.free[code[left]]),c=freeMax(t.free[code[opp]]);
        long u=t.receive[code[right]],v=t.receive[code[left]];
        int best=Math.max(pair(out,u>>>s,h)+b+c,pair(out>>>s,v,h)+a+c);
        if(center>=0){
            int x=(int)(out>>>(2*s));
            if(x!=0){
                int dir=r==0?j:(-j&3);
                int value=g[center];
                for(int k=value==0?1:value;k<=(value==0?3:value);k++){
                    int dest=index[center+f.step[dir^f.shifts[k]]+r*z];
                    int y=(int)(t.receive[code[dest]]>>>(2*s));
                    if(y!=0)best=Math.max(best,x+y-16+a+b+c-(dest==right?a:dest==left?b:c));
                }
            }
        }
        return Math.min(old,Math.max(shortPath,best/t.scale));
    }
    int fast(int p,int d,int r){return cap(f.grid,p,d,r);}
    int bound(int[] g,int p,int d,int r,boolean precise,int exit){
        if(g[p]<0)return 0;
        for(int j=4*r;j<4*r+4;j++)code[j]=encode(j,g);
        return cap(g,p,d,r);
    }
    public static void main(String[] args){
        Thread.currentThread().setPriority(Thread.MIN_PRIORITY);
        long start=System.nanoTime();
        Link b=new Link(Integer.parseInt(args[0]));
        System.out.printf("setup=%.4f%n",(System.nanoTime()-start)*1e-9);
        for(int i=1;i<args.length;i++){
            String[] a=args[i].split(",");
            Arrays.fill(b.code,0);
            b.run(0,1,Integer.parseInt(a[0]),Integer.parseInt(a[1]));
        }
    }
}
