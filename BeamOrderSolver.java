import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.atomic.*;

/**
 * Beam-Order Constructive MDP Solver for OEIS A350155 (Laser & Flipping Mirrors):
 *   1. Lazy Beam-Order <=N-Step MDP (branching factor 3, zero dead mirrors by construction).
 *   2. Multi-threaded Nested Rollout Policy Adaptation (NRPA, levels 3-4) — the algorithm
 *      behind Morpion Solitaire combinatorial world records.
 *   3. Time-Reversible Exact Chronological-Suffix Completion (forward AND time-reversed
 *      rewind of the last K=10..12 first-visited cells with exact 3^K DFS branch completion).
 *
 * Modes:
 *   verify                         Verify beam-order MDP & time-reversal on OEIS n=1..8
 *   suffix <n> <pool_tsv> <K>      Run forward + backward K-step exact suffix sweep on top elites
 *   nrpa   <n> <seconds> <threads> <outDir> [level] [iter]
 */
public class BeamOrderSolver {

    static final byte UNPLACED = -1;
    static final byte EMPTY = 0;
    static final byte WALL = 1;
    static final byte BACK = 2; // '\'
    static final byte FWD = 3;  // '/'
    static final byte[] ACTIONS = {EMPTY, BACK, FWD};

    static byte[] makeUnplaced(int n) {
        int S = n + 2;
        byte[] g = new byte[S * S];
        Arrays.fill(g, WALL);
        for (int r = 0; r < n; r++) {
            for (int c = 0; c < n; c++) {
                g[(r + 1) * S + (c + 1)] = UNPLACED;
            }
        }
        return g;
    }

    static byte[] toPaddedZero(byte[] initG, int n) {
        int S = n + 2;
        byte[] out = LaserSearch.makePaddedBoard(n);
        for (int r = 0; r < n; r++) {
            for (int c = 0; c < n; c++) {
                int p = (r + 1) * S + (c + 1);
                byte v = initG[p];
                out[p] = (v == BACK || v == FWD) ? v : EMPTY;
            }
        }
        return out;
    }

    // Record of a full chronological trace (for forward & time-reversed suffix rewind)
    static final class TraceInfo {
        int hits;
        int exitPos;   // last interior pos before exiting
        int exitDir;   // direction when exiting (0=D,1=U,2=R,3=L)
        int numPlaced;
        int[] visitOrder; // interior positions in order of FIRST visit
        byte[] finalBoard;
    }

    static TraceInfo traceBoard(byte[] g, int n, int startPos, int startDir, int[] step) {
        int S = n + 2;
        byte[] w = g.clone();
        boolean[] seen = new boolean[S * S];
        int[] vord = new int[n * n];
        int nPlaced = 0;
        int pos = startPos, dir = startDir, hits = 0;
        int lastPos = pos, lastDir = dir;

        while (true) {
            int v = w[pos];
            if (v == WALL) break;
            if (!seen[pos]) {
                seen[pos] = true;
                vord[nPlaced++] = pos;
            }
            lastPos = pos;
            lastDir = dir;
            if (v >= 2) {
                dir ^= v;
                w[pos] = (byte) (v ^ 1);
                hits++;
            }
            pos += step[dir];
        }
        TraceInfo ti = new TraceInfo();
        ti.hits = hits;
        ti.exitPos = lastPos;
        ti.exitDir = lastDir;
        ti.numPlaced = nPlaced;
        ti.visitOrder = Arrays.copyOf(vord, nPlaced);
        ti.finalBoard = w;
        return ti;
    }

    // Exact DFS completion from a partial board (with <= K unplaced cells remaining in budget)
    static final class SuffixState {
        int n, S;
        int[] step;
        int bestHits;
        byte[] bestInit;
        long evals;
        int maxNewDecisions;

        SuffixState(int n, int[] step, int initBest, byte[] initBoard, int maxNew) {
            this.n = n;
            this.S = n + 2;
            this.step = step;
            this.bestHits = initBest;
            this.bestInit = initBoard.clone();
            this.evals = 0;
            this.maxNewDecisions = maxNew;
        }
    }

    static void dfsComplete(SuffixState st, byte[] initG, byte[] curW, int pos, int dir, int hits, int depthLeft) {
        int[] step = st.step;
        // Fast-forward deterministically until we hit WALL or an UNPLACED cell
        int[] flippedPos = new int[2048];
        int nFlips = 0;

        while (true) {
            byte v = curW[pos];
            if (v == WALL) {
                st.evals++;
                if (hits > st.bestHits) {
                    st.bestHits = hits;
                    st.bestInit = toPaddedZero(initG, st.n);
                }
                // Undo flips before returning
                for (int i = nFlips - 1; i >= 0; i--) {
                    curW[flippedPos[i]] ^= 1;
                }
                return;
            }
            if (v == UNPLACED) {
                if (depthLeft <= 0) {
                    // Treat remaining unplaced cells as empty and finish deterministically
                    pos += step[dir];
                    continue;
                }
                // Branch on all 3 choices: EMPTY (0), BACK (2), FWD (3)
                for (byte act : ACTIONS) {
                    initG[pos] = act;
                    if (act == EMPTY) {
                        curW[pos] = EMPTY;
                        dfsComplete(st, initG, curW, pos + step[dir], dir, hits, depthLeft - 1);
                    } else {
                        curW[pos] = (byte) (act ^ 1);
                        dfsComplete(st, initG, curW, pos + step[dir ^ act], dir ^ act, hits + 1, depthLeft - 1);
                    }
                }
                initG[pos] = UNPLACED;
                curW[pos] = UNPLACED;
                for (int i = nFlips - 1; i >= 0; i--) {
                    curW[flippedPos[i]] ^= 1;
                }
                return;
            }
            if (v >= 2) {
                dir ^= v;
                curW[pos] = (byte) (v ^ 1);
                if (nFlips == flippedPos.length) {
                    flippedPos = Arrays.copyOf(flippedPos, flippedPos.length * 2);
                }
                flippedPos[nFlips++] = pos;
                hits++;
            }
            pos += step[dir];
        }
    }

    // Run exact chronological suffix rewind of last K first-visited cells from (startPos, startDir)
    static LaserSearch.Solution exactChronologicalSuffix(byte[] board, int n, int startPos, int startDir, int K, int[] step, AtomicLong evalCounter) {
        TraceInfo ti = traceBoard(board, n, startPos, startDir, step);
        int keep = Math.max(0, ti.numPlaced - K);

        byte[] initG = makeUnplaced(n);
        byte[] curW = makeUnplaced(n);
        for (int i = 0; i < keep; i++) {
            int p = ti.visitOrder[i];
            initG[p] = board[p];
            curW[p] = board[p];
        }
        // Any cell not in visitOrder[0..keep-1] is UNPLACED and will be decided lazily by DFS!
        SuffixState st = new SuffixState(n, step, ti.hits, toPaddedZero(board, n), K);
        dfsComplete(st, initG, curW, startPos, startDir, 0, K);
        evalCounter.addAndGet(st.evals);

        if (st.bestHits > ti.hits) {
            return LaserSearch.bestOrientation(st.bestInit, n, step, st.evals, 0.0, "ChronoSuffix-K" + K);
        }
        return null;
    }

    // Time-reversible suffix sweep: tries BOTH forward suffix rewind AND time-reversed (backward) prefix rewind!
    static LaserSearch.Solution bidirectionalSuffixRewind(byte[] board, int n, int col, int K, int[] step, AtomicLong evalCounter) {
        int S = n + 2;
        int startPos = S + 1 + col;
        LaserSearch.Solution best = null;

        // 1. Forward chronological suffix (last K placements before exit)
        LaserSearch.Solution fwd = exactChronologicalSuffix(board, n, startPos, 0, K, step, evalCounter);
        if (fwd != null) best = fwd;

        // 2. Time-reversed chronological suffix (reverse laser from exit -> rewrites FIRST K placements!)
        TraceInfo ti = traceBoard(board, n, startPos, 0, step);
        int revDir = ti.exitDir ^ 1; // 0<->1 (Down<->Up), 2<->3 (Right<->Left)
        LaserSearch.Solution bwd = exactChronologicalSuffix(ti.finalBoard, n, ti.exitPos, revDir, K, step, evalCounter);
        if (bwd != null && (best == null || bwd.hits > best.hits)) {
            best = bwd;
        }
        return best;
    }

    // ==================== NRPA ON BEAM-ORDER MDP ====================

    static final class RolloutResult {
        int hits;
        int len;
        int col;
        int[] moveCodes; // (cellIdx * 4 + dir) * 3 + actIdx
        byte[] initBoard;

        RolloutResult(int maxLen, int boardLen) {
            this.moveCodes = new int[maxLen];
            this.initBoard = new byte[boardLen];
        }

        void copyFrom(RolloutResult o) {
            this.hits = o.hits;
            this.len = o.len;
            this.col = o.col;
            System.arraycopy(o.moveCodes, 0, this.moveCodes, 0, o.len);
            System.arraycopy(o.initBoard, 0, this.initBoard, 0, o.initBoard.length);
        }
    }

    static final class NrpaWorker {
        final int n, S, N;
        final int[] step;
        final int[] posToCell;
        final int policySize; // N * 4 * 3
        final LaserSearch.FastRng rng;
        final byte[] workInit;
        final byte[] workCur;
        final double alpha = 1.0;
        final AtomicLong evals;

        NrpaWorker(int n, long seed, AtomicLong evals) {
            this.n = n;
            this.S = n + 2;
            this.N = n * n;
            this.step = new int[]{S, -S, 1, -1};
            this.posToCell = new int[S * S];
            Arrays.fill(posToCell, -1);
            for (int i = 0; i < N; i++) posToCell[(i / n + 1) * S + (i % n + 1)] = i;
            this.policySize = N * 4 * 3;
            this.rng = new LaserSearch.FastRng(seed);
            this.workInit = new byte[S * S];
            this.workCur = new byte[S * S];
            this.evals = evals;
        }

        void resetBoard() {
            Arrays.fill(workInit, WALL);
            Arrays.fill(workCur, WALL);
            for (int r = 0; r < n; r++) {
                int base = (r + 1) * S + 1;
                for (int c = 0; c < n; c++) {
                    workInit[base + c] = UNPLACED;
                    workCur[base + c] = UNPLACED;
                }
            }
        }

        void rollout(double[] pol, int col, RolloutResult out) {
            resetBoard();
            int pos = S + 1 + col;
            int dir = 0;
            int hits = 0;
            int len = 0;

            while (true) {
                byte v = workCur[pos];
                if (v == WALL) break;
                if (v == UNPLACED) {
                    int cell = posToCell[pos];
                    int base = (cell * 4 + dir) * 3;
                    double w0 = Math.exp(pol[base]);
                    double w1 = Math.exp(pol[base + 1]);
                    double w2 = Math.exp(pol[base + 2]);
                    double sum = w0 + w1 + w2;
                    double u = rng.nextDouble() * sum;
                    int actIdx = (u < w0) ? 0 : ((u < w0 + w1) ? 1 : 2);
                    byte act = ACTIONS[actIdx];
                    out.moveCodes[len++] = base + actIdx;
                    workInit[pos] = act;
                    if (act == EMPTY) {
                        workCur[pos] = EMPTY;
                    } else {
                        dir ^= act;
                        workCur[pos] = (byte) (act ^ 1);
                        hits++;
                    }
                } else if (v >= 2) {
                    dir ^= v;
                    workCur[pos] = (byte) (v ^ 1);
                    hits++;
                }
                pos += step[dir];
            }
            evals.incrementAndGet();
            out.hits = hits;
            out.len = len;
            out.col = col;
            for (int i = 0; i < workInit.length; i++) {
                byte b = workInit[i];
                out.initBoard[i] = (b == UNPLACED) ? EMPTY : b;
            }
        }

        void adapt(double[] pol, RolloutResult best) {
            double[] nextPol = pol.clone();
            for (int i = 0; i < best.len; i++) {
                int code = best.moveCodes[i];
                int base = (code / 3) * 3;
                int chosen = code - base;
                double w0 = Math.exp(pol[base]);
                double w1 = Math.exp(pol[base + 1]);
                double w2 = Math.exp(pol[base + 2]);
                double inv = 1.0 / (w0 + w1 + w2);
                nextPol[base] -= alpha * (w0 * inv);
                nextPol[base + 1] -= alpha * (w1 * inv);
                nextPol[base + 2] -= alpha * (w2 * inv);
                nextPol[base + chosen] += alpha;
            }
            System.arraycopy(nextPol, 0, pol, 0, pol.length);
        }

        // Rollout starting from a frozen chronological prefix (interior checkpoint rewind!)
        void rolloutFromPrefix(double[] pol, int col, byte[] prefixInit, byte[] prefixCur,
                               int startPos, int startDir, int startHits, RolloutResult out) {
            System.arraycopy(prefixInit, 0, workInit, 0, prefixInit.length);
            System.arraycopy(prefixCur, 0, workCur, 0, prefixCur.length);
            int pos = startPos, dir = startDir, hits = startHits, len = 0;

            while (true) {
                byte v = workCur[pos];
                if (v == WALL) break;
                if (v == UNPLACED) {
                    int cell = posToCell[pos];
                    int base = (cell * 4 + dir) * 3;
                    double w0 = Math.exp(pol[base]);
                    double w1 = Math.exp(pol[base + 1]);
                    double w2 = Math.exp(pol[base + 2]);
                    double sum = w0 + w1 + w2;
                    double u = rng.nextDouble() * sum;
                    int actIdx = (u < w0) ? 0 : ((u < w0 + w1) ? 1 : 2);
                    byte act = ACTIONS[actIdx];
                    out.moveCodes[len++] = base + actIdx;
                    workInit[pos] = act;
                    if (act == EMPTY) {
                        workCur[pos] = EMPTY;
                    } else {
                        dir ^= act;
                        workCur[pos] = (byte) (act ^ 1);
                        hits++;
                    }
                } else if (v >= 2) {
                    dir ^= v;
                    workCur[pos] = (byte) (v ^ 1);
                    hits++;
                }
                pos += step[dir];
            }
            evals.incrementAndGet();
            out.hits = hits;
            out.len = len;
            out.col = col;
            for (int i = 0; i < workInit.length; i++) {
                byte b = workInit[i];
                out.initBoard[i] = (b == UNPLACED) ? EMPTY : b;
            }
        }

        RolloutResult nrpaFromPrefix(int level, double[] pol, int col, byte[] prefixInit, byte[] prefixCur,
                                     int startPos, int startDir, int startHits, int iters, AtomicBoolean stopFlag) {
            RolloutResult best = new RolloutResult(N, S * S);
            best.hits = -1;
            if (level == 0) {
                rolloutFromPrefix(pol, col, prefixInit, prefixCur, startPos, startDir, startHits, best);
                return best;
            }
            double[] localPol = pol.clone();
            for (int i = 0; i < iters; i++) {
                if (stopFlag.get()) break;
                RolloutResult cand = nrpaFromPrefix(level - 1, localPol, col, prefixInit, prefixCur,
                        startPos, startDir, startHits, iters, stopFlag);
                if (cand.hits > best.hits) best.copyFrom(cand);
                adapt(localPol, best);
            }
            return best;
        }

        RolloutResult nrpa(int level, double[] pol, int col, int iters, AtomicBoolean stopFlag) {
            RolloutResult best = new RolloutResult(N, S * S);
            best.hits = -1;
            if (level == 0) {
                rollout(pol, col, best);
                return best;
            }
            double[] localPol = pol.clone();
            for (int i = 0; i < iters; i++) {
                if (stopFlag.get()) break;
                RolloutResult cand = nrpa(level - 1, localPol, col, iters, stopFlag);
                if (cand.hits > best.hits) {
                    best.copyFrom(cand);
                }
                adapt(localPol, best);
            }
            return best;
        }
    }

    static String jsonEscape(String s) {
        return s.replace("\\", "\\\\").replace("\"", "\\\"");
    }

    static String publishedFlat(int n) {
        if (n == 7) return "\\\\...\\\\.\\\\.\\\\...\\\\\\..../.\\....\\\\/...\\\\.//.\\\\...//";
        if (n == 8) return "\\\\....\\\\.\\\\..\\\\...\\\\\\\\.....\\\\...../..\\....\\\\//...\\\\..//.\\\\....//";
        return "";
    }

    static int publishedHits(int n) {
        return (n == 7) ? 428 : (n == 8 ? 810 : 0);
    }

    static void writeNrpaLiveState(Path outDir, int n, String status, int stepNum, double elapsedSec,
                                   long evals, int bestHits, int bestCol, String bestFlat,
                                   int plainHits, int plainCol, String plainFlat,
                                   List<String> histJson, int[] nicheBests) {
        try {
            String pubFlat = publishedFlat(n);
            int pubHits = publishedHits(n);
            StringBuilder sb = new StringBuilder();
            sb.append("{\"n\":").append(n)
              .append(",\"status\":\"").append(status).append("\"")
              .append(",\"updated_at\":").append(System.currentTimeMillis() / 1000.0)
              .append(",\"gen\":").append(stepNum)
              .append(",\"total_gens\":180")
              .append(",\"cum_evals\":").append(evals)
              .append(",\"pool_size\":").append(stepNum)
              .append(",\"bucket_bests\":[").append(nicheBests[0]).append(",").append(nicheBests[1]).append(",").append(nicheBests[2]).append(",").append(nicheBests[3]).append("]")
              .append(",\"history\":[").append(String.join(",", histJson)).append("]")
              .append(",\"boards\":{");
            if (bestFlat != null) {
                sb.append("\"global_best\":{\"hits\":").append(bestHits).append(",\"col\":").append(bestCol)
                  .append(",\"board\":\"").append(jsonEscape(bestFlat)).append("\",\"gen\":").append(stepNum).append("},");
            }
            if (plainFlat != null) {
                sb.append("\"plain_best\":{\"hits\":").append(plainHits).append(",\"col\":").append(plainCol)
                  .append(",\"board\":\"").append(jsonEscape(plainFlat)).append("\",\"evals\":0},");
            }
            if (!pubFlat.isEmpty()) {
                sb.append("\"published\":{\"hits\":").append(pubHits).append(",\"col\":0,\"board\":\"")
                  .append(jsonEscape(pubFlat)).append("\"}");
            } else {
                sb.append("\"published\":null");
            }
            sb.append("}}");
            Path tmp = outDir.resolve("live_state.json.tmp");
            Path dst = outDir.resolve("live_state.json");
            Files.writeString(tmp, sb.toString(), StandardCharsets.UTF_8);
            Files.move(tmp, dst, StandardCopyOption.REPLACE_EXISTING);
        } catch (Exception ignored) {}
    }

    static int densityBucket(int mirrors, int n) {
        double frac = mirrors / (double) (n * n);
        if (frac <= 0.56) return 0;
        if (frac <= 0.70) return 1;
        if (frac <= 0.82) return 2;
        return 3;
    }

    public static void main(String[] args) throws Exception {
        LaserSearch.verifyKnownBoards();
        String mode = (args.length > 0) ? args[0] : "suffix";

        if (mode.equals("block4")) {
            // Exact 4x4 sliding-window exhaustive sweep: 3^16 = 43,046,721 states per window, multi-threaded!
            int n = Integer.parseInt(args[1]);
            String flat = args[2];
            int col = Integer.parseInt(args[3]);
            int threads = (args.length > 4) ? Integer.parseInt(args[4]) : 8;
            int S = n + 2;
            int[] step = {S, -S, 1, -1};
            byte[] baseG = LaserPoolWorker.parseFlat(flat, n);
            byte[] w0 = new byte[S * S];
            int startHits = LaserSearch.fastSim(baseG, w0, n, S + 1 + col, 0, step);
            System.out.printf("=== Exact 4x4 Sliding-Window Exhaustive Sweep (n=%d, start=%d hits, %d windows x 43.05M states, %d threads) ===%n",
                    n, startHits, (n - 3) * (n - 3), threads);

            AtomicInteger globalBest = new AtomicInteger(startHits);
            AtomicLong totalEvals = new AtomicLong(0);
            Object lock = new Object();
            long t0 = System.nanoTime();
            final int TOTAL_STATES = 43_046_721; // 3^16

            for (int r0 = 0; r0 <= n - 4; r0++) {
                for (int c0 = 0; c0 <= n - 4; c0++) {
                    final int wr = r0, wc = c0;
                    int[] patchPos = new int[16];
                    int k = 0;
                    for (int dr = 0; dr < 4; dr++)
                        for (int dc = 0; dc < 4; dc++)
                            patchPos[k++] = (wr + dr + 1) * S + (wc + dc + 1);

                    List<Thread> workers = new ArrayList<>();
                    int chunk = (TOTAL_STATES + threads - 1) / threads;
                    for (int t = 0; t < threads; t++) {
                        final int sLo = t * chunk;
                        final int sHi = Math.min(TOTAL_STATES, sLo + chunk);
                        Thread th = new Thread(() -> {
                            byte[] g = baseG.clone();
                            byte[] w = new byte[S * S];
                            final byte[] vals = {0, 2, 3};
                            int startPos = S + 1 + col;
                            int localBest = globalBest.get();
                            long ev = 0;
                            for (int code = sLo; code < sHi; code++) {
                                int x = code;
                                for (int j = 0; j < 16; j++) {
                                    g[patchPos[j]] = vals[x % 3];
                                    x /= 3;
                                }
                                int h = LaserSearch.fastSim(g, w, n, startPos, 0, step);
                                ev++;
                                if (h > localBest) {
                                    synchronized (lock) {
                                        if (h > globalBest.get()) {
                                            globalBest.set(h);
                                            localBest = h;
                                            int ref = LaserSearch.refSim(LaserSearch.toStrings(g, n), col);
                                            System.out.printf("  *** [4x4 BREAKTHROUGH window=(%d,%d)] %d -> %d hits! (ref=%d) ***%n%s",
                                                    wr, wc, startHits, h, ref, LaserSearch.formatBoard(g, n, col));
                                            System.out.flush();
                                        }
                                    }
                                }
                            }
                            totalEvals.addAndGet(ev);
                        });
                        th.setPriority(Thread.MIN_PRIORITY);
                        th.start();
                        workers.add(th);
                    }
                    for (Thread th : workers) th.join();
                }
            }
            double sec = (System.nanoTime() - t0) / 1e9;
            System.out.printf("[DONE 4x4 sweep] start=%d -> best=%d | total_evals=%,d in %.1fs (%.2fM/s)%n",
                    startHits, globalBest.get(), totalEvals.get(), sec, (totalEvals.get() / Math.max(sec, 1e-6)) / 1e6);

        } else if (mode.equals("suffix")) {
            int n = Integer.parseInt(args[1]);
            Path poolPath = Paths.get(args[2]);
            int K = Integer.parseInt(args[3]);
            int topLimit = (args.length > 4) ? Integer.parseInt(args[4]) : 50;
            int S = n + 2;
            int[] step = {S, -S, 1, -1};
            List<String> lines = Files.readAllLines(poolPath, StandardCharsets.UTF_8);
            AtomicLong evals = new AtomicLong(0);
            long t0 = System.nanoTime();
            int tested = 0, improved = 0;
            int bestOverall = 0;
            System.out.printf("=== Time-Reversible Chronological Suffix Sweep (n=%d, K=%d, top %d distinct boards) ===%n", n, K, topLimit);

            List<String> seen = new ArrayList<>();
            for (String line : lines) {
                if (tested >= topLimit) break;
                String[] parts = line.trim().split("\t");
                if (parts.length < 3) continue;
                int hits = Integer.parseInt(parts[0]);
                int col = Integer.parseInt(parts[1]);
                String flat = parts[2];
                if (flat.length() != n * n) continue;
                // Keep distinct boards (Hamming >= 4)
                boolean tooClose = false;
                for (String prev : seen) {
                    int d = 0;
                    for (int i = 0; i < flat.length(); i++) if (flat.charAt(i) != prev.charAt(i)) d++;
                    if (d < 4) { tooClose = true; break; }
                }
                if (tooClose) continue;
                seen.add(flat);
                tested++;
                if (hits > bestOverall) bestOverall = hits;

                byte[] g = LaserPoolWorker.parseFlat(flat, n);
                LaserSearch.Solution sol = bidirectionalSuffixRewind(g, n, col, K, step, evals);
                if (sol != null && sol.hits > hits) {
                    improved++;
                    int ref = LaserSearch.refSim(LaserSearch.toStrings(sol.board, n), sol.col);
                    if (ref != sol.hits) throw new AssertionError("Ref mismatch!");
                    System.out.printf("  [IMPROVED #%d] %d -> %d hits! (col=%d)%n%s",
                            tested, hits, sol.hits, sol.col, LaserSearch.formatBoard(sol.board, n, sol.col));
                    if (sol.hits > bestOverall) {
                        bestOverall = sol.hits;
                        System.out.printf("  *** NEW OVERALL RECORD: %d ***%n", bestOverall);
                    }
                }
            }
            double sec = (System.nanoTime() - t0) / 1e9;
            System.out.printf("[DONE suffix sweep] tested=%d boards | improved=%d | best=%d | evals=%,d in %.2fs%n",
                    tested, improved, bestOverall, evals.get(), sec);

        } else if (mode.equals("nrpa")) {
            int n = Integer.parseInt(args[1]);
            double seconds = Double.parseDouble(args[2]);
            int threads = Integer.parseInt(args[3]);
            Path outDir = Paths.get(args[4]);
            int level = (args.length > 5) ? Integer.parseInt(args[5]) : 3;
            int iters = (args.length > 6) ? Integer.parseInt(args[6]) : 70;
            int suffixK = (args.length > 7) ? Integer.parseInt(args[7]) : 10;
            Path seedPool = (args.length > 8) ? Paths.get(args[8]) : null;

            // Optional elite boards for interior chronological checkpoint NRPA (Council 8.5/10 tweak!)
            List<int[]> eliteCols = new ArrayList<>();
            List<byte[]> eliteBoards = new ArrayList<>();
            if (seedPool != null && Files.exists(seedPool)) {
                List<String> plines = Files.readAllLines(seedPool, StandardCharsets.UTF_8);
                List<String> seenEl = new ArrayList<>();
                for (String ln : plines) {
                    if (eliteBoards.size() >= 60) break;
                    String[] p = ln.trim().split("\t");
                    if (p.length < 3 || p[2].length() != n * n) continue;
                    String fl = p[2];
                    boolean close = false;
                    for (String prev : seenEl) {
                        int d = 0;
                        for (int q = 0; q < fl.length(); q++) if (fl.charAt(q) != prev.charAt(q)) d++;
                        if (d < 6) { close = true; break; }
                    }
                    if (close) continue;
                    seenEl.add(fl);
                    eliteCols.add(new int[]{Integer.parseInt(p[1]), Integer.parseInt(p[0])});
                    eliteBoards.add(LaserPoolWorker.parseFlat(fl, n));
                }
                System.out.printf("Loaded %d diverse elites for interior chronological checkpoint NRPA.%n", eliteBoards.size());
            }

            Files.createDirectories(outDir);
            int S = n + 2;
            int[] step = {S, -S, 1, -1};
            int[] c2p = new int[n * n];
            int[] p2c = new int[S * S];
            Arrays.fill(p2c, -1);
            for (int i = 0; i < n * n; i++) {
                int p = (i / n + 1) * S + (i % n + 1);
                c2p[i] = p;
                p2c[p] = i;
            }

            AtomicLong totalEvals = new AtomicLong(0);
            AtomicInteger globalBest = new AtomicInteger(0);
            AtomicBoolean stopFlag = new AtomicBoolean(false);
            Object lock = new Object();
            long tStart = System.nanoTime();
            long deadline = tStart + (long) (seconds * 1e9);

            final String[] bestFlatRef = {null};
            final int[] bestColRef = {0};
            final int[] nicheBests = {0, 0, 0, 0};
            final List<String> histJson = new ArrayList<>();
            final AtomicInteger recentMax = new AtomicInteger(0);
            final AtomicInteger tickCounter = new AtomicInteger(0);
            final Path poolOut = Paths.get("data", "pool_n" + n + ".tsv");
            Files.createDirectories(poolOut.getParent());

            // Load plain baseline if available (e.g. best_8x8.txt)
            int plainHitsTmp = 0, plainColTmp = 0;
            String plainFlatTmp = null;
            Path plainFile = outDir.resolve("best_" + n + "x" + n + ".txt");
            if (Files.exists(plainFile)) {
                List<String> pl = Files.readAllLines(plainFile, StandardCharsets.UTF_8);
                StringBuilder bsb = new StringBuilder();
                boolean inB = false;
                for (String ln : pl) {
                    if (!inB) {
                        if (ln.trim().equals("V")) inB = true;
                        else if (ln.startsWith("hits=")) plainHitsTmp = Integer.parseInt(ln.substring(5).trim());
                        else if (ln.startsWith("col=")) plainColTmp = Integer.parseInt(ln.substring(4).trim());
                    } else if (!ln.trim().isEmpty()) {
                        bsb.append(ln.trim());
                    }
                }
                if (bsb.length() == n * n) plainFlatTmp = bsb.toString();
            }
            final int plainHits = plainHitsTmp;
            final int plainCol = plainColTmp;
            final String plainFlat = plainFlatTmp;
            writeNrpaLiveState(outDir, n, "running", 0, 0.0, 0L, 0, 0, null, plainHits, plainCol, plainFlat, histJson, nicheBests);

            System.out.printf("=== Multi-Threaded Beam-Order NRPA + Time-Reversible Suffix (n=%d, level=%d, iters=%d, suffixK=%d, threads=%d, %.0fs) ===%n",
                    n, level, iters, suffixK, threads, seconds);

            List<Thread> workers = new ArrayList<>();
            for (int t = 0; t < threads; t++) {
                final int tid = t;
                Thread th = new Thread(() -> {
                    NrpaWorker w = new NrpaWorker(n, System.nanoTime() ^ (tid * 0x9e3779b97f4a7c15L), totalEvals);
                    byte[] scratch = new byte[S * S];
                    double[] basePol = new double[w.policySize];
                    int run = 0;
                    while (!stopFlag.get()) {
                        run++;
                        int col;
                        RolloutResult res;
                        // 50% fresh zero-prior NRPA from scratch, 50% Interior Chronological Checkpoint NRPA (Council 8.5/10 tweak!)
                        if (!eliteBoards.isEmpty() && (run & 1) == 0) {
                            int eIdx = w.rng.nextInt(eliteBoards.size());
                            byte[] eb = eliteBoards.get(eIdx);
                            col = eliteCols.get(eIdx)[0];
                            TraceInfo ti = traceBoard(eb, n, S + 1 + col, 0, step);
                            int minKeep = Math.min(8, Math.max(2, ti.numPlaced / 4));
                            int maxKeep = Math.max(minKeep + 1, ti.numPlaced - 10);
                            int keep = minKeep + w.rng.nextInt(Math.max(1, maxKeep - minKeep));
                            byte[] pInit = makeUnplaced(n);
                            byte[] pCur = makeUnplaced(n);
                            for (int q = 0; q < keep; q++) {
                                int pp = ti.visitOrder[q];
                                pInit[pp] = eb[pp];
                                pCur[pp] = eb[pp];
                            }
                            Arrays.fill(basePol, 0.0);
                            res = w.nrpaFromPrefix(level, basePol, col, pInit, pCur, S + 1 + col, 0, 0, iters, stopFlag);
                        } else {
                            col = (tid + run) % ((n + 1) / 2);
                            Arrays.fill(basePol, 0.0);
                            res = w.nrpa(level, basePol, col, iters, stopFlag);
                        }
                        if (stopFlag.get()) break;

                        // Polish strong NRPA boards with 1/2-opt + Time-Reversible K-step Chronological Suffix!
                        int h = res.hits;
                        byte[] b = res.initBoard.clone();
                        int curBest = globalBest.get();
                        if (h >= Math.max(120, curBest - 70)) {
                            int p12 = LaserSearch.polish12(b, scratch, n, col, step, c2p, totalEvals);
                            if (p12 > h) h = p12;
                            LaserSearch.Solution suf = bidirectionalSuffixRewind(b, n, col, suffixK, step, totalEvals);
                            if (suf != null && suf.hits > h) {
                                b = suf.board;
                                col = suf.col;
                                h = suf.hits;
                            }
                            if (h >= (n == 7 ? 335 : 550)) {
                                int b3 = LaserPoolWorker.polishBlock3x3(b, scratch, n, col, step, c2p, 0, totalEvals);
                                if (b3 > h) h = b3;
                            }
                            LaserPoolWorker.pruneDeadMirrors(b, scratch, n, col, step, c2p, p2c);
                        }

                        LaserSearch.Solution canon = LaserSearch.bestOrientation(b, n, step, totalEvals.get(), (System.nanoTime() - tStart) / 1e9, "NRPA-L" + level);
                        recentMax.accumulateAndGet(canon.hits, Math::max);
                        int mCount = LaserPoolWorker.countMirrors(canon.board, c2p);
                        int bIdx = densityBucket(mCount, n);
                        synchronized (lock) {
                            if (canon.hits > nicheBests[bIdx]) nicheBests[bIdx] = canon.hits;
                        }
                        if (canon.hits >= Math.max(200, globalBest.get() - 120)) {
                            synchronized (lock) {
                                try {
                                    Files.writeString(poolOut, canon.hits + "\t" + canon.col + "\t" + LaserPoolWorker.toFlat(canon.board, n) + "\n",
                                            StandardCharsets.UTF_8, StandardOpenOption.CREATE, StandardOpenOption.APPEND);
                                } catch (IOException ignored) {}
                            }
                        }
                        if (canon.hits > globalBest.get()) {
                            synchronized (lock) {
                                if (canon.hits > globalBest.get()) {
                                    int ref = LaserSearch.refSim(LaserSearch.toStrings(canon.board, n), canon.col);
                                    if (ref != canon.hits) throw new AssertionError("Ref mismatch!");
                                    globalBest.set(canon.hits);
                                    bestFlatRef[0] = LaserPoolWorker.toFlat(canon.board, n);
                                    bestColRef[0] = canon.col;
                                    double el = (System.nanoTime() - tStart) / 1e9;
                                    int m = LaserPoolWorker.countMirrors(canon.board, c2p);
                                    System.out.printf("[NRPA NEW BEST n=%d] %d hits (%d mirrors) | t=%.1fs | evals=%,d | col=%d%n%s",
                                            n, canon.hits, m, el, totalEvals.get(), canon.col,
                                            LaserSearch.formatBoard(canon.board, n, canon.col));
                                    System.out.flush();
                                    try {
                                        Files.writeString(outDir.resolve("nrpa_best_" + n + "x" + n + ".txt"),
                                                String.format("n=%d%nhits=%d%nmirrors=%d%ncol=%d%nelapsed_sec=%.1f%nevals=%d%n%n%s",
                                                        n, canon.hits, m, canon.col, el, totalEvals.get(),
                                                        LaserSearch.formatBoard(canon.board, n, canon.col)),
                                                StandardCharsets.UTF_8);
                                    } catch (IOException ignored) {}
                                    int stp = tickCounter.incrementAndGet();
                                    histJson.add(String.format("{\"step\":%d,\"gen\":%d,\"elapsed_sec\":%.1f,\"cum_evals\":%d,\"loss\":0.0,\"raw_mean\":%d,\"raw_top10\":%d,\"raw_max\":%d,\"boost_mean\":%d,\"boost_top10\":%d,\"boost_max\":%d,\"global_best\":%d,\"pool_size\":%d}",
                                            stp, stp, el, totalEvals.get(), canon.hits, canon.hits, canon.hits, canon.hits, canon.hits, canon.hits, canon.hits, stp));
                                    writeNrpaLiveState(outDir, n, "running", stp, el, totalEvals.get(), canon.hits, canon.col, bestFlatRef[0],
                                            plainHits, plainCol, plainFlat, histJson, nicheBests);
                                }
                            }
                        }
                    }
                });
                th.setPriority(Thread.MIN_PRIORITY);
                th.start();
                workers.add(th);
            }

            double nextRep = 10.0;
            while (System.nanoTime() < deadline) {
                Thread.sleep(250);
                double el = (System.nanoTime() - tStart) / 1e9;
                if (el >= nextRep) {
                    long ev = totalEvals.get();
                    int rMax = recentMax.getAndSet(0);
                    int gBest = globalBest.get();
                    synchronized (lock) {
                        int stp = tickCounter.incrementAndGet();
                        int showMax = (rMax > 0) ? rMax : gBest;
                        histJson.add(String.format("{\"step\":%d,\"gen\":%d,\"elapsed_sec\":%.1f,\"cum_evals\":%d,\"loss\":0.0,\"raw_mean\":%d,\"raw_top10\":%d,\"raw_max\":%d,\"boost_mean\":%d,\"boost_top10\":%d,\"boost_max\":%d,\"global_best\":%d,\"pool_size\":%d}",
                                stp, stp, el, ev, showMax, showMax, showMax, showMax, showMax, showMax, gBest, stp));
                        writeNrpaLiveState(outDir, n, "running", stp, el, ev, gBest, bestColRef[0], bestFlatRef[0],
                                plainHits, plainCol, plainFlat, histJson, nicheBests);
                    }
                    if (((int) nextRep) % 30 == 0) {
                        System.out.printf("[NRPA STATUS n=%d] t=%.0fs/%.0fs | best=%d | niches=%s | evals=%,d (%.2fM/s)%n",
                                n, el, seconds, gBest, Arrays.toString(nicheBests), ev, (ev / Math.max(el, 1e-6)) / 1e6);
                        System.out.flush();
                    }
                    nextRep += 10.0;
                }
            }
            stopFlag.set(true);
            for (Thread th : workers) th.join();
            double el = (System.nanoTime() - tStart) / 1e9;
            writeNrpaLiveState(outDir, n, "done", tickCounter.get(), el, totalEvals.get(), globalBest.get(), bestColRef[0], bestFlatRef[0],
                    plainHits, plainCol, plainFlat, histJson, nicheBests);
            System.out.printf("[NRPA DONE n=%d] best=%d | elapsed=%.1fs | evals=%,d%n", n, globalBest.get(), el, totalEvals.get());
        }
    }
}
