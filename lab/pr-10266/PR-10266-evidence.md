# Local validation for [#10266](https://github.com/Niko1221/Strata/pull/10266)

Supporting details for the author. The local counter comparison and the wider checks are reported separately.

I reproduced the guarded parking retry on the parent and on `423943b60bfdeb528a0eed41f30a4675ba96dafd` (Strata engine 0.1.84). I used a GeForce RTX 5060 Laptop GPU, 8 GB, Windows 11 build 26100, CUDA 13.0.48 and driver 616.92. Each run used a fresh engine, a single conversation-cache slot and the same four 5,809-token Qwen4 prompts in A1, B1, A2, B2 order.

| Cache | Guarded retries | Final budget refusals, parent → PR | Parks, both | Restores, both |
|---|---:|---:|---:|---:|
| 1,024 MiB | 2 | 2 → 0 | 3 | 2 |
| 500 MiB | 1 | 2 → 1 | 2 | 1 |

I parsed each run with the PR's `ConvCacheLog`. The successful retry no longer increments the refusal counter. A real budget refusal remained visible at 500 MiB. The expected marker was present in all 16 answers, although one answer length differed between revisions. This is a counter regression check, with no claim about throughput or bitwise parity.

## Passed

- Windows CPU preset and CTest, 222 passed and 5 skipped. Both `conversation_cache_test` and `conv_cache_test` also passed in a separate focused run.
- Windows focused Python regression, 26 tests and 16 subtests passed. Documentation checks passed. Desktop type checking and build passed.
- CUDA SM 120 compile and link for the standard preset and the separate Qwen4 shape. Only Qwen4 was used for hardware execution.
- Linux x86-64 under WSL2 Ubuntu 26.04.1, HIP ROCm 7.2.4 targeting gfx1100 and SYCL oneAPI 2026.1.1 with oneMKL 2026.1.0. All three local Linux engine builds, including a secondary no-oneMKL engine, linked and resolved shared libraries. Build warnings were present.
- Linux desktop type checking, tests (2,719 passed, 153 skipped), build, and configuration snapshots (80 passed).
- Linux `py-serve` passed 2,911 tests and 34,941 subtests, with 27 skips. Both Windows and Linux `app-gate` passed all seven checks.

## Failures and controls

The full local suite was not green. I compared failing subsets against the parent tree `eb6613fa60b2cf8ce565bd240950988ff67baf22` using identical settings for each pair. The parent control was reconstructed by reverse-applying only the PR patch and checking the Git tree ID. Both controls matched tree `ae9e7c6104bc7e2d9d368daeb466ffc99557aa8b`.

- Linux `py-tests` had 6,719 passes, 84 skips and two failures. The process-orphan and Unsloth KV streaming selection tests both failed again on the parent.
- Linux `py-tools` had 2,936 passes, 30 skips and one failure. `test_check_detects_different_code` expects distinct code in two ELF binaries. On this installation, `sha256sum /bin/ls /bin/cat` gave the same digest for both. The isolated test failed on the parent and again on the PR.
- Windows `py-serve` had 2,864 passes, 73 skips and one failure. The same `SilentEngine` test failed on the parent. It simulates a POSIX abort using -6. This Windows Python defines `signal.SIGABRT` as 22.
- Windows `py-tests` timed out after an hour. The first 30 failures were replayed with Git Bash on PATH and an xterm terminal. Both trees had 7 passes and the same 23 failures. Running the remaining files produced 849 passes, two skips and three light-theme failures, also reproduced on the parent. The file containing the interrupted test was intentionally rerun from its start.
- Windows `py-tools` exceeded its 20-minute limit after 2,597 progress markers, including 21 failures and 86 skips. The same 21 early failures reproduced on both trees. Restarting from the interrupted file through the end gave 388 passes, 32 skips and 62 passing subtests. Overlapping counts are kept separate.
- Windows `snapshot` exceeded its 15-minute limit after 39 tests. The remaining 41 tests and 388 subtests passed separately in 41m 13s. The original timed-out step remains marked failed in the table.
- Windows `host-test` timed out. A controlled run with Git Bash and three workers finished with 2,711 passes, 155 skips and six failures. Four of the six failed only with the local browser-language surface present in the 23-case subset. Two symlink permission failures remained. Both revisions have an identical `app/host` tree. A separate exploratory run using forced test-process exit had 32 failures and is excluded from the controlled comparison.
- The first backend attempts with earlier SDKs and an extra SYCL benchmark failed. See [backend details](Backends.md) for the separate successful engine builds.

## Not run or not verified

No AMD or Intel hardware inference, no gfx1201 build, no macOS or Metal SDK, and no production workload. The optional Python step had no runnable tests with the available local fixtures. The owner's DFlash2 lab case was skipped. The Metal target compiles the modified shared generate.cpp and remains unverified.

The public PR head matched the tested SHA on December 20. GitHub reported a mergeable draft with an unstable merge state. The [Intake run](https://github.com/Niko1221/Strata/actions/runs/50428936821) passed its format check and skipped the scheduled sweep. No backend CI result was visible on the head or test merge. The updated local body passed the repository's intake and reopen format checks.

## Reproduction and scope

[CUDA workload and build commands](CUDA-reproduction.md) · [Portable synthetic input](pr_fixture.py) · [Numerical counts](cuda-counts.json) · [Backend build commands](Backends.md) · [Local check table](checks.json)

The following commands identify the checks. Replace the scratch variables with writable temporary directories. Windows used Python 3.12.15, pytest 9.1.1, Node 24.16.0 and MSVC. Linux used Python 3.12.16, pytest 9.1.1 and Node 24.16.0. The optional Windows check used a second Python environment with Torch 2.12.1 and pytest 8.4.2.

```text
git diff --check eb6613fa60b2cf8ce565bd240950988ff67baf22 423943b60bfdeb528a0eed41f30a4675ba96dafd
(cd engine && cmake --preset cpu-check -B "$w/suite/build-cpu-check")
cmake --build "$w/suite/build-cpu-check" --parallel 2
ctest --test-dir "$w/suite/build-cpu-check" --output-on-failure --parallel 2 --timeout 120 --no-tests=error --output-junit "$w/suite/ctest.xml"
python -B tools/check --only py-tests,py-serve,py-tools,py-optional,app-gate --jobs 1 --scratch "$w/python" --keep --json "$w/python.json"
python -B tools/check --only snapshot --jobs 1 --scratch "$w/snap" --keep --json "$w/snap.json"
python -B tools/check --only py-optional --jobs 1 --scratch "$w/optional" --keep --json "$w/optional.json"
ctest --test-dir "$w/suite/build-cpu-check" --output-on-failure -R "^(conversation_cache_test|conv_cache_test)$"
(cd terminal && python -B -m pytest -p no:cacheprovider -q --tb=short serve/test_cache_log_clear.py serve/test_conv_cache_ink_log.py serve/test_monitor.py serve/test_serve_robustness.py::ConvCachePoll)
(cd app/host && node scripts/test.mjs --test-concurrency=3 --test-reporter=spec --test-reporter-destination=stdout --test-reporter=junit --test-reporter-destination="$w/hostgit/test.xml")
python tools/check --only host-typecheck,host-test,host-build,snapshot --jobs 2 --keep --scratch "$lab/host" --json "$lab/host.json"
python tools/check --only py-tests,py-serve,py-tools,app-gate --jobs 2 --keep --scratch "$lab/checks" --json "$lab/checks.json"
(cd terminal && python -B -m pytest -p no:cacheprovider --tb=short -q ../tools/test_keep_symbols.py::ParserTests::test_check_detects_different_code)
```

The first Windows check pass had no pytest on its search path. I repeated the Python steps with the dependency path set. One unrelated tracked harness integration helper was absent in the Windows temporary checkout during the broad tests. I restored the helper and verified its Git blob ID. The Linux checkout was clean. The submitted production sources and the focused tests were unchanged. No experimental compaction changes were included in this PR validation.

The JSON check table retains each original runner status, including timeouts. Continuation counts from JUnit XML can include subtests. The text above lists pytest's own test totals. Four run-level CSV files in `timings/` accompany the counter summary.
