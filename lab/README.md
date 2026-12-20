# 实验区与版本边界

[上一层](../README.md) · [数字与反例](../docs/results.md) · [来源](../THIRD_PARTY.md)

这些实验相互独立。先在全新测试工作树运行 `git apply --check`，再决定是否应用。不要在正式安装目录执行。只在单个测试进程设置实验环境变量，停止测试进程并回到未打补丁的检出即可回退。

## 1. 原版计数修复

[复现步骤和失败项](pr-10266/PR-10266-evidence.md) · [CUDA 构建和合成输入](pr-10266/CUDA-reproduction.md) · [HIP、SYCL](pr-10266/Backends.md)

[PR #10266](https://github.com/Niko1221/Strata/pull/10266) 的 head 是其他引擎实验的基底。其改动独立于以下策略。受保护重试成功时只记录一次最终结果。合成夹具需要兼容的分词器与源码。此仓库不提供模型包、私有专家配置或对应的运行时。编译成功不能代替设备运行。

## 2. Harness 摘要顺序

在 [deepseek-harness 9e7a095](https://github.com/deepseek-ai/deepseek-harness/tree/9e7a0955611d0ce6ad198b8b750cbb90ee1d120b) 测试。下文假设环境变量 `GUIDE` 指向本仓库绝对路径，命令在相应上游测试检出中执行。

```sh
git apply --check "$GUIDE/lab/harness/summary.patch"
git apply "$GUIDE/lab/harness/summary.patch"
pnpm install --frozen-lockfile --ignore-scripts
node node_modules/typescript/bin/tsc -b packages/compaction/compaction-basic --pretty false
node node_modules/vitest/vitest.mjs run packages/compaction/compaction-basic/tests packages/compaction/compaction-tool-result-pruner/tests --maxWorkers=1
```

同模型、同提供方时继承最近一次请求的推理档位。若单独修剪无法解决压力且输入仍有空间，先生成摘要，再修剪保留的工具结果。原有窗口溢出恢复路径保留。本地 Node 24.16.0、pnpm 11.25.0，196 项测试通过。分词估计可能有偏差，需要保留失败回退。

## 3. 四槽位检查点实验

基于 [Strata 423943b6](https://github.com/Niko1221/Strata/tree/423943b60bfdeb528a0eed41f30a4675ba96dafd) 的独立检出。第一个文件来自 [Strata #9729](https://github.com/Niko1221/Strata/pull/9729)，只为固定边界函数版本。不要向上游重复提交该文件。以下示例使用 Bash 和支持 C++20 的编译器。

```sh
git apply --check "$GUIDE/lab/strata/system-root-9729.patch" "$GUIDE/lab/strata/retention-v4.patch"
git apply "$GUIDE/lab/strata/system-root-9729.patch" "$GUIDE/lab/strata/retention-v4.patch"
c++ -std=c++20 -Iengine/include -Iengine/src/program "$GUIDE/lab/strata/policy_test.cpp" -o policy-test
./policy-test
```

本地通过 MSVC 编译策略测试，771 项检查通过。MSVC Developer PowerShell 可使用以下命令。

```powershell
cl /nologo /W4 /EHsc /std:c++20 /utf-8 /Iengine\include /Iengine\src\program "$env:GUIDE\lab\strata\policy_test.cpp" /Fe:policy.exe
.\policy.exe
```

按 [CUDA 构建说明](pr-10266/CUDA-reproduction.md) 另建引擎目录。只在这个定制引擎内识别以下开关，默认关闭。

| 开关 | v4 对照使用值 | 作用 |
|---|---:|---|
| STRATA_TRACE_PREFIX | 1 | 记录前缀长度、候选、淘汰和复用位置 |
| STRATA_RETAIN_PREFIX | 1 | 在容量允许时优先保护中点及相邻点 |
| STRATA_RETAIN_SYSTEM_ROOT | 0 | 实验性系统根回退，开启可能挤掉长前缀 |

比较时固定输入、检查点数量、周期和生成上限。建议先跑 CPU 测试。不要为复现一次 98,304 token 的实验而强行指定显存槽位或降低系统保护线。这里公开了数值和策略测试，没有打包完整的机器专用调度器。

## 4. 混合缓存参考实现

[控制层差异](hybrid/control-reference.patch) 是基于本地定制 0.1.77 的实现参考。前置条件包括可信的 Harness 主子关联、会话存储、异步切换捕获和增量捕获能力。它无法直接套用到干净的上游版本。原始文件的预期哈希见 [expected-sources.json](hybrid/expected-sources.json)。不要将已安装版本替换为这份差异文件。

1. 保留已验证的主会话所有权。子请求、摘要和预热分别判断，不将内部请求当成新主会话。
2. 优先允许内存交换和恢复。仅在内存压力下尝试有预算的临时检查点，确认同一模型、相同输入前缀和可信角色后恢复。
3. 设备或预算不可用、校验失败、过期或没有共同前缀时，跳过文件并继续正常计算。
4. [ssd_policy.py](hybrid/ssd_policy.py) 仅供已集成上述接口的启动器处理受信任的单模型配置。`prepare` 返回副本。默认 `no-scratch`，可选 `limited`、`original`。它不安装控制层，也不自动修改配置。独立运行只打印预算预览。

在本仓库根目录运行 `python -B lab/hybrid/test_ssd_policy.py` 可使用内存夹具验证这三种模式。不要将正式配置复制到仓库。
