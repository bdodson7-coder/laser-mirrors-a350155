import java.util.Arrays;

/** Audit every attainable exit at every decision node, without pruning. */
public class Audit {
    final Flow f;
    final int[] rows, cols;
    long checks, decisions, ends;
    Audit(int n){
        f=new Flow(n);
        rows=new int[]{-1,0,1,0};
        cols=new int[]{0,1,0,-1};
    }
    // Score for each exit, indexed clockwise by side then increasing coordinate.
    int[] solve(int[] g,int x,int y,int dir){
        int hits=0,n=f.n;
        int[] answer=new int[4*n];
        Arrays.fill(answer,-1);
        while(x>=0 && x<n && y>=0 && y<n){
            int p=(x+1)*f.S+y+1,v=g[p];
            if(v==0){
                decisions++;
                for(int a=1;a<=3;a++){
                    int[] fresh=g.clone();fresh[p]=a;
                    int[] child=solve(fresh,x,y,dir);
                    for(int j=0;j<4*n;j++)answer[j]=Math.max(answer[j],child[j]);
                }
                System.arraycopy(g,0,f.grid,0,g.length);
                for(int j=0;j<4*n;j++) if(answer[j]>=0){
                    checks++;
                    int u=f.oneExit(p,dir^2,f.boundary[j]);
                    if(u<answer[j])throw new AssertionError(u+" < "+answer[j]);
                    answer[j]+=hits;
                }
                return answer;
            }
            if(v!=1){
                dir= v==2 ? 3-dir : dir^1;
                g[p]^=1;hits++;
            }
            x+=rows[dir];y+=cols[dir];
        }
        ends++;
        answer[n*dir+((dir&1)==0 ? y : x)]=hits;
        return answer;
    }
    void run(){
        int top=0;
        int[] root=f.grid.clone();
        for(int s=0;s<(f.n+1)/2;s++)
            for(int v:solve(root.clone(),0,s,2))top=Math.max(top,v);
        if(top!=f.witness[f.n])throw new AssertionError();
        System.out.printf("audit n=%d best=%d decisions=%d ends=%d feasibleExitChecks=%d%n",f.n,top,decisions,ends,checks);
    }
    public static void main(String[] args){
        Thread.currentThread().setPriority(Thread.MIN_PRIORITY);
        new Audit(3).run();new Audit(4).run();
    }
}
