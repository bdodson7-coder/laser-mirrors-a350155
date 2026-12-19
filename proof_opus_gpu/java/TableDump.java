import java.io.*;
import java.nio.*;
import java.nio.channels.FileChannel;
import java.nio.file.*;
import java.util.*;

/**
 * Dumps Astra's Round 3 (Gale/Bolt/Hollow) rectangle tables and tile geometry
 * so the GPU kernel uses bit-identical bound tables.
 *
 * Uses proof_astra's own Gale.Table builder (compiled read-only into ../build/astra).
 * Output (little-endian int32): free_P.bin any_P.bin [free_H.bin any_H.bin for odd n] geo.txt
 */
class TableDump {
    static void dump(int[] a, Path out) throws IOException {
        try (FileChannel ch = FileChannel.open(out, StandardOpenOption.CREATE,
                StandardOpenOption.TRUNCATE_EXISTING, StandardOpenOption.WRITE)) {
            ByteBuffer buf = ByteBuffer.allocateDirect(1 << 24).order(ByteOrder.LITTLE_ENDIAN);
            for (int i = 0; i < a.length; ) {
                buf.clear();
                while (i < a.length && buf.remaining() >= 4) buf.putInt(a[i++]);
                buf.flip();
                while (buf.hasRemaining()) ch.write(buf);
            }
        }
    }
    public static void main(String[] args) throws Exception {
        int n = Integer.parseInt(args[0]);
        Path dir = Paths.get(args[1]);
        Files.createDirectories(dir);
        long t0 = System.nanoTime();
        Gale.Table P = new Gale.Table(n);
        Gale g = new Gale(n, P);
        StringBuilder sb = new StringBuilder();
        Flow f = g.f;
        int N = n * n, z = g.z;
        int centerCell = -1;
        for (int i = 0; i < N; i++) if (f.cells[i] == g.center) centerCell = i;
        sb.append("n ").append(n).append('\n');
        sb.append("count ").append(P.count).append('\n');
        sb.append("states ").append(P.states).append('\n');
        sb.append("scale ").append(P.scale).append('\n');
        sb.append("directP ").append(P.direct).append('\n');
        sb.append("center ").append(centerCell).append('\n');
        // per cell: for r in {0,1}: tile j (0..7), bit index k within tile, mirror[j], local[4]
        for (int i = 0; i < N; i++) {
            int p = f.cells[i];
            sb.append("cell ").append(i);
            for (int r = 0; r < 2; r++) {
                if (p == g.center) { sb.append(" -1 -1 -1 -1 -1 -1 -1"); continue; }
                int l = p + r * z, j = g.index[l], k = -1;
                for (int q = 0; q < P.count; q++) if (g.coord[j * P.count + q] == p) k = q;
                if (k < 0 || j / 4 != r) throw new AssertionError("geometry");
                sb.append(' ').append(j).append(' ').append(k).append(' ').append(g.mirror[j]);
                for (int d = 0; d < 4; d++) sb.append(' ').append(g.local[4 * l + d]);
            }
            sb.append('\n');
        }
        dump(P.free, dir.resolve("free_P.bin"));
        dump(P.any, dir.resolve("any_P.bin"));
        long tp = System.nanoTime();
        if (n % 2 == 1) {
            P = null; g = null; System.gc();
            Gale.Table H = new Gale.Table(n, 0, true);
            sb.append("directH ").append(H.direct).append('\n');
            dump(H.free, dir.resolve("free_H.bin"));
            dump(H.any, dir.resolve("any_H.bin"));
        }
        Files.writeString(dir.resolve("geo.txt"), sb.toString());
        System.out.printf(Locale.ROOT, "n=%d dumped to %s in %.2f s (plain %.2f s)%n", n, dir,
                (System.nanoTime() - t0) * 1e-9, (tp - t0) * 1e-9);
    }
}
