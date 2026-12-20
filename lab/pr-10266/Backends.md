# Backend build record

All production sources in these builds are from [PR #10266](https://github.com/Niko1221/Strata/pull/10266) at `423943b60bfdeb528a0eed41f30a4675ba96dafd`. No P0 patch is part of these binaries. The local Windows build and measurements are in [CUDA-reproduction.md](CUDA-reproduction.md). The instructions below use shell variables for local directories. SDK packages were unpacked in the test area, with process-local search paths. These are Linux x86-64 builds in WSL2 Ubuntu 26.04.1 on an NVIDIA laptop. The AMD GPU target is cross-compiled. SYCL uses runtime device compilation. Neither build was run on its target GPU.

## HIP

ROCm 7.2.4, AMD clang 22, GNU C++ 15.2, CMake 4.2.3 and Ninja. The upstream [backend workflow](https://github.com/Niko1221/Strata/blob/423943b60bfdeb528a0eed41f30a4675ba96dafd/.github/workflows/backends.yml) uses the same ROCm release. The target was narrowed to gfx1100. This does not cover gfx1201.

```sh
cmake -S checksrc/engine --preset hip-compile -B build72 \
  -DCMAKE_HIP_COMPILER=$ROCM_PATH/llvm/bin/clang++ \
  -DCMAKE_HIP_COMPILER_ROCM_ROOT=$ROCM_PATH \
  -DCMAKE_PREFIX_PATH=$ROCM_PATH -DCMAKE_HIP_ARCHITECTURES=gfx1100
cmake --build build72 --target strata --parallel 2
```

The first attempt with ROCm 6.4.3 failed in `gemm.cu` on hipBLAS symbols and datatypes. With 7.2.4 but without hipBLASLt, the same translation unit failed on `try_hipblaslt_bf16_out`. Adding the matching hipBLASLt development and runtime packages and rocSOLVER, reconfiguring, and building the same sources succeeded. The initial link used one worker for most objects and two on the final incremental build. I added the bundled rocRoller library for the loader check. Final `ldd` showed no missing shared libraries in that environment. No SDK changes were made on the system search path.

## SYCL

Intel oneAPI compiler 2026.1.1 and oneMKL 2026.1.0. The release configuration uses the workflow's source directory, target, parity and IQ flags. Compiler caching was omitted.

```sh
export CPATH=$MKLROOT/include
export LIBRARY_PATH=$MKLROOT/lib
export LD_LIBRARY_PATH=$MKLROOT/lib:$LD_LIBRARY_PATH
cmake -S checksrc/engine/sycl -B build-mkl -G Ninja \
  -DCMAKE_BUILD_TYPE=Release -DCMAKE_C_COMPILER=icx -DCMAKE_CXX_COMPILER=icpx \
  -DSTRATA_SYCL_PARITY=OFF -DSTRATA_SYCL_IQ_DECODE_FAST=ON
cmake --build build-mkl --target strata --parallel 3
```

This linked the requested target in 138 build steps. An additional XMX configuration also linked the engine target.

```sh
cmake -S engine -B build-26 -G Ninja -DSTRATA_ENABLE_CUDA=OFF \
  -DSTRATA_ENABLE_SYCL=ON -DSTRATA_SYCL_NO_ONEMKL=ON -DSTRATA_BUILD_TESTS=OFF \
  -DCMAKE_CXX_COMPILER=icpx -DCMAKE_BUILD_TYPE=Release
cmake --build build-26 --target strata --parallel 2
```

Earlier attempts with oneAPI 2025.3 encountered incompatible SYCL headers. With 2026.1.1, building *all* targets of the no-oneMKL configuration failed in `xmx_gemm_bench.cpp` because that benchmark still requires oneMKL. This extra benchmark is outside the workflow's engine target. Both SYCL engine binaries had no unresolved libraries in the final `ldd` check. Compilation and linkage alone do not verify driver behavior, device kernels, parity or throughput.

## SHA-256 of local executables

| Build | SHA-256 |
|---|---|
| HIP gfx1100 | `aeb1aa3b97f3b6e41bed0005de47eb48ea10b949a57c09c048811717eaf3cfd4` |
| SYCL oneMKL | `a17ba1b844fa3296108cbca04b63196fb0923ca1667da74bc9d37c47244616d5` |
| SYCL XMX | `0bc88363e9d3bb92c043f7a4a32359db102e3756c260f34e4d55f53e572548f6` |
| CUDA Qwen4 head | `9c676971f010d3eb75f155167d001e7c3d7d7f9e18cd040849d9f3c04a873110` |
| CUDA Qwen4 parent control | `de9454c37b411983b72732ef9d82c12c7636f963d0ab1929729d2ef5d5b62dbd` |
