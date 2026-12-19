import java.io.*;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.LongAdder;

/** 7x7 search. See CYCLE_RESET.md for the detector, commands and TSV formats. */
public final class CycleResetSearch {
    static final int N=7, S=9;
    static final int[] POS=RectResetSearch.POS, STEP=RectResetSearch.STEP, CELL=RectResetSearch.CELL;
    static final int[][] MAP = new int[8][49];
    static final int[] ENDPOINTS = new int[49];
    static final Path POOL = RectResetSearch.POOL, RESULTS=Path.of("results"),
        BEST=RESULTS.resolve("cycle_reset_best_7x7.txt"),
        FOUND=RESULTS.resolve("cycle_reset_discoveries_7x7.tsv");
    static {
        for(int c=0;c<49;c++){
            ENDPOINTS[c]=(1<<(c/7)) | (128<<(c%7));
            for(int d=0;d<8;d++){
                int r=c/7, k=c%7;
                if((d&4)!=0){int t=r;r=k;k=t;}
                MAP[d][c]=((d&2)!=0?6-r:r)*7+((d&1)!=0?6-k:k);
            }
        }
    }
    static int cycle(long mask){
        int n=Long.bitCount(mask);
        if(n!=4 && n!=6) return 0;
        int parity=0, used=0;
        for(long m=mask;m!=0;m&=m-1){
            int e=ENDPOINTS[Long.numberOfTrailingZeros(m)];
            used|=e;
            parity^=e;
        }
        // n incident vertices of positive even degree and 2n endpoints => all degree 2.
        // Disjoint cycles would need >= 8 edges in this simple bipartite graph.
        return parity==0 && Integer.bitCount(used)==n ? n : 0;
    }

    static final class Event {
        int i,j,len,type;
        long mask;
        // Longest chain starting here with type set exactly 1=C4, 2=C6, 3=both.
        final int[] depth=new int[4], next=new int[4], sub=new int[4];
        void init(int a,int b,int l,int t,long m,Event[] events,int count){
            i=a;j=b;len=l;type=t;mask=m;
            Arrays.fill(depth,0);
            int bit=t==4?1:2;
            depth[bit]=1;
            next[bit]=-1;
            // Strict interior start ensures identical incoming direction in both
            // copies. The inner bridge AND replay must fit inside the first copy.
            for(int k=0;k<count;k++){
                Event e=events[k];
                if(e.i<=a || e.j+e.len>a+l) continue;
                for(int s=1;s<=3;s++) if(e.depth[s]>0 && e.depth[s]+1>depth[bit|s]){
                    depth[bit|s]=e.depth[s]+1;
                    next[bit|s]=k;
                    sub[bit|s]=s;
                }
            }
        }
        String desc(){
            return "C"+type+"("+(i+1)+","+(j+1)+",L="+len+",B="+(j-i-len)+",0x"+Long.toHexString(mask)+")";
        }
    }

    static final class Trace {
        int[] cells=new int[512], dir=new int[512], link=new int[512], head=new int[196];
        long[] before=new long[512];
        Event[] events=new Event[64];
        int hits,count,l4,l6,depth,mixed,root,state,mixRoot,outer,outerRoot;
        long m4,m6,visited;
        boolean asymmetric;

        void scan(byte[] g,int col){
            hits=count=l4=l6=depth=mixed=outer=0;
            m4=m6=visited=0;
            Arrays.fill(head,-1);
            long flips=0;
            int d=0;
            for(int p=S+1+col;g[p]!=1;p+=STEP[d]){
                int c=CELL[p];
                long bit=1L<<c;
                visited|=bit;
                if(g[p]==0) continue;
                if(hits==cells.length){
                    cells=Arrays.copyOf(cells,2*hits);
                    dir=Arrays.copyOf(dir,2*hits);
                    before=Arrays.copyOf(before,2*hits);
                    link=Arrays.copyOf(link,2*hits);
                }
                cells[hits]=c;dir[hits]=d;before[hits++]=flips;
                d^=g[p]^(int)((flips>>>c)&1);
                flips^=bit;
            }
            asymmetric=asym(g);
            for(int j=0;j<hits;j++){
                int key=4*cells[j]+dir[j];
                link[j]=head[key]; head[key]=j;
                for(int i=head[key^1];i>=0;i=link[i]){
                    long mask=before[i]^before[j];
                    if((mask&(1L<<cells[i]))==0) continue;
                    int t=cycle(mask);
                    if(t==0) continue;
                    int len=1, limit=Math.min(j-i,hits-j);
                    while(len<limit && cells[i+len]==cells[j+len]) len++;
                    if(len<2) continue;
                    if(count==events.length) events=Arrays.copyOf(events,2*count);
                    if(events[count]==null) events[count]=new Event();
                    Event e=events[count];
                    e.init(i,j,len,t,mask,events,count);
                    if(t==4 && len>l4){ l4=len;m4=mask; }
                    if(t==6 && len>l6){ l6=len;m6=mask; }
                    for(int s=1;s<=3;s++) if(e.depth[s]>depth ||
                            (e.depth[s]==depth && len>events[root].len)){
                        root=count;state=s;depth=e.depth[s];
                    }
                    if(e.depth[3]>mixed || (mixed>0 && e.depth[3]==mixed && len>events[mixRoot].len)){
                        mixed=e.depth[3];mixRoot=count;
                    }
                    if(t==6 && e.depth[3]>0 && len>outer){ outer=len;outerRoot=count; }
                    count++;
                }
            }
        }
        boolean asym(byte[] g){
            for(int d=0;d<8;d++){
                int[] map=MAP[d];
                int k=0;
                while(k<hits && map[cells[k]]==cells[hits-1-k]) k++;
                if(k==hits) return false;
                if(d==0) continue;
                int flip=(d&1)^((d>>>1)&1);
                k=0;
                while(k<49){
                    int v=g[POS[k]];
                    if((v==0?0:v^flip)!=g[POS[map[k]]]) break;
                    k++;
                }
                if(k==49) return false;
            }
            return true;
        }
        // Canonical mirror-hit sequence, independent of unused mirrors, D4 and reversal.
        String family(){
            char[] best=new char[hits];
            Arrays.fill(best,Character.MAX_VALUE);
            for(int[] map:MAP) for(int rev=0;rev<2;rev++){
                for(int i=0;i<hits;i++){
                    int c=map[cells[rev==0?i:hits-1-i]];
                    if(c>best[i]) break;
                    if(c==best[i]) continue;
                    for(int k=i;k<hits;k++) best[k]=(char)map[cells[rev==0?k:hits-1-k]];
                    break;
                }
            }
            return new String(best);
        }
        String chain(int k,int s){
            if(depth==0) return "-";
            StringJoiner out=new StringJoiner(" > ");
            while(k>=0){
                Event e=events[k];
                out.add(e.desc());
                k=e.next[s];s=e.sub[s];
            }
            return out.toString();
        }
        String summary(){
            return "hits="+hits+" asymmetric="+asymmetric+" L4="+l4+" L6="+l6+" depth="+depth+
                " mixed="+mixed+" deepest="+chain(root,state)+" mixedChain="+(mixed==0?"-":chain(mixRoot,3))+
                " outer6="+(outer==0?"-":chain(outerRoot,3));
        }
        double value(int mode){
            double base=hits+(asymmetric?10:0);
            return switch(mode){
                case 0 -> base+.035*(l4+l6)+depth;
                case 1 -> base+.12*l4+.70*l6+.25*outer+9*depth+13*mixed;
                case 2 -> base+.43*l4+.23*l6+6*depth+9*mixed;
                default -> base+.07*l4+.27*l6+14*depth+24*mixed;
            };
        }
    }

    record Seed(byte[] board,int col,int hits,int l4,int l6,int depth,int mixed,boolean asym){}
    record Result(RectResetSearch.Board board,int hits,String info,String source){}
    final Map<RectResetSearch.Board,Integer> pool=new LinkedHashMap<>(), fresh=new LinkedHashMap<>();
    final Map<String,Result> records=new LinkedHashMap<>();
    final Set<String> families=new HashSet<>();
    final List<Seed> seeds=new ArrayList<>();
    final LongAdder total=new LongAdder();
    volatile int best=-1,bestAsym=-1,bestMixed=-1,bestSix=-1;
    int bestOuter=-1,newOuter=-1,longest=0,newLongest=0;
    int newBest=-1,newMixed=-1,newSix=-1;
    static RectResetSearch.Board board(byte[] g,int col){
        return new RectResetSearch.Board(col,String.join("",LaserSearch.toStrings(g,N)));
    }
    void record(String name, Result r){
        Result old=records.get(name);
        if(old==null || old.hits<r.hits){
            RectResetSearch.verify(r.board.padded(),r.board.col(),r.hits);
            records.put(name,r);
        }
    }
    synchronized void consider(byte[] g,int col,Trace t,boolean initial,String source){
        int h=t.hits;
        boolean top=h>best, a=t.asymmetric && h>bestAsym;
        boolean six=t.asymmetric && t.l6>0 && h>bestSix;
        boolean mix=t.asymmetric && t.mixed>0 && h>bestMixed;
        boolean outer=t.asymmetric && t.outer>0 && (h>bestOuter || t.outer>longest);
        boolean eligible=t.asymmetric && (h>=360 || (t.l6>0 && h>=325) || (t.mixed>0 && h>=280));
        boolean probe=!initial && t.asymmetric && (h>newBest || (t.outer>0 && (h>newOuter || t.outer>newLongest)) || (t.mixed>0 && h>newMixed) || (t.l6>0 && h>newSix));
        if(!top && !a && !mix && !six && !eligible && !probe && !outer) return;
        boolean novel=false;
        if(!initial && ((eligible || probe || outer || top || a || mix || six) && families.add(t.family()))) novel=true;
        if(!top && !a && !six && !mix && !outer && !novel) return;
        var b=board(g,col);
        RectResetSearch.verify(g,col,h);
        Result r=new Result(b,h,t.summary(),source);
        if(top){ best=h;record("overall",r); }
        if(a){ bestAsym=h;record("asymmetric",r); }
        if(six){ bestSix=h;record("asymmetric-C6",r); }
        if(mix){ bestMixed=h;record("asymmetric-mixed",r); }
        if(outer){
            if(h>bestOuter){bestOuter=h;record("asymmetric-outer-C6",r);}
            if(t.outer>longest){longest=t.outer;records.put("longest-outer-C6",r);}
        }
        if(novel && t.asymmetric){
            if(t.outer>0 && h>newOuter){newOuter=h;record("new-asymmetric-outer-C6",r);}
            if(t.outer>newLongest){newLongest=t.outer;records.put("new-longest-outer-C6",r);}
            if(h>newBest){ newBest=h;record("new-asymmetric",r); }
            if(t.l6>0 && h>newSix){newSix=h;record("new-asymmetric-C6",r);}
            if(t.mixed>0 && h>newMixed){newMixed=h;record("new-asymmetric-mixed",r);}
        }
        if(!initial && (top || a || mix || six || outer || (novel && eligible))){
            fresh.put(b,h);
            if(top || a || mix || six) System.out.println("record "+source+" "+r.info+" refSim=OK");
        }
    }
    void initialize() throws IOException {
        Files.createDirectories(RESULTS);
        pool.putAll(RectResetSearch.read(POOL));
        pool.putAll(RectResetSearch.read(FOUND));
        Trace t=new Trace();
        for(var row:pool.entrySet()){
            var b=row.getKey(); byte[] g=b.padded();
            t.scan(g,b.col());
            if(t.hits!=row.getValue()) throw new IOException("Pool score mismatch "+b);
            // All baseline families must be present even below the retention threshold.
            families.add(t.family());
            consider(g,b.col(),t,true,"baseline");
            seeds.add(new Seed(g,b.col(),t.hits,t.l4,t.l6,t.depth,t.mixed,t.asymmetric));
        }
        if(seeds.isEmpty()) throw new IOException("Empty pool");
        List<Seed> ranked=new ArrayList<>(seeds);
        seeds.clear();
        for(int m=0;m<4;m++){
            int mode=m;
            ranked.sort(Comparator.comparingInt((Seed s)->s.hits+(s.asym?12:0)+switch(mode){
                case 0->0; case 1->2*s.l6; case 2->s.l4; default->35*s.mixed+10*s.depth;
            }).reversed());
            Set<String> seen=new HashSet<>();
            for(Seed s:ranked){
                t.scan(s.board,s.col);
                if(seen.add(t.family())) seeds.add(s);
                if(seen.size()>=128) break;
            }
        }
        System.out.printf("baseline boards=%d families=%d high=%d asym=%d asymC6=%d asymMixed=%d%n",
            pool.size(),families.size(),best,bestAsym,bestSix,bestMixed);
    }

    static void replace(Path path,String contents) throws IOException {
        Path tmp=Files.createTempFile(path.getParent(),"cycle_",".tmp");
        try{
            Files.writeString(tmp,contents);
            try{Files.move(tmp,path,StandardCopyOption.REPLACE_EXISTING,StandardCopyOption.ATOMIC_MOVE);}
            catch(AtomicMoveNotSupportedException ex){Files.move(tmp,path,StandardCopyOption.REPLACE_EXISTING);}
        } finally { Files.deleteIfExists(tmp); }
    }
    synchronized void save(boolean merge,String run) throws IOException {
        StringBuilder text=new StringBuilder();
        for(var entry:records.entrySet()){
            Result r=entry.getValue();
            text.append("n=7\nhits=").append(r.hits).append("\ncol=").append(r.board.col())
                .append("\ncategory=").append(entry.getKey()).append("\nsource=").append(r.source)
                .append("\n").append(r.info).append(" refSim=OK\n\n")
                .append(LaserSearch.formatBoard(r.board.padded(),7,r.board.col())).append('\n');
        }
        replace(RESULTS.resolve("cycle_reset_"+run+"_7x7.txt"),text.toString());
        // The first run's independent discovery report is retained across neural batches.
        if(run.equals("java") || !Files.exists(BEST) || records.values().stream().anyMatch(r->!r.source.equals("baseline") && r.hits==best))
            replace(BEST,text.toString());
        System.out.printf("evals=%d retained=%d best=%d asym=%d asymC6=%d mixed=%d new=%d newC6=%d newMixed=%d newOuter=%d newLongest=%d%n",
            total.sum(),fresh.size(),best,bestAsym,bestSix,bestMixed,newBest,newSix,newMixed,newOuter,newLongest);
        if(!merge) return;
        var journal=RectResetSearch.read(FOUND);
        for(var e:records.entrySet()) if(e.getKey().startsWith("new-")) fresh.put(e.getValue().board,e.getValue().hits);
        journal.putAll(fresh);
        replace(FOUND,sorted(journal));
        var current=RectResetSearch.read(POOL);
        int before=current.size();
        for(var row:journal.entrySet()){
            var b=row.getKey();
            RectResetSearch.verify(b.padded(),b.col(),row.getValue());
            current.put(b,row.getValue());
        }
        replace(POOL,sorted(current));
        if(!RectResetSearch.read(POOL).equals(current)) throw new IOException("Pool changed during merge");
        System.out.println("verified pool additions="+(current.size()-before));
    }
    static String sorted(Map<RectResetSearch.Board,Integer> rows){
        StringBuilder out=new StringBuilder();
        rows.entrySet().stream().sorted(Map.Entry.<RectResetSearch.Board,Integer>comparingByValue().reversed())
            .forEach(e->out.append(e.getKey().line(e.getValue())));
        return out.toString();
    }

    // Perturb an intermediate state, then unflip each mirror BEFORE reflecting
    // backwards to reconstruct the actual entry. Discard closed interior orbits.
    static int rewind(byte[] g,byte[] buf,Trace t,int k,long edited){
        long flip=t.before[k]&~edited;
        for(;flip!=0;flip&=flip-1) g[POS[Long.numberOfTrailingZeros(flip)]]^=1;
        int d=t.dir[k]^1,p=POS[t.cells[k]]+STEP[d];
        for(int steps=0;g[p]!=1;p+=STEP[d]){
            if(++steps>4096) return -1;
            if(g[p]!=0) d^=(g[p]^=1);
        }
        if(d==1) return p-1;
        int trans=d==0?3:d==2?6:5;
        for(int i=0;i<49;i++){
            byte v=g[POS[i]];
            buf[POS[MAP[trans][i]]]=(byte)(v==0?0:v^(d==0?0:1));
        }
        System.arraycopy(buf,0,g,0,g.length);
        return MAP[trans][CELL[p-STEP[d]]]%7;
    }

    static final class Worker {
        final SplittableRandom rng;
        final byte[] work=LaserSearch.makePaddedBoard(7), buf=LaserSearch.makePaddedBoard(7);
        byte[] parent=LaserSearch.makePaddedBoard(7),trial=parent.clone();
        Trace a=new Trace(),b=new Trace();
        Worker(long seed){rng=new SplittableRandom(seed);}
        Result walk(CycleResetSearch search,Seed seed,int steps,int mode,boolean guided,long end){
            System.arraycopy(seed.board,0,parent,0,parent.length);
            int col=seed.col;
            a.scan(parent,col);
            int high=a.hits, winCol=col;
            byte[] win=guided?parent.clone():null;
            if(guided) search.consider(parent,col,a,false,"raw");
            int evals=guided?1:0;
            for(int k=0;k<steps;k++){
                if((k&127)==0 && System.nanoTime()>=end) break;
                System.arraycopy(parent,0,trial,0,parent.length);
                int entry=col;
                boolean pivot=a.hits>0 && rng.nextInt(100)<35;
                int edits=rng.nextInt(10)<6?1:2+rng.nextInt(4);
                long avail=a.visited,edited=0;
                for(int m=0;m<edits && avail!=0;m++){
                    long target=avail&(a.m4|a.m6);
                    if(target==0 || rng.nextInt(5)!=0) target=avail;
                    int c=RectResetSearch.pick(target,rng);
                    int p=POS[c]; long bit=1L<<c;
                    edited|=bit;avail^=bit;
                    byte old=trial[p];
                    trial[p]=(byte)(old==0?2+rng.nextInt(2):rng.nextBoolean()?0:old^1);
                }
                if(pivot){
                    entry=rewind(trial,buf,a,rng.nextInt(a.hits),edited);
                    if(entry<0) continue;
                }else if(rng.nextInt(90)==0) entry=rng.nextInt(7);
                int h=LaserSearch.fastSim(trial,work,7,S+1+entry,0,STEP);
                evals++;
                double temp=1.0+((mode==0?24:34)*(1.0-(double)(k%1024)/1024));
                double slack=-temp*Math.log(1.0-rng.nextDouble());
                // Cheap screening for drastic losses. Always analyze family candidates.
                if(h<Math.min(280,search.bestAsym) && h+slack+24<a.hits && h<=high) continue;
                b.scan(trial,entry);
                if(h!=b.hits) throw new AssertionError("Fast simulation mismatch");
                if(h>=280 || h>search.bestAsym) search.consider(trial,entry,b,false,guided?"neural-walk":"java");
                if(h>high){
                    high=h;
                    if(guided){winCol=entry;System.arraycopy(trial,0,win,0,trial.length);}
                }
                if(b.value(mode)+slack>=a.value(mode)){
                    byte[] tmp=parent;parent=trial;trial=tmp;
                    Trace tr=a;a=b;b=tr;col=entry;
                }
            }
            search.total.add(evals);
            if(!guided) return null;
            RectResetSearch.verify(win,winCol,high);
            return new Result(board(win,winCol),high,"","neural");
        }
    }
    static void labels(Path in,Path out) throws IOException {
        Trace t=new Trace();
        try(BufferedWriter w=Files.newBufferedWriter(out)){
            for(var row:RectResetSearch.read(in).entrySet()){
                var b=row.getKey();byte[] g=b.padded();
                t.scan(g,b.col());
                RectResetSearch.verify(g,b.col(),t.hits);
                if(t.hits!=row.getValue()) throw new IOException("Invalid hits "+b);
                w.write(t.hits+"\t"+b.col()+"\t"+b.flat()+"\t"+t.m4+"\t"+t.m6+"\t"+t.l4+
                    "\t"+t.l6+"\t"+t.depth+"\t"+t.mixed+"\t"+(t.asymmetric?1:0)+"\t"+t.summary()+"\n");
            }
        }
    }
    void run(int amount,int workers,long seed,Path input,Path output) throws Exception {
        if(workers<1 || workers>6 || amount<=0) throw new IllegalArgumentException("positive budget, 1..6 workers");
        initialize();
        boolean guided=input!=null;
        List<Seed> starts=new ArrayList<>();
        if(guided){
            for(String line:Files.readAllLines(input)){
                String[] f=line.split("\t");
                var b=new RectResetSearch.Board(Integer.parseInt(f[0]),f[1]);
                byte[] g=b.padded();
                int h=LaserSearch.refSim(LaserSearch.toStrings(g,7),b.col());
                starts.add(new Seed(g,b.col(),h,0,0,0,0,false));
            }
        }
        String[] rows=new String[starts.size()];
        long start=System.nanoTime(),end=guided?Long.MAX_VALUE:start+amount*1_000_000_000L;
        ExecutorService exec=Executors.newFixedThreadPool(workers);
        List<Future<?>> tasks=new ArrayList<>();
        for(int i=0;i<workers;i++){
            int id=i;
            tasks.add(exec.submit(()->{
                Thread.currentThread().setPriority(Thread.MIN_PRIORITY);
                Worker w=new Worker(seed+id);
                if(guided){
                    for(int k=id;k<starts.size();k+=workers){
                        Seed s=starts.get(k);
                        Result r=w.walk(this,s,amount,w.rng.nextInt(4),true,end);
                        rows[k]=s.hits+"\t"+r.board.line(r.hits);
                    }
                }else while(System.nanoTime()<end){
                    Seed s=seeds.get(w.rng.nextInt(seeds.size()));
                    w.walk(this,s,1024,w.rng.nextInt(4),false,end);
                }
            }));
        }
        exec.shutdown();
        while(!exec.awaitTermination(15,TimeUnit.SECONDS)) save(false,guided?"neural":"java");
        for(var f:tasks) f.get();
        System.out.printf(Locale.ROOT,"seconds=%.3f workers=%d seed=%d%n",(System.nanoTime()-start)/1e9,workers,seed);
        if(guided) Files.writeString(output,String.join("",rows));
        save(true,guided?"neural":"java");
    }
    // Rebuild one report for a series of runs, comparing against a frozen start pool.
    static void report(Path baseline) throws IOException {
        CycleResetSearch audit=new CycleResetSearch();
        Trace t=new Trace();
        var start=RectResetSearch.read(baseline);
        var current=RectResetSearch.read(POOL);
        var journal=RectResetSearch.read(FOUND);
        if(!current.entrySet().containsAll(start.entrySet()) || !current.entrySet().containsAll(journal.entrySet()))
            throw new IOException("Missing pool rows");
        int mixed=0, outer=0, deepest=0, added=0, bestDeep=0;
        for(int phase=0;phase<2;phase++){
            for(var row:(phase==0?start:journal).entrySet()){
                var b=row.getKey();
                byte[] g=b.padded();
                t.scan(g,b.col());
                RectResetSearch.verify(g,b.col(),row.getValue());
                if(t.hits!=row.getValue()) throw new IOException("Trace mismatch");
                if(phase==0) audit.families.add(t.family());
                else if(audit.families.contains(t.family())) continue;
                audit.consider(g,b.col(),t,phase==0,phase==0?"baseline":"discovery");
                if(phase==0) continue;
                audit.families.add(t.family());
                added++;
                if(!t.asymmetric) continue;
                if(t.mixed>0) mixed++;
                if(t.outer>0) outer++;
                if(t.mixed>deepest || (t.mixed==deepest && t.mixed>0 && t.hits>bestDeep)){
                    deepest=t.mixed; bestDeep=t.hits;
                    audit.records.put("new-deepest-mixed",new Result(b,t.hits,t.summary(),"discovery"));
                }
            }
        }
        System.out.printf("start=%d final=%d journal=%d newFamilies=%d asymMixed=%d outerC6=%d deepest=%d bestDeep=%d%n",
            start.size(),current.size(),journal.size(),added,mixed,outer,deepest,bestDeep);
        audit.save(false,"combined");
        replace(BEST,Files.readString(RESULTS.resolve("cycle_reset_combined_7x7.txt")));
    }
    public static void main(String[] args) throws Exception {
        if(args.length==2 && args[0].equals("--report")) {report(Path.of(args[1]));return;}
        if(args.length==3 && args[0].equals("--labels")) labels(Path.of(args[1]),Path.of(args[2]));
        else if(args.length==6 && args[0].equals("--boost"))
            new CycleResetSearch().run(Integer.parseInt(args[3]),Integer.parseInt(args[4]),Long.parseLong(args[5]),
                Path.of(args[1]),Path.of(args[2]));
        else new CycleResetSearch().run(args.length>0?Integer.parseInt(args[0]):180,
            args.length>1?Integer.parseInt(args[1]):4,args.length>2?Long.parseLong(args[2]):6472,null,null);
    }
}

