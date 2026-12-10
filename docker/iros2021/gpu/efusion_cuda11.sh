#!/bin/sh
# ElasticFusion (bbodin fork, cloned by `make efusion`) on CUDA >= 9 / sm_86:
# warp shuffles without a mask (__shfl_down) were removed for sm_70+ -> map to __shfl_down_sync.
set -e
D=${1:-benchmarks/efusion/src/original}
f=$D/Core/src/Cuda/reduce.cu
grep -q "replication patch" "$f" || sed -i '0,/^#if __CUDA_ARCH__ < 350/s//#if defined(__CUDA_ARCH__) \&\& __CUDA_ARCH__ >= 300 \/\/ [replication patch]\n#define __shfl_down(...) __shfl_down_sync(0xffffffff, __VA_ARGS__)\n#endif\n\n#if __CUDA_ARCH__ < 350/' "$f"
grep -n -A2 "replication patch" "$f"
