// GPU branch-and-bound for OEIS A350155 (flipping mirrors), Round-3 "Hollow" bound.
// One CUDA thread = one persistent iterative DFS over a subtree.  The bound is a
// line-by-line port of proof_astra/Bolt.fast + Hollow.use, using the identical
// Gale.Table arrays dumped by java/TableDump.java.
//
// Compile-time macros (supplied by gpu_bnb.py):
//   NN      number of cells n*n            CENTER  center cell index or -1
//   ODD     1 if n is odd (two tilings)    HOLLOW  1 to use the empty-center table
//   SQ      states/4 (any-table block)     SCALE   1 (even) or 2 (odd)
//   DIRP    plain table direct cap         DIRH    hollow table direct cap
//   MAXD    max stack depth (= NN)         BLK     threads per block
//
// State of a node: c[0..3] = tiling-0 tile codes, c[4..7] = tiling-1 tile codes
// (2 bits per cell, Gale encoding incl. mirror relabelling), cen = center value,
// p = cell, d = incoming port (0=U,1=R,2=D,3=L), h = hits so far.
// Cell values: 0 unknown, 1 empty, 2 backslash, 3 slash.
// Frame / job layout: 3 x uint4 = {c0..c3}, {c4..c7}, {meta, h, 0, 0}
//   meta = p | d<<6 | cen<<8 | child<<10   (child = number of children taken)

typedef unsigned int u32;
typedef unsigned long long u64;
#define BASE 4096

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

// Port of Bolt.fast(p,d,r,tab).  R = tiling (compile-time).
template <int R>
__device__ __forceinline__ int boundr(const u32* c, int cen, int p, int d,
                                      const int* __restrict__ F, const int* __restrict__ A, int dir,
                                      const u32* s_info, const unsigned char* s_loc,
                                      u32* ck, u32* cvv) {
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
#if TCACHE
        // free-table value of an unchanged tile code is reused (key = code, table)
        if (!act && ck[4 * R + t] == c[4 * R + t]) { val[t] = cvv[4 * R + t]; continue; }
#endif
        const int* ptr = act ? (A + slot) : (F + c[4 * R + t]);
        val[t] = (u32)__ldg(ptr);
#if TCACHE
        if (!act) { ck[4 * R + t] = c[4 * R + t]; cvv[4 * R + t] = val[t]; }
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

extern "C" __global__ void __launch_bounds__(BLK)
search(const int* __restrict__ FP, const int* __restrict__ AP,
       const int* __restrict__ FH, const int* __restrict__ AH,
       const u32* __restrict__ gInfo, const signed char* __restrict__ gNbr,
       const unsigned char* __restrict__ gLoc,
       uint4* __restrict__ stk, int* __restrict__ sp,
       const uint4* __restrict__ jobs, int jobCount, int* __restrict__ jobTaken,
       int* __restrict__ best, u64* __restrict__ stats,
       uint4* __restrict__ rec, int* __restrict__ recH,
       int budget, int T) {
    __shared__ u32 s_info[NN];
    __shared__ signed char s_nbr[4 * NN];
    __shared__ unsigned char s_loc[8 * NN];
    load_geo(s_info, s_nbr, s_loc, gInfo, gNbr, gLoc);
    int tid = blockIdx.x * blockDim.x + threadIdx.x;
    if (tid >= T) return;

    int s = sp[tid];
    uint4* my = stk + (size_t)tid * (MAXD * 3);
    u64 nn = 0, nc = 0, nl = 0;
    int B = *(volatile int*)best;
    int rh = recH[tid];
    u32 c[8];
    int cen = 0, p = 0, d = 0, h = 0;
    bool have = false;  // FASTCHILD: first child already in registers
    u32 ck[8], cvv[8];  // TCACHE keys/values
    int cacheTab = 0;
#pragma unroll
    for (int t = 0; t < 8; t++) { ck[t] = 0xFFFFFFFFu; cvv[t] = 0; }

    for (int it = 0; it < budget; it++) {
        // ---- obtain the next node -------------------------------------------
        if (have) {
            have = false;
        } else if (s > 0) {
            uint4* fr = my + (s - 1) * 3;
            uint4 m2 = fr[2];
            u32 meta = m2.x;
            int child = (meta >> 10) & 3;
            if (child == 3) { s--; continue; }  // exhausted by a donation
            child++;
            if (child == 3) s--;                // last child: pop now
            else { m2.x = (meta & ~(3u << 10)) | ((u32)child << 10); fr[2] = m2; }
            uint4 a = fr[0], b = fr[1];
            c[0] = a.x; c[1] = a.y; c[2] = a.z; c[3] = a.w;
            c[4] = b.x; c[5] = b.y; c[6] = b.z; c[7] = b.w;
            p = meta & 63; d = (meta >> 6) & 3; cen = (meta >> 8) & 3; h = (int)m2.y;
            // Bolt order: backslash, slash, empty
            int v = child == 1 ? 2 : (child == 2 ? 3 : 1);
            assignc(c, cen, s_info[p], v);
        } else {
            int k = atomicAdd(jobTaken, 1);
            if (k >= jobCount) break;  // idle until the host refills the queue
            uint4 a = jobs[3 * k], b = jobs[3 * k + 1], m2 = jobs[3 * k + 2];
            c[0] = a.x; c[1] = a.y; c[2] = a.z; c[3] = a.w;
            c[4] = b.x; c[5] = b.y; c[6] = b.z; c[7] = b.w;
            p = m2.x & 63; d = (m2.x >> 6) & 3; cen = (m2.x >> 8) & 3; h = (int)m2.y;
        }
        // ---- process the node: deterministic corridor ----------------------
        nn++;
        bool exited = false;
        for (;;) {
            u32 info = s_info[p];
            int v = getv(c, cen, info);
            if (v == 0) break;
            d ^= (0xD8 >> (2 * v)) & 3;  // shifts: empty 2, backslash 1, slash 3
            if (v != 1) { flipc(c, cen, info); h++; }
            int np = s_nbr[p * 4 + d];
            if (np < 0) { exited = true; break; }
            p = np; d ^= 2;
        }
        if (exited) {
            nl++;
            if (h > B) { int old = atomicMax(best, h); B = max(old, h); }
            if (h > rh) {  // record final state; host reverse-simulates the board
                rh = h;
                rec[3 * tid] = make_uint4(c[0], c[1], c[2], c[3]);
                rec[3 * tid + 1] = make_uint4(c[4], c[5], c[6], c[7]);
                rec[3 * tid + 2] = make_uint4((u32)p | ((u32)d << 6) | ((u32)cen << 8), (u32)h, 0u, 0u);
            }
            continue;
        }
        if ((nn & 255) == 0) B = max(B, *(volatile int*)best);
        // ---- bound test (Hollow.fast on tiling 0, then tiling 1) -------------
        const int* F = FP; const int* A = AP; int dir = DIRP;
        int tabSel = (HOLLOW && cen == 1) ? 1 : 0;
        if (tabSel) { F = FH; A = AH; dir = DIRH; }
#if TCACHE
        if (tabSel != cacheTab) {
            cacheTab = tabSel;
#pragma unroll
            for (int t = 0; t < 8; t++) ck[t] = 0xFFFFFFFFu;
        }
#endif
#if BOTHT
        int u0 = boundr<0>(c, cen, p, d, F, A, dir, s_info, s_loc, ck, cvv);
        int u1 = ODD ? boundr<1>(c, cen, p, d, F, A, dir, s_info, s_loc, ck, cvv) : u0;
        bool cut = h + min(u0, u1) <= B;
#else
        bool cut = h + boundr<0>(c, cen, p, d, F, A, dir, s_info, s_loc, ck, cvv) <= B;
        if (ODD && !cut) cut = h + boundr<1>(c, cen, p, d, F, A, dir, s_info, s_loc, ck, cvv) <= B;
#endif
        if (cut) { nc++; continue; }
        // ---- push a decision frame (children assigned lazily on pop) --------
        uint4* fr = my + s * 3;
        fr[0] = make_uint4(c[0], c[1], c[2], c[3]);
        fr[1] = make_uint4(c[4], c[5], c[6], c[7]);
        u32 meta = (u32)p | ((u32)d << 6) | ((u32)cen << 8);
        if (FASTCHILD && it + 1 < budget) {
            // take child 1 (backslash) immediately, without a stack round trip
            fr[2] = make_uint4(meta | (1u << 10), (u32)h, 0u, 0u);
            s++;
            assignc(c, cen, s_info[p], 2);
            have = true;
        } else {
            fr[2] = make_uint4(meta, (u32)h, 0u, 0u);
            s++;
        }
    }
    sp[tid] = s;
    stats[3 * tid] += nn;
    stats[3 * tid + 1] += nc;
    stats[3 * tid + 2] += nl;
    recH[tid] = rh;
}

// Donate the remaining children of each active thread's shallowest open frame.
extern "C" __global__ void __launch_bounds__(BLK)
split(uint4* __restrict__ stk, const int* __restrict__ sp, uint4* __restrict__ jobs,
      int* __restrict__ jobCount, const u32* __restrict__ gInfo, int T, int minDepthLeft) {
    int tid = blockIdx.x * blockDim.x + threadIdx.x;
    if (tid >= T) return;
    int s = sp[tid];
    if (s == 0) return;
    uint4* my = stk + (size_t)tid * (MAXD * 3);
    int f = 0, child = 3;
    for (; f < s; f++) {
        child = (my[f * 3 + 2].x >> 10) & 3;
        if (child < 3) break;
    }
    if (f == s) return;
    // keep the thread's own last open frame unless it is shallow enough to share
    if (f == s - 1 && child > 0 && minDepthLeft > 0) return;
    int rem = 3 - child;
    int k = atomicAdd(jobCount, rem);
    uint4 a = my[f * 3], b = my[f * 3 + 1], m2 = my[f * 3 + 2];
    u32 meta = m2.x;
    int p = meta & 63;
    u32 info = gInfo[p];
    for (int cc = child + 1; cc <= 3; cc++) {
        u32 c[8] = {a.x, a.y, a.z, a.w, b.x, b.y, b.z, b.w};
        int cen = (meta >> 8) & 3;
        int v = cc == 1 ? 2 : (cc == 2 ? 3 : 1);
        assignc(c, cen, info, v);
        u32 nm = (meta & 0xFFu) | ((u32)cen << 8);
        jobs[3 * k] = make_uint4(c[0], c[1], c[2], c[3]);
        jobs[3 * k + 1] = make_uint4(c[4], c[5], c[6], c[7]);
        jobs[3 * k + 2] = make_uint4(nm, m2.y, 0u, 0u);
        k++;
    }
    m2.x = meta | (3u << 10);
    my[f * 3 + 2] = m2;
}
