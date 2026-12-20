# CUDA reproduction for [Strata #10266](https://github.com/Niko1221/Strata/pull/10266)

The change addresses the **refusal counter**. When a parked match is guarded and the first park cannot fit, taking that match and retrying may still park the outgoing session. Counting that provisional miss as a final refusal makes a successful switch look like a budget failure. An actual budget refusal must still be counted.

## Environment

Windows 11 build 26100, GeForce RTX 5060 Laptop GPU (8 GB, driver 616.92), SM 120, CUDA 13.0.48, CMake 3.28.3, Ninja, MSVC 2022. The PR head is `423943b60bfdeb528a0eed41f30a4675ba96dafd`. The parent is `eb6613fa60b2cf8ce565bd240950988ff67baf22`. The source engine version at the PR head is 0.1.84.

The standard compiler gate and the Qwen4 build are separate. The latter uses a local Qwen4 35B A3B custom pack, a UD-IQ4_XS trunk, UD-Q4_K_XL PLE, int8 KV and an IQ4_NL MTP draft. Model data and the learned expert profile are local. Budgets that exercise these branches depend on the shape, checkpoint size and available memory.

## Build

The Windows gate ran from the head checkout, with the SDK and Ninja on PATH. Paths are represented by variables.

```powershell
$env:STRATA_CHECK_CUDA_ARCHS = '120-real'
python -B tools/check --only cuda-compile --jobs 2 --scratch "$w\cuda" --keep --json "$w\cuda.json"
Set-Location engine
cmake --preset cuda-compile -B "$w\q4" "-DCMAKE_CUDA_COMPILER=$env:CUDA_PATH/bin/nvcc.exe" -DCMAKE_CUDA_ARCHITECTURES=120-real -DSTRATA_GEOMETRY=q4_lite -DSTRATA_BUILD_HY4_FLASH=OFF -DSTRATA_BUILD_INKLING=OFF -DSTRATA_BUILD_INKLING2=OFF
cmake --build "$w\q4" --target strata --parallel 2
```

The parent control reused the same build directory's unchanged objects. `base.py` verifies the four changed paths, reads the two production source files from the parent, queries Ninja dependencies, then rebuilds every affected object and relinks into a separate folder. For a clean reproduction the same Qwen4 CMake commands can be run from each revision with separate build directories. Only the incremental parent build was used for the measurements.

## Synthetic input

Four greedy requests alternate between synthetic A and B, then revise the last user turn of each. No real chats or persisted states are needed. `pr_fixture.py` uses the Qwen4 tokenizer directory and chat template supplied with the model. It prints four GEN lines and QUIT. I checked those four lines against the packaged frontend used by the live experiment. All four were byte-identical to the ones from the PR checkout. Each prompt has 5,809 tokens.

```text
python -B pr_fixture.py CHECKOUT --tokenizer TOKENIZER_DIRECTORY
python -B pr_fixture.py CHECKOUT --stderr DEDICATED_ENGINE_LOG
```

Use a fresh stdin/stdout engine for each revision and budget. Wait for READY, then send each GEN line and wait for DONE before sending the next. Send QUIT after the last DONE. Run the second command against only that engine's stderr. It uses the PR's ConvCacheLog. The actual local runner performed the handshake and checked generated project codes in memory. The portable generator only emits protocol input and parses counters.

```text
STRATA_PREFILL_WARM=0 STRATA_PF_MXFP8=1 STRATA_PREFILL_LAYER_MAJOR=0 STRATA_SESSION_STREAM_READ=1
STRATA_TRACE_PREFIX=1 STRATA_RETAIN_PREFIX=1
strata --serve --pack PACK --native TRUNK --native-dense-gguf TRUNK --ple-gguf PLE --expert-profile PROFILE
  --expert-cache auto --kv int8 --spec 3 --max-context 32768 --kv-resident 32768 --prefill auto:512
  --expert-cache-per-layer --vram-reserve-mib 1100 --ram-keep-gib 3 --conversation-cache-mib BUDGET
  --ple-io direct --prompt-cache 3 --mtp-draft-vocab VOCAB --mtp MTP --mtp-q4 all --spec-min-p 0.5
  --pcie-frac 0.2 --pool-affinity p-cores --pool-workers 7 --lookup-max-t 0 --conversation-cache-slots 1
  --conversation-cache-min-free-mib 2560 --vram-elastic --vram-segment-mib 128 --conversation-spill-mib 0
  --prompt-cache-every 2048 --mmap-experts
```

The two prefix environment variables are ignored by both PR and parent binaries. They exist only in a separate local experiment that was excluded from this comparison.

## Observations

| Budget MiB | Revision | Guarded retries | Parks | Restores | A2 / B2 reused | Final budget refusals |
|---|---|---:|---:|---:|---:|---:|
| 1024 | parent | 2 | 3 | 2 | 4096 / 4096 | 2 |
| 1024 | PR | 2 | 3 | 2 | 4096 / 4096 | 0 |
| 500 | parent | 1 | 2 | 1 | 4096 / 0 | 2 |
| 500 | PR | 1 | 2 | 1 | 4096 / 0 | 1 |

Each row is a single run. The expected synthetic code was present in all 16 answers. The first 1024 MiB parent answer produced 15 tokens and the corresponding PR answer produced 7. These runs establish neither bitwise output equivalence nor a performance change. The evidence concerns counter behavior for the two exercised branches. AMD and Intel hardware execution was not performed.
