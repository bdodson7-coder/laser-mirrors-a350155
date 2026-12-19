// PROFILING copy of the baseline kernel (proof_opus_gpu/kernel.cu) with clock64 phase counters.
// Not used for proofs.  Phase timers are per-lane (a diverged lane waits, so it measures warp time).
typedef unsigned int u32;
typedef unsigned long long u64;
#define BASE 4096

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
template <int R>
__device__ __forceinline__ int boundr(const u32* c, int cen, int p, int d,
                                      const int* __restrict__ F, const int* __restrict__ A, int dir,
                                      const u32* s_info, const unsigned char* s_loc) {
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
        const int* ptr = act ? (A + slot) : (F + c[4 * R + t]);
#if NOMEM
        val[t] = (u32)(BASE + 300 + ((ptr - F) & 7)) | ((u32)(BASE + 300) << 16);
#else
        val[t] = (u32)__ldg(ptr);
#endif
    }
#if EXTRA
    {
        u32 acc = 0;
#pragma unroll
        for (int e = 0; e < EXTRA; e++) {
            u32 a2 = (slot * 2654435761u + (u32)e * 40503u + c[4 * R + e % 4]) & ((1u << 27) - 1u);
            acc ^= (u32)__ldg(A + a2);
        }
        if (acc == 0x7fffabcdu) val[0] ^= 1u;  // never true in practice; keeps loads alive
    }
#endif
    u32 x = sel4(val[0], val[1], val[2], val[3], k);
    if ((x & 0xffffu) == 0) return dir;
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
    int res = sum / SCALE;
    return max(isC ? -1 : dir, res);
}

__device__ __forceinline__ void load_geo(u32* s_info, signed char* s_nbr, unsigned char* s_loc,
                                         const u32* gi, const signed char* gn, const unsigned char* gl) {
    for (int i = threadIdx.x; i < NN; i += blockDim.x) s_info[i] = gi[i];
    for (int i = threadIdx.x; i < 4 * NN; i += blockDim.x) s_nbr[i] = gn[i];
    for (int i = threadIdx.x; i < 8 * NN; i += blockDim.x) s_loc[i] = gl[i];
    __syncthreads();
}

// prof layout per thread (16 x u64):
// 0 cyc_pop 1 cyc_cor 2 cyc_b0 3 cyc_b1 4 cyc_push 5 steps 6 nb0 7 nb1 8 warpMaxStepsSum(lane0 only)
// 9 hitsteps 10 iters 11 cyc_total 12 depth_sum(at node) 13 leaf_steps 14 corr_steps_internal
extern "C" __global__ void __launch_bounds__(BLK)
search(const int* __restrict__ FP, const int* __restrict__ AP,
       const int* __restrict__ FH, const int* __restrict__ AH,
       const u32* __restrict__ gInfo, const signed char* __restrict__ gNbr,
       const unsigned char* __restrict__ gLoc,
       uint4* __restrict__ stk, int* __restrict__ sp,
       const uint4* __restrict__ jobs, int jobCount, int* __restrict__ jobTaken,
       int* __restrict__ best, u64* __restrict__ stats,
       uint4* __restrict__ rec, int* __restrict__ recH,
       int budget, int T, u64* __restrict__ prof) {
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
    u64 P[16];
#pragma unroll
    for (int i = 0; i < 16; i++) P[i] = 0;
    const int WS[6] = {1, 2, 3, 4, 6, 8};
    int wlo[6];
    u64 spill[6], reload[6];
#pragma unroll
    for (int i = 0; i < 6; i++) { wlo[i] = s; spill[i] = 0; reload[i] = 0; }
    u64 tstart = clock64();
    for (int it = 0; it < budget; it++) {
        u64 t0 = clock64();
        P[10]++;
        if (s > 0) {
#pragma unroll
            for (int i = 0; i < 6; i++) if (s - 1 < wlo[i]) { reload[i]++; wlo[i] = s - 1; }
            uint4* fr = my + (s - 1) * 3;
            uint4 m2 = fr[2];
            u32 meta = m2.x;
            int child = (meta >> 10) & 3;
            if (child == 3) { s--; continue; }
            child++;
            if (child == 3) s--;
            else { m2.x = (meta & ~(3u << 10)) | ((u32)child << 10); fr[2] = m2; }
            uint4 a = fr[0], b = fr[1];
            c[0] = a.x; c[1] = a.y; c[2] = a.z; c[3] = a.w;
            c[4] = b.x; c[5] = b.y; c[6] = b.z; c[7] = b.w;
            p = meta & 63; d = (meta >> 6) & 3; cen = (meta >> 8) & 3; h = (int)m2.y;
            int v = child == 1 ? 2 : (child == 2 ? 3 : 1);
            assignc(c, cen, s_info[p], v);
        } else {
            int k = atomicAdd(jobTaken, 1);
            if (k >= jobCount) break;
            uint4 a = jobs[3 * k], b = jobs[3 * k + 1], m2 = jobs[3 * k + 2];
            c[0] = a.x; c[1] = a.y; c[2] = a.z; c[3] = a.w;
            c[4] = b.x; c[5] = b.y; c[6] = b.z; c[7] = b.w;
            p = m2.x & 63; d = (m2.x >> 6) & 3; cen = (m2.x >> 8) & 3; h = (int)m2.y;
        }
        u64 t1 = clock64();
        P[0] += t1 - t0;
        P[12] += s;
        nn++;
        bool exited = false;
        int steps = 0, h0 = h;
        for (;;) {
            u32 info = s_info[p];
            int v = getv(c, cen, info);
            if (v == 0) break;
            steps++;
            d ^= (0xD8 >> (2 * v)) & 3;
            if (v != 1) { flipc(c, cen, info); h++; }
            int np = s_nbr[p * 4 + d];
            if (np < 0) { exited = true; break; }
            p = np; d ^= 2;
        }
        u64 t2 = clock64();
        P[1] += t2 - t1;
        P[5] += steps;
        P[9] += h - h0;
        {
            unsigned am = __activemask();
            int wm = __reduce_max_sync(am, steps);
            if ((threadIdx.x & 31) == (__ffs(am) - 1)) P[8] += wm;
        }
        if (exited) {
            P[13] += steps;
            nl++;
            if (h > B) { int old = atomicMax(best, h); B = max(old, h); }
            if (h > rh) {
                rh = h;
                rec[3 * tid] = make_uint4(c[0], c[1], c[2], c[3]);
                rec[3 * tid + 1] = make_uint4(c[4], c[5], c[6], c[7]);
                rec[3 * tid + 2] = make_uint4((u32)p | ((u32)d << 6) | ((u32)cen << 8), (u32)h, 0u, 0u);
            }
            continue;
        }
        P[14] += steps;
        if ((nn & 255) == 0) B = max(B, *(volatile int*)best);
        const int* F = FP; const int* A = AP; int dir = DIRP;
        int tabSel = (HOLLOW && cen == 1) ? 1 : 0;
        if (tabSel) { F = FH; A = AH; dir = DIRH; }
        P[6]++;
        bool cut = h + boundr<0>(c, cen, p, d, F, A, dir, s_info, s_loc) <= B;
        u64 t3 = clock64();
        P[2] += t3 - t2;
        if (ODD && !cut) {
            P[7]++;
            cut = h + boundr<1>(c, cen, p, d, F, A, dir, s_info, s_loc) <= B;
            u64 t4 = clock64();
            P[3] += t4 - t3;
            t3 = t4;
        }
        if (cut) { nc++; continue; }
        uint4* fr = my + s * 3;
        fr[0] = make_uint4(c[0], c[1], c[2], c[3]);
        fr[1] = make_uint4(c[4], c[5], c[6], c[7]);
        u32 meta = (u32)p | ((u32)d << 6) | ((u32)cen << 8);
        fr[2] = make_uint4(meta, (u32)h, 0u, 0u);
#pragma unroll
        for (int i = 0; i < 6; i++) { if (wlo[i] > s) wlo[i] = s; if (s - wlo[i] >= WS[i]) { spill[i]++; wlo[i]++; } }
        s++;
        P[4] += clock64() - t3;
    }
    P[11] += clock64() - tstart;
    sp[tid] = s;
    stats[3 * tid] += nn;
    stats[3 * tid + 1] += nc;
    stats[3 * tid + 2] += nl;
    recH[tid] = rh;
#pragma unroll
    for (int i = 0; i < 16; i++) prof[16 * (size_t)tid + i] += P[i];
#pragma unroll
    for (int i = 0; i < 6; i++) { prof[16 * (size_t)T + 12 * (size_t)tid + i] += spill[i]; prof[16 * (size_t)T + 12 * (size_t)tid + 6 + i] += reload[i]; }
}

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
