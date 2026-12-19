import java.nio.file.*;
import java.util.*;

class Witness {
    public static void main(String[] args)throws Exception{
        for(int n=5;n<=7;n++){
            List<String> lines=Files.readAllLines(Path.of("board"+n+".txt"));
            int col=lines.get(0).indexOf('V');
            String[] rows=lines.subList(1,n+1).toArray(String[]::new);
            int h=LaserSearch.refSim(rows,col);
            if(h!=new Flow(n).witness[n])throw new AssertionError();
            System.out.printf("LaserSearch.refSim n=%d entry=%d hits=%d%n",n,col,h);
        }
    }
}
