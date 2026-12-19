// Plain lazy beam-order DFS (no bound). Counts leaves and best score.  usage: java Plain n
public class Plain {
  static int n, S; static byte[] g; static int[] step; static long leaves, nodes; static int best;
  // cells: -1 unplaced, 0 empty, 2 '\', 3 '/', 1 wall.  dirs 0=D 1=U 2=R 3=L ; dir ^= v reflects
  static void dfs(int pos, int dir, int h) {
    int[] fl = new int[4096]; int nf = 0;
    while (true) {
      byte v = g[pos];
      if (v == 1) { leaves++; if (h > best) best = h; break; }
      if (v == -1) {
        nodes++;
        g[pos] = 0; dfs(pos + step[dir], dir, h);
        g[pos] = 3; dfs(pos + step[dir ^ 2], dir ^ 2, h + 1);   // was '\' -> after flip '/'
        g[pos] = 2; dfs(pos + step[dir ^ 3], dir ^ 3, h + 1);
        g[pos] = -1; break;
      }
      if (v >= 2) { dir ^= v; g[pos] = (byte)(v ^ 1); fl[nf++] = pos; h++; }
      pos += step[dir];
    }
    for (int i = nf - 1; i >= 0; i--) g[fl[i]] ^= 1;
  }
  public static void main(String[] a) {
    n = Integer.parseInt(a[0]); S = n + 2; step = new int[]{S, -S, 1, -1};
    long t0 = System.currentTimeMillis();
    for (int col = 0; col < (n + 1) / 2; col++) {
      g = new byte[S * S]; java.util.Arrays.fill(g, (byte)1);
      for (int r = 0; r < n; r++) for (int c = 0; c < n; c++) g[(r + 1) * S + c + 1] = -1;
      dfs(S + 1 + col, 0, 0);
    }
    System.out.println("n=" + n + " best=" + best + " leaves=" + leaves + " nodes=" + nodes + " ms=" + (System.currentTimeMillis() - t0));
  }
}
