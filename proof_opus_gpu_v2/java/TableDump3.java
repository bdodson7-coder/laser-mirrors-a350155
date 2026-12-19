import java.io.*;
import java.nio.*;
import java.nio.channels.FileChannel;
import java.nio.file.*;
import java.util.*;

/**
 * Dumps Round-3 rectangle tables built by PricedTable2 (Astra's Gale.Table with configurable entry/exit
 * seam charges and center split; separate specs for the plain and hollow tables) in the same format as
 * proof_opus_gpu/java/TableDump.java:
 *   free_P.bin any_P.bin [free_H.bin any_H.bin for odd n] geo.txt   (little-endian int32)
 * Geometry (geo.txt) comes from Astra's unmodified Gale class and is price-independent.
 *
 * usage: java TableDump3 N OUTDIR SPEC_P SPEC_H [check]
 *   SPEC = "x0,x1,x2" | "x0,x1,x2:y0,y1,y2", optional "@cOut" (plain table only), see PricedTable2.
 *   check: also build Astra's original Gale.Table and require byte-identical free/any arrays
 *          (only meaningful for Astra's default, SPEC_P = SPEC_H = 3,2,2 for n=7).
 */
class TableDump3 {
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
        String specP = args[2], specH = args[3];
        boolean check = args.length > 4 && args[4].equals("check");
        Files.createDirectories(dir);
        long t0 = System.nanoTime();
        // geometry from Astra's Gale (needs a Gale.Table only for its shape fields)
        Gale.Table ref = new Gale.Table(n);
        Gale g = new Gale(n, ref);
        StringBuilder sb = new StringBuilder();
        Flow f = g.f;
        int N = n * n, z = g.z;
        int centerCell = -1;
        for (int i = 0; i < N; i++) if (f.cells[i] == g.center) centerCell = i;
        PricedTable2 P = PricedTable2.of(n, false, specP);
        if (check) {
            if (!Arrays.equals(P.free, ref.free) || !Arrays.equals(P.any, ref.any) || P.direct != ref.direct)
                throw new AssertionError("PricedTable2 differs from Gale.Table");
            System.out.println("check: PricedTable2(" + specP + ") == Gale.Table byte for byte (plain)");
        }
        sb.append("n ").append(n).append('\n');
        sb.append("count ").append(P.count).append('\n');
        sb.append("states ").append(P.states).append('\n');
        sb.append("scale ").append(P.scale).append('\n');
        sb.append("directP ").append(P.direct).append('\n');
        sb.append("center ").append(centerCell).append('\n');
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
        ref = null; g = null;
        dump(P.free, dir.resolve("free_P.bin"));
        dump(P.any, dir.resolve("any_P.bin"));
        int maxP = P.maximum - PricedTable2.BASE;
        P = null; System.gc();
        String hinfo = "";
        if (n % 2 == 1) {
            PricedTable2 H = PricedTable2.of(n, true, specH);
            if (check) {
                Gale.Table refH = new Gale.Table(n, 0, true);
                if (!Arrays.equals(H.free, refH.free) || !Arrays.equals(H.any, refH.any) || H.direct != refH.direct)
                    throw new AssertionError("PricedTable2 differs from Gale.Table (hollow)");
                System.out.println("check: PricedTable2(" + specH + ") == Gale.Table byte for byte (hollow)");
                refH = null;
            }
            sb.append("directH ").append(H.direct).append('\n');
            dump(H.free, dir.resolve("free_H.bin"));
            dump(H.any, dir.resolve("any_H.bin"));
            hinfo = " maxH=" + (H.maximum - PricedTable2.BASE);
        }
        sb.append("pricesP ").append(specP).append('\n');
        sb.append("pricesH ").append(specH).append('\n');
        sb.append("ccor ").append(PricedTable2.cOutOf(specP)).append('\n');
        Files.writeString(dir.resolve("geo.txt"), sb.toString());
        System.out.printf(Locale.ROOT, "n=%d P=%s H=%s dumped to %s in %.2f s maxP=%d%s%n", n, specP, specH, dir,
                (System.nanoTime() - t0) * 1e-9, maxP, hinfo);
    }
}
