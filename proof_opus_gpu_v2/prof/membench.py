"""Random-gather throughput micro-benchmark on the RTX 3060 Ti (4-byte loads, uniformly random)."""
import sys, time
from pathlib import Path
import torch
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from cudart import Cuda  # noqa: E402

SRC = r"""
typedef unsigned int u32;
extern "C" __global__ void gather(const int* __restrict__ A, u32 mask, int iters, int ilp, u32* out) {
    u32 x = blockIdx.x * blockDim.x + threadIdx.x;
    u32 s[8];
    for (int k = 0; k < 8; k++) s[k] = x * 2654435761u + k * 97u + 12345u;
    u32 acc = 0;
    for (int i = 0; i < iters; i++) {
        #pragma unroll
        for (int k = 0; k < 8; k++) {
            if (k < ilp) {
                s[k] = s[k] * 1664525u + 1013904223u;
                acc += (u32)__ldg(A + ((s[k] >> 3) & mask));
            }
        }
    }
    if (acc == 0x12345678u) out[0] = acc;
}
extern "C" __global__ void gather_dep(const int* __restrict__ A, u32 mask, int iters, int ilp, u32* out) {
    // dependent chains: next address depends on loaded value (latency-bound per chain)
    u32 x = blockIdx.x * blockDim.x + threadIdx.x;
    u32 s[8];
    for (int k = 0; k < 8; k++) s[k] = x * 2654435761u + k * 97u + 12345u;
    for (int i = 0; i < iters; i++) {
        #pragma unroll
        for (int k = 0; k < 8; k++) {
            if (k < ilp) {
                u32 v = (u32)__ldg(A + ((s[k] >> 3) & mask));
                s[k] = (s[k] ^ v) * 1664525u + 1013904223u;
            }
        }
    }
    u32 acc = 0;
    for (int k = 0; k < 8; k++) acc += s[k];
    if (acc == 0x12345678u) out[0] = acc;
}
"""


def main():
    cuda = Cuda()
    mod, _ = cuda.compile(SRC, ["--gpu-architecture=sm_86", "--std=c++17"])
    fg, fd = cuda.func(mod, "gather"), cuda.func(mod, "gather_dep")
    out = torch.zeros(4, dtype=torch.int32, device="cuda")
    big = torch.randint(0, 1 << 30, (420 * 1024 * 1024,), dtype=torch.int32, device="cuda")  # 1.64 GiB
    for name, f in [("indep", fg), ("dep", fd)]:
        for mb in [2, 16, 64, 768, 1600]:
            n = mb * 1024 * 1024 // 4
            mask = (1 << (n.bit_length() - 1)) - 1
            for ilp in ([1, 4] if name == "indep" else [1, 2, 4]):
                for threads in [65536, 131072]:
                    iters = 200
                    block = 256
                    grid = threads // block
                    cuda.launch(f, grid, block, [big, mask, 10, ilp, out])
                    torch.cuda.synchronize()
                    t = time.perf_counter()
                    cuda.launch(f, grid, block, [big, mask, iters, ilp, out])
                    torch.cuda.synchronize()
                    dt = time.perf_counter() - t
                    loads = threads * iters * ilp
                    print(f"{name:5s} table={mb:5d}MB ilp={ilp} threads={threads:7d}: {loads/dt/1e9:6.2f} G loads/s "
                          f"({loads*32/dt/1e9:6.1f} GB/s of 32B sectors)", flush=True)


if __name__ == "__main__":
    main()
