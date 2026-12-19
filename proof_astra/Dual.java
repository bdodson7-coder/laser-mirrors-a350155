class Dual extends Gale {
    final Table plus,minus;
    final int[] word=new int[4];
    int correction;
    static final int skew=2;
    Dual(int n){this(n,new Table(n),new Table(n,skew),new Table(n,-skew));}
    Dual(int n,Table base,Table plus,Table minus){super(n,base);this.plus=plus;this.minus=minus;}
    int one(int p,int d,int r,int mode,int exit){
        int l=p+r*z;
        for(int a=0;a<4;a++){
            Table u=mode==0?tab:((a&1)==0)==(mode==1)?plus:minus;
            v[a]=p!=center && index[l]==4*r+a?u.exact(word[a],local[l*4+d]):u.free[word[a]];
        }
        return sum(p,d,r,mode,exit);
    }
    int sum(int p,int d,int r,int mode,int exit){
        // t=0 and t=2 touch the vertical center ports in either tiling.
        correction=p!=center?0:mode==0?1:(((d&1)==0)==(mode==1)?2:0);
        int best=p==center?-1:tab.direct;
        for(int a=0;a<4;a++){
            if(exit>=0&&a!=(index[exit+r*z]&3))continue;
            int x=v[a]>>>16,y=v[(a+1)&3]&65535,b=v[(a+2)&3]&65535,c=v[(a+3)&3]&65535;
            if(x==0||y==0||b==0||c==0)continue;
            best=Math.max(best,(x+y+b+c-4*BASE+correction)/tab.scale);
        }
        return best;
    }
    int bound(int[] g,int p,int d,int r,boolean precise,int exit){
        if(g[p]<0)return 0;
        for(int a=0;a<4;a++)word[a]=encode(4*r+a,g);
        int u=one(p,d,r,0,exit);
        return Math.min(u,Math.min(one(p,d,r,1,exit),one(p,d,r,2,exit)));
    }
    public static void main(String[] args){Dual b=new Dual(Integer.parseInt(args[0]));
        for(int i=1;i<args.length;i++){
            String[] a=args[i].split(",");
            b.run(Integer.parseInt(a[0]),Integer.parseInt(a[1]),Integer.parseInt(a[2]),Integer.parseInt(a[3]));
        }
    }
}


