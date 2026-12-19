/** Run with java CycleResetTest after compiling CycleResetSearch. */
public final class CycleResetTest {
    static void check(boolean ok){ if(!ok) throw new AssertionError(); }
    static long mask(int... cells){
        long m=0;
        for(int i:cells) m|=1L<<i;
        return m;
    }
    public static void main(String[] args){
        check(CycleResetSearch.cycle(mask(0,6,42,48))==4);
        check(CycleResetSearch.cycle(mask(0,1,8,9,14,16))==6);
        check(CycleResetSearch.cycle(mask(0,1,8,9,14,15))==0);
        check(CycleResetSearch.cycle(mask(0,1,7,8,14,15))==0);
        check(CycleResetSearch.cycle(mask(0,1,7,8,16,17,23,24))==0);
        check(CycleResetSearch.cycle(0)==0);
        CycleResetSearch.Event[] e=new CycleResetSearch.Event[3];
        for(int k=0;k<3;k++) e[k]=new CycleResetSearch.Event();
        e[0].init(2,6,2,4,0,e,0);
        e[1].init(1,10,7,6,0,e,1);
        e[2].init(0,24,17,4,0,e,2);
        check(e[2].depth[3]==3);
        e[1].init(1,10,6,6,0,e,1);
        check(e[1].depth[3]==0); // inner replay sticks out by one
        e[1].init(2,10,6,6,0,e,1);
        check(e[1].depth[3]==0); // shared first arrival
        var trace=new CycleResetSearch.Trace();
        trace.scan(LaserSearch.makePaddedBoard(7),3);
        check(trace.depth==0 && trace.hits==0);
        System.out.println("Cycle masks, containment and empty-board checks passed.");
    }
}
