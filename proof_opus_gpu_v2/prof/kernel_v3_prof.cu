// v3 GPU branch-and-bound for OEIS A350155 (flipping mirrors), Round-3 "Hollow" bound.
//
// Same search tree, same bound, same frame format and same split kernel as kernel_v2.cu.
// The search loop is warp-synchronous: every lane of a warp runs the same iterations, and an
// iteration is (A) lanes that need a node pop/take one, (B) corridor stepping, (C) leaf records,
// (D) bound + push.  Phase B no longer waits for the longest corridor in the warp: it stops once
// at most THRESH lanes are still walking (after at least KMIN steps); those stragglers simply keep
// walking in the next iteration while the others do their bound work.  This changes only the
// interleaving of work between lanes, never which node is visited or how it is pruned.
//
// Extra macros: THRESH (straggler threshold, 0 = wait for all), KMIN, FASTCHILD, FCACHE, WIN.
typedef unsigned int u32;
typedef unsigned long long u64;
#define BASE 4096
#define M24 0xFFFFFFu

#ifndef WIN
#define WIN 4
#endif
#ifndef FCACHE
#define FCACHE 1
#endif
#ifndef FASTCHILD
#define FASTCHILD 0
#endif
#ifndef LDMODE
#define LDMODE 0
#endif

// table loads; mode 0 = __ldg, 1 = .cg, 2 = L2::evict_first, 3 = L1::no_allocate, 4 = L2::evict_last
template <int MODE>
__device__ __forceinline__ u32 ldm(const int* p) {
    u32 v;
    if (MODE == 1) asm volatile("ld.global.cg.u32 %0, [%1];" : "=r"(v) : "l"(p));
    else if (MODE == 2) {
        u64 pol;
        asm("createpolicy.fractional.L2::evict_first.b64 %0, 1.0;" : "=l"(pol));
        asm("ld.global.nc.L2::cache_hint.u32 %0, [%1], %2;" : "=r"(v) : "l"(p), "l"(pol));
    } else if (MODE == 3) asm("ld.global.nc.L1::no_allocate.u32 %0, [%1];" : "=r"(v) : "l"(p));
    else if (MODE == 4) {
        u64 pol;
        asm("createpolicy.fractional.L2::evict_last.b64 %0, 1.0;" : "=l"(pol));
        asm("ld.global.nc.L2::cache_hint.u32 %0, [%1], %2;" : "=r"(v) : "l"(p), "l"(pol));
    }
    else v = (u32)__ldg(p);
    return v;
}
#ifndef LDA
#define LDA LDMODE
#endif
#ifndef LDF
#define LDF LDMODE
#endif

// per-cell info word: t0[0:2) s0[2:7) m0[7] t1[8:10) s1[10:15) m1[15] isCenter[16]
__device__ __forceinline__ u32 sel4(u32 a, u32 b, u32 c, u32 d, int t) {
    return (t & 2) ? ((t & 1) ? d : c) : ((t & 1) ? b : a);
}
__device__ __forceinline__ int getv(const u32* c, int cen, u32 info) {
    if (info & 0x10000u) return cen;
    u32 w = sel4(c[0], c[1], c[2], c[3], info & 3);
    int v = (w >> ((info >> 2) & 31)) & 3;
    if (v >= 2) v ^= (info >> 7) & 1;
    return v;
}
__device__ __forceinline__ void flipc(u32* c, int& cen, u32 info) {
    if (info & 0x10000u) { cen ^= 1; return; }
    int t0 = info & 3, t1 = (info >> 8) & 3;
    u32 b0 = 1u << ((info >> 2) & 31), b1 = 1u << ((info >> 10) & 31);
#pragma unroll
    for (int k = 0; k < 4; k++) {
        c[k] ^= (t0 == k) ? b0 : 0u;
        c[4 + k] ^= (t1 == k) ? b1 : 0u;
    }
}
// assign value v (1..3) to an unknown cell
__device__ __forceinline__ void assignc(u32* c, int& cen, u32 info, int v) {
    if (info & 0x10000u) { cen = v; return; }
    int t0 = info & 3, t1 = (info >> 8) & 3;
    u32 e0 = (v >= 2) ? (u32)(v ^ ((info >> 7) & 1)) : (u32)v;
    u32 e1 = (v >= 2) ? (u32)(v ^ ((info >> 15) & 1)) : (u32)v;
    e0 <<= ((info >> 2) & 31);
    e1 <<= ((info >> 10) & 31);
#pragma unroll
    for (int k = 0; k < 4; k++) {
        c[k] |= (t0 == k) ? e0 : 0u;
        c[4 + k] |= (t1 == k) ? e1 : 0u;
    }
}

// ---- frame packing ---------------------------------------------------------------------------
__device__ __forceinline__ u32 metaw(int p, int d, int cen, int h, int child) {
    return (u32)child | ((u32)cen << 2) | ((u32)d << 4) | ((u32)p << 6) | ((u32)h << 12);
}
__device__ __forceinline__ void packf(u32* w, const u32* c, u32 meta) {
    w[0] = c[0] | (c[1] << 24); w[1] = (c[1] >> 8) | (c[2] << 16); w[2] = (c[2] >> 16) | (c[3] << 8);
    w[3] = c[4] | (c[5] << 24); w[4] = (c[5] >> 8) | (c[6] << 16); w[5] = (c[6] >> 16) | (c[7] << 8);
    w[6] = meta; w[7] = 0;
}
__device__ __forceinline__ void unpackf(const u32* w, u32* c, int& p, int& d, int& cen, int& h) {
    c[0] = w[0] & M24; c[1] = __funnelshift_r(w[0], w[1], 24) & M24;
    c[2] = __funnelshift_r(w[1], w[2], 16) & M24; c[3] = w[2] >> 8;
    c[4] = w[3] & M24; c[5] = __funnelshift_r(w[3], w[4], 24) & M24;
    c[6] = __funnelshift_r(w[4], w[5], 16) & M24; c[7] = w[5] >> 8;
    u32 m = w[6];
    cen = (m >> 2) & 3; d = (m >> 4) & 3; p = (m >> 6) & 63; h = (int)(m >> 12);
}

// Port of Bolt.fast(p,d,r,tab) for tiling R, with the free-word register cache.
template <int R>
__device__ __forceinline__ int boundr(const u32* c, int cen, int p, int d, int tsel,
                                      const int* __restrict__ F, const int* __restrict__ A, int dir,
                                      const u32* s_info, const unsigned char* s_loc,
                                      u32* fk, u32* fv, u32* fk2, u32* fv2) {
    const bool isC = (p == CENTER);
    int k = 0;
    u32 slot = 0;
    if (!isC) {
        u32 info = s_info[p];
        k = R ? ((info >> 8) & 3) : (info & 3);
        int lp = s_loc[(R * NN + p) * 4 + d];
        u32 m = sel4(c[4 * R], c[4 * R + 1], c[4 * R + 2], c[4 * R + 3], k);
        int i = lp >> 2;
        u32 mask = (1u << (2 * i)) - 1u;
        slot = (u32)lp * (u32)SQ + (m & mask) + ((m >> 2) & ~mask);
    }
    u32 val[4];
#pragma unroll
    for (int t = 0; t < 4; t++) {
        const bool act = (t == k && !isC);
        const u32 code = c[4 * R + t];
#if FCACHE == 2
        // 2-way LRU per (tiling, tile) slot: (fk,fv) most recent, (fk2,fv2) the one before
        const u32 key = code | ((u32)tsel << 24);
        const int q = 4 * R + t;
        if (act) {
            val[t] = ldm<LDA>(A + slot);
        } else if (fk[q] == key) {
            val[t] = fv[q];
        } else {
            u32 nv;
            if (fk2[q] == key) nv = fv2[q];
            else nv = ldm<LDF>(F + code);
            fk2[q] = fk[q]; fv2[q] = fv[q];
            fk[q] = key; fv[q] = nv;
            val[t] = nv;
        }
#elif FCACHE
        const u32 key = code | ((u32)tsel << 24);
        if (act) {
            val[t] = ldm<LDA>(A + slot);
        } else if (fk[4 * R + t] == key) {
            val[t] = fv[4 * R + t];
        } else {
            val[t] = ldm<LDF>(F + code);
            fk[4 * R + t] = key;
            fv[4 * R + t] = val[t];
        }
#else
        const int* ptr = act ? (A + slot) : (F + code);
        val[t] = act ? ldm<LDA>(ptr) : ldm<LDF>(ptr);
#endif
    }
    u32 x = sel4(val[0], val[1], val[2], val[3], k);
    if ((x & 0xffffu) == 0) return dir;  // impossible for the center (free lo >= BASE)
    u32 orv = val[0] | val[1] | val[2] | val[3];
    if ((orv >> 16) == 0) return isC ? -1 : dir;
    int sum = 0, gain = -0x7fffffff;
#pragma unroll
    for (int t = 0; t < 4; t++) {
        int lo = (int)(val[t] & 0xffffu), hi = (int)(val[t] >> 16);
        sum += lo;
        gain = max(gain, hi - lo);
    }
    sum += gain - 4 * BASE + (isC ? 1 : 0);
    int res = sum / SCALE;  // C and Java both truncate toward zero
    return max(isC ? -1 : dir, res);
}

__device__ __forceinline__ void load_geo(u32* s_info, signed char* s_nbr, unsigned char* s_loc,
                                         const u32* gi, const signed char* gn, const unsigned char* gl) {
    for (int i = threadIdx.x; i < NN; i += blockDim.x) s_info[i] = gi[i];
    for (int i = threadIdx.x; i < 4 * NN; i += blockDim.x) s_nbr[i] = gn[i];
    for (int i = threadIdx.x; i < 8 * NN; i += blockDim.x) s_loc[i] = gl[i];
    __syncthreads();
}


#ifndef THRESH
#define THRESH 6
#endif
#ifndef SYM
#define SYM 0
#endif
// A decision frame is LR-symmetric iff no mirror was hit yet (h == 0) and the beam is on the middle
// column (odd n only): the beam entered at the middle top port and only crossed empty cells of that
// column, which is everything decided so far.  Its '/' child is then the mirror image of its '\' child.
// SYM=1 skips the '/' child (production); SYM=2 skips the '\\' child instead (test: must give the
// mirror-image tree, i.e. exactly the same node, cut and leaf counts as SYM=1).
#define SKIPC (SYM == 2 ? 1 : 2)
__device__ __forceinline__ bool symframe(u32 meta) {
    return SYM && ODD && (meta >> 12) == 0u && ((meta >> 6) & 63u) % NSIDE == NSIDE / 2;
}
#ifndef KMIN
#define KMIN 0
#endif
#define FULLM 0xffffffffu

#if WIN
#define SW(slot, w) s_stk[((slot) * 7 + (w)) * BLK + threadIdx.x]
#endif

extern "C" __global__ void __launch_bounds__(BLK)
search(const int* __restrict__ FP, const int* __restrict__ AP,
       const int* __restrict__ FH, const int* __restrict__ AH,
       const u32* __restrict__ gInfo, const signed char* __restrict__ gNbr,
       const unsigned char* __restrict__ gLoc,
       uint4* __restrict__ stk, int* __restrict__ sp,
       const uint4* __restrict__ jobs, int jobCount, int* __restrict__ jobTaken,
       int* __restrict__ best, u64* __restrict__ stats,
       uint4* __restrict__ rec, int* __restrict__ recH,
       int budget, int T, unsigned long long* __restrict__ prof) {
    __shared__ u32 s_info[NN];
    __shared__ signed char s_nbr[4 * NN];
    __shared__ unsigned char s_loc[8 * NN];
#if WIN
    __shared__ u32 s_stk[WIN * 7 * BLK];
#endif
    load_geo(s_info, s_nbr, s_loc, gInfo, gNbr, gLoc);
    const int tid = blockIdx.x * blockDim.x + threadIdx.x;  // T is a multiple of BLK: whole warps

    int s = sp[tid];
    uint4* my = stk + (size_t)tid * (MAXD * 2);  // 2 x uint4 per frame
    u32 nn = 0, nc = 0, nl = 0, nsk = 0;
    int B = *(volatile int*)best;
    int rh = recH[tid];
    u32 c[8];
#pragma unroll
    for (int t = 0; t < 8; t++) c[t] = 0;
    int cen = 0, p = 0, d = 0, h = 0;
    bool walking = false;  // lane holds a node whose corridor is (being) walked
    bool fresh = false;    // ... and that node has not been counted yet
    bool idle = false;     // no node, empty stack, empty job queue
#if WIN
    int wlo = s;  // frames [wlo, s) are in the shared-memory window
#endif
    u32 fk[8], fv[8], fk2[8], fv2[8];
#pragma unroll
    for (int t = 0; t < 8; t++) { fk[t] = fk2[t] = 0xFFFFFFFFu; fv[t] = fv2[t] = 0; }

    unsigned long long P0 = 0, P1 = 0, P2 = 0, P3 = 0, P4 = 0, P5 = 0, P6 = 0, P7 = 0;
    for (int it = 0; it < budget; it++) {
        const bool last = (it == budget - 1);
        __syncwarp();
        unsigned long long ta = clock64();
        // ---- (A) obtain a node -------------------------------------------------
        if (!walking && !idle) {
            for (;;) {
                if (s > 0) {
                    u32 w[8];
#if WIN
                    const int sl = (s - 1) & (WIN - 1);
                    if (wlo == s) {  // window empty: reload the top frame from global memory
                        uint4 a = my[2 * (s - 1)], b = my[2 * (s - 1) + 1];
                        SW(sl, 0) = a.x; SW(sl, 1) = a.y; SW(sl, 2) = a.z; SW(sl, 3) = a.w;
                        SW(sl, 4) = b.x; SW(sl, 5) = b.y; SW(sl, 6) = b.z;
                        wlo = s - 1;
                    }
                    w[6] = SW(sl, 6);
#else
                    const int fi = s - 1;
                    uint4 b = my[2 * fi + 1];
                    w[6] = b.z;
#endif
                    int child = w[6] & 3;
                    if (child == 3) {  // exhausted by a donation
                        s--;
#if WIN
                        if (wlo > s) wlo = s;
#endif
                        continue;
                    }
                    child++;
                    if (child == SKIPC && symframe(w[6])) { child++; nsk++; }  // skip the mirror-image child
                    if (child == 3) {  // last child: pop now
                        s--;
#if WIN
                        if (wlo > s) wlo = s;
#endif
                    } else {
#if WIN
                        SW(sl, 6) = (w[6] & ~3u) | (u32)child;
#else
                        my[2 * fi + 1].z = (w[6] & ~3u) | (u32)child;
#endif
                    }
#if WIN
#pragma unroll
                    for (int k = 0; k < 6; k++) w[k] = SW(sl, k);
#else
                    uint4 a = my[2 * fi];
                    w[0] = a.x; w[1] = a.y; w[2] = a.z; w[3] = a.w; w[4] = b.x; w[5] = b.y;
#endif
                    unpackf(w, c, p, d, cen, h);
                    int v = child == 1 ? 2 : (child == 2 ? 3 : 1);  // Bolt order: \ / empty
                    assignc(c, cen, s_info[p], v);
                    walking = true;
                } else {
                    int k = atomicAdd(jobTaken, 1);
                    if (k < jobCount) {
                        uint4 a = jobs[2 * k], b = jobs[2 * k + 1];
                        u32 w[8] = {a.x, a.y, a.z, a.w, b.x, b.y, b.z, b.w};
                        unpackf(w, c, p, d, cen, h);
                        walking = true;
                    } else {
                        idle = true;  // nothing left for this lane in this launch
                    }
                }
                break;
            }
            fresh = walking;
        }
        if (fresh) { nn++; fresh = false; }
        __syncwarp();
        unsigned long long tb = clock64();
        P0 += tb - ta;
        P6 += __popc(__ballot_sync(FULLM, walking));
        // ---- (B) corridor stepping (warp-synchronous) ------------------------------
        int status = 0;  // 1 = decision (unknown cell), 2 = exited
        for (int k = 0;; k++) {
            P4 += 1; P5 += __popc(__ballot_sync(FULLM, walking));
            if (walking) {
                u32 info = s_info[p];
                int v = getv(c, cen, info);
                if (v == 0) {
                    walking = false; status = 1;
                } else {
                    d ^= (0xD8 >> (2 * v)) & 3;  // shifts: empty 2, backslash 1, slash 3
                    if (v != 1) { flipc(c, cen, info); h++; }
                    int np = s_nbr[p * 4 + d];
                    if (np < 0) { walking = false; status = 2; }
                    else { p = np; d ^= 2; }
                }
            }
            const unsigned m = __ballot_sync(FULLM, walking);
            if (m == 0) break;
            if (!last && k >= KMIN && __popc(m) <= THRESH) break;
        }
        __syncwarp();
        unsigned long long tc = clock64();
        P1 += tc - tb;
        // ---- (C) leaf ---------------------------------------------------------------
        if (status == 2) {
            nl++;
            if (h > B) { int old = atomicMax(best, h); B = max(old, h); }
            if (h > rh) {  // record final state; host reverse-simulates the board
                rh = h;
                u32 w[8];
                packf(w, c, metaw(p, d, cen, h, 0));
                rec[2 * tid] = make_uint4(w[0], w[1], w[2], w[3]);
                rec[2 * tid + 1] = make_uint4(w[4], w[5], w[6], w[7]);
            }
        }
        __syncwarp();
        unsigned long long td = clock64();
        P2 += td - tc;
        P7 += __popc(__ballot_sync(FULLM, status == 1));
        // ---- (D) bound test and push ---------------------------------------------------
        if (status == 1) {
            if ((nn & 255) == 0) B = max(B, *(volatile int*)best);
            const int tsel = (HOLLOW && cen == 1) ? 1 : 0;
            const int* F = tsel ? FH : FP;
            const int* A = tsel ? AH : AP;
            const int dir = tsel ? DIRH : DIRP;
            bool cut = h + boundr<0>(c, cen, p, d, tsel, F, A, dir, s_info, s_loc, fk, fv, fk2, fv2) <= B;
            if (ODD && !cut) cut = h + boundr<1>(c, cen, p, d, tsel, F, A, dir, s_info, s_loc, fk, fv, fk2, fv2) <= B;
            if (cut) {
                nc++;
            } else {
                u32 w[8];
                packf(w, c, metaw(p, d, cen, h, FASTCHILD ? 1 : 0));
#if WIN
                if (s - wlo == WIN) {  // window full: spill its oldest frame to global memory
                    const int so = wlo & (WIN - 1);
                    my[2 * wlo] = make_uint4(SW(so, 0), SW(so, 1), SW(so, 2), SW(so, 3));
                    my[2 * wlo + 1] = make_uint4(SW(so, 4), SW(so, 5), SW(so, 6), 0u);
                    wlo++;
                }
                const int sl = s & (WIN - 1);
#pragma unroll
                for (int k = 0; k < 7; k++) SW(sl, k) = w[k];
#else
                my[2 * s] = make_uint4(w[0], w[1], w[2], w[3]);
                my[2 * s + 1] = make_uint4(w[4], w[5], w[6], w[7]);
#endif
                s++;
#if FASTCHILD
                assignc(c, cen, s_info[p], 2);  // child 1 = backslash, straight from registers
                walking = true; fresh = true;
#endif
            }
        }
        __syncwarp();
        P3 += clock64() - td;
        if (__all_sync(FULLM, idle)) break;
    }
    if ((threadIdx.x & 31) == 0) {
        atomicAdd(&prof[0], P0); atomicAdd(&prof[1], P1); atomicAdd(&prof[2], P2); atomicAdd(&prof[3], P3);
        atomicAdd(&prof[4], P4); atomicAdd(&prof[5], P5); atomicAdd(&prof[6], P6); atomicAdd(&prof[7], P7);
    }
    // A lane can only still be walking here if it took child 1 in the very last iteration
    // (the last iteration walks every corridor to its end).  Give that child back to its frame.
    if (walking) {
#if WIN
        const int sl = (s - 1) & (WIN - 1);
        SW(sl, 6) = SW(sl, 6) & ~3u;
#else
        my[2 * (s - 1) + 1].z &= ~3u;
#endif
    }
#if WIN
    // flush the window so the global stack is complete (split kernel / checkpoint / next launch)
    for (int f = wlo; f < s; f++) {
        const int sl = f & (WIN - 1);
        my[2 * f] = make_uint4(SW(sl, 0), SW(sl, 1), SW(sl, 2), SW(sl, 3));
        my[2 * f + 1] = make_uint4(SW(sl, 4), SW(sl, 5), SW(sl, 6), 0u);
    }
#endif
    sp[tid] = s;
    stats[4 * tid] += nn;
    stats[4 * tid + 1] += nc;
    stats[4 * tid + 2] += nl;
    stats[4 * tid + 3] += nsk;
    recH[tid] = rh;
}

// Donate the remaining children of each active thread's shallowest open frame.
extern "C" __global__ void __launch_bounds__(BLK)
split(uint4* __restrict__ stk, const int* __restrict__ sp, uint4* __restrict__ jobs,
      int* __restrict__ jobCount, const u32* __restrict__ gInfo, int T, int minDepthLeft,
      u64* __restrict__ stats) {
    int tid = blockIdx.x * blockDim.x + threadIdx.x;
    if (tid >= T) return;
    int s = sp[tid];
    if (s == 0) return;
    uint4* my = stk + (size_t)tid * (MAXD * 2);
    int f = 0, child = 3;
    for (; f < s; f++) {
        child = my[2 * f + 1].z & 3;
        if (child < 3) break;
    }
    if (f == s) return;
    // keep the thread's own last open frame unless it is shallow enough to share
    if (f == s - 1 && child > 0 && minDepthLeft > 0) return;
    uint4 a = my[2 * f], b = my[2 * f + 1];
    const bool sym = symframe(b.z);
    int rem = 3 - child - ((sym && child < SKIPC) ? 1 : 0);
    int k = atomicAdd(jobCount, rem);
    u32 w[8] = {a.x, a.y, a.z, a.w, b.x, b.y, b.z, b.w};
    u32 c[8];
    int p, d, cen0, h;
    unpackf(w, c, p, d, cen0, h);
    u32 info = gInfo[p];
    for (int cc = child + 1; cc <= 3; cc++) {
        if (cc == SKIPC && sym) { stats[4 * tid + 3] += 1; continue; }  // mirror-image child
        u32 cc8[8];
#pragma unroll
        for (int t = 0; t < 8; t++) cc8[t] = c[t];
        int cen = cen0;
        int v = cc == 1 ? 2 : (cc == 2 ? 3 : 1);
        assignc(cc8, cen, info, v);
        u32 o[8];
        packf(o, cc8, metaw(p, d, cen, h, 0));
        jobs[2 * k] = make_uint4(o[0], o[1], o[2], o[3]);
        jobs[2 * k + 1] = make_uint4(o[4], o[5], o[6], o[7]);
        k++;
    }
    my[2 * f + 1].z = b.z | 3u;
}
