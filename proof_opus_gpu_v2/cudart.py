"""Minimal CUDA plumbing (no nvcc): NVRTC from torch/lib + driver API via ctypes.

Same approach as proof_opus_gpu/gpu_bnb.py (whose Cuda class this mirrors), kept separate so
proof_opus_gpu/ stays untouched.
"""
import ctypes
from pathlib import Path

import numpy as np
import torch


class Cuda:
    def __init__(self):
        torch.zeros(1, device="cuda")  # create/bind the primary context
        lib = Path(torch.__file__).parent / "lib"
        cands = sorted(c for c in lib.glob("nvrtc64_*.dll") if ".alt." not in c.name)
        self.nvrtc = ctypes.WinDLL(str(cands[0]))
        self.cu = ctypes.WinDLL("nvcuda.dll")
        ctx = ctypes.c_void_p()
        self._chk(self.cu.cuCtxGetCurrent(ctypes.byref(ctx)), "cuCtxGetCurrent")
        if not ctx.value:
            raise RuntimeError("no current CUDA context")
        self.mods = []

    @staticmethod
    def _chk(r, what):
        if r != 0:
            raise RuntimeError(f"{what} failed with code {r}")

    def compile(self, src, opts, name=b"kernel.cu"):
        prog = ctypes.c_void_p()
        self._chk(self.nvrtc.nvrtcCreateProgram(ctypes.byref(prog), src.encode(), name, 0, None, None),
                  "nvrtcCreateProgram")
        copts = (ctypes.c_char_p * len(opts))(*[o.encode() for o in opts])
        r = self.nvrtc.nvrtcCompileProgram(prog, len(opts), copts)
        sz = ctypes.c_size_t()
        self.nvrtc.nvrtcGetProgramLogSize(prog, ctypes.byref(sz))
        log = ctypes.create_string_buffer(sz.value)
        self.nvrtc.nvrtcGetProgramLog(prog, log)
        if r != 0:
            raise RuntimeError("NVRTC compile failed:\n" + log.value.decode(errors="replace"))
        self._chk(self.nvrtc.nvrtcGetCUBINSize(prog, ctypes.byref(sz)), "nvrtcGetCUBINSize")
        cubin = ctypes.create_string_buffer(sz.value)
        self._chk(self.nvrtc.nvrtcGetCUBIN(prog, cubin), "nvrtcGetCUBIN")
        mod = ctypes.c_void_p()
        self._chk(self.cu.cuModuleLoadData(ctypes.byref(mod), cubin), "cuModuleLoadData")
        self.mods.append((mod, cubin))
        return mod, log.value.decode(errors="replace")

    def func(self, mod, name):
        f = ctypes.c_void_p()
        self._chk(self.cu.cuModuleGetFunction(ctypes.byref(f), mod, name.encode()), "cuModuleGetFunction")
        return f

    def attr(self, f, a):
        v = ctypes.c_int()
        self._chk(self.cu.cuFuncGetAttribute(ctypes.byref(v), a, f), "cuFuncGetAttribute")
        return v.value

    def set_attr(self, f, a, val):
        self._chk(self.cu.cuFuncSetAttribute(f, a, val), "cuFuncSetAttribute")

    def launch(self, f, grid, block, args, shmem=0):
        cargs = []
        for a in args:
            if isinstance(a, torch.Tensor):
                cargs.append(ctypes.c_uint64(a.data_ptr()))
            elif isinstance(a, (int, np.integer)):
                cargs.append(ctypes.c_int(int(a)))
            else:
                raise TypeError(type(a))
        ptrs = (ctypes.c_void_p * len(cargs))(*[ctypes.cast(ctypes.pointer(x), ctypes.c_void_p) for x in cargs])
        self._chk(self.cu.cuLaunchKernel(f, grid, 1, 1, block, 1, 1, shmem, None, ptrs, None), "cuLaunchKernel")
