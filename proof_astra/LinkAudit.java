class LinkAudit extends HollowAudit {
    final Link link;
    long tightened;
    LinkAudit(int n){super(n,false);link=new Link(n);}
    void checkFrame(int p,int d,int r,int m,int u,int need){
        packed(g,p,d,r,need);
        packed(b.f.grid,p,d,r,need);
    }
    void packed(int[] state,int p,int d,int r,int floor){
        // Called by the inherited independent coordinate replay.
        int cap=link.bound(state,p,d,r,false,-1);
        if(cap<floor)throw new AssertionError("link n="+n+" cap="+cap+" need="+floor);
        int old=link.use(state)?link.empty.bound(state,p,d,r,false,-1):b.bound(state,p,d,r,false,-1);
        if(cap<old)tightened++;
    }
    public static void main(String[] args)throws Exception{
        for(int n=3;n<=7;n++){
            LinkAudit a=new LinkAudit(n);
            a.run();
            System.out.println("link tightened="+a.tightened);
        }
    }
}
