# Strata × Qwen4 本地推理指南

用 **Qwen4-35B-A3B · UD-IQ4_XS** 从单人聊天起步，再根据长上下文和主子 Agent 切换的实际负载调整缓存。配置默认只监听本机。这里不分发权重、编译产物或会话快照。

[English quick start](QUICKSTART.en.md) · [配置与回退](docs/profiles.md) · [主子切换和压缩实测](docs/results.md) · [补丁与复现](lab/README.md)

## 先选一档

已有 Qwen4 MoE NVFP4 权重和匹配的 DFlash2 草稿模型？见 [Extensa 接入与 RTX 5060 Laptop 短测](docs/extensa.md)，包括从 Strata 切换、验证接口和切回原服务的步骤。下表和 `guide.py` 仅用于 Strata。

| 场景 | 档位 | 上下文 | 需要什么 | 你得到什么 |
|---|---|---:|---|---|
| 刚装好，先跑通 | **基础 basic** | 32K | Strata Terminal | 自动管理专家和草稿模型，单路文本推理 |
| 长对话、两个任务来回切 | **日用 daily** | 64K | 同上 | 2 个提示检查点，768 MiB 会话内存预算 |
| 多轮工具调用、主子任务交替 | **长上下文 agent** | 128K | 同上，留足主存和显存 | 1,536 MiB 会话预算，8 MiB 分块交换 |
| 研究压缩、检查点淘汰、磁盘兜底 | **实验 lab** | 见实验条件 | 对应源码、补丁和构建环境 | 独立对照、合成数据、失败与回退说明 |

先用能装下工作集的最小窗口。档位按用途区分，窗口越大也可能越慢。三档命令已在固定版本上通过启动规划和参数转换检查，尚未在相同条件下逐档测量吞吐。**没有证据表明基础档能达到某个固定性能百分比。**

## 基础档，复制两条命令

先按 [Strata 官方安装说明](https://github.com/Niko1221/Strata/blob/423943b60bfdeb528a0eed41f30a4675ba96dafd/docs/AI_SETUP.md) 安装 Terminal。确认 `strata launch --help` 可用。已在运行其他实例时先看 `strata launch --status`，不要覆盖正在服务的配置。

**第一步，查看计划。** 核对模型名、硬件支持、下载量与可用空间。首次安装可能需要数十 GB。已配好模型的用户也应先核实计划是否复用了已有文件。

```sh
strata launch --family qwen4-35b-a3b --model UD-IQ4_XS --context 32k --kv int8 --parallel 1 --vision off --access local --port 8080 --drafting auto --plan
```

**第二步，确认后启动。** 这条命令会接受安装步骤，可能下载模型和引擎，并写入 Strata 的运行配置。

```sh
strata launch --family qwen4-35b-a3b --model UD-IQ4_XS --context 32k --kv int8 --parallel 1 --vision off --access local --port 8080 --drafting auto --yes --no-tui
```

启动后用 `strata launch --status` 确认地址。客户端通常填写 `http://127.0.0.1:8080/v1`，模型名以服务返回值为准。只有当你确认目标是自己的空闲实例时，才使用 `strata launch --stop` 停止它。

## 换档

下载本仓库，使用 Python 3.10+，无需第三方包。

```sh
python guide.py daily
python guide.py agent
python guide.py daily --vision cpu --port 8090
python guide.py daily --start-command
```

脚本**只打印命令**。先复制执行带 `--plan` 的版本。最后一行才打印允许下载和启动的命令。读图还需要匹配的视觉组件。可调整项见 [profiles.json](profiles.json)，取值限制和使用方法见[分档说明](docs/profiles.md)。

## 两个容易误读的数字

- **99.06%** 是定制控制层在 13 次合成任务返回中的输入 token 复用占比。只调原版内存交换的那组为 82.18%。不能据此预测基础档的生成速度。
- **1.7 毫秒** 是一次预热后的首轮输入读取。那次预热本身花了 71.29 秒。排队中的请求默认直接运行更合适。

[查看完整实验条件与反例](docs/results.md) · [原始数值表](results/) · [Strata 计数修复 PR #10266](https://github.com/Niko1221/Strata/pull/10266)

## 范围和隐私

参考环境为 Windows 11、RTX 5060 Laptop 8 GB、CUDA 13。实测用了本地定制模型包，其他设备的容量与结果可能不同。固定的上游参考提交为 [Strata 423943b6](https://github.com/Niko1221/Strata/tree/423943b60bfdeb528a0eed41f30a4675ba96dafd)，版本差异请先查本机帮助。官方支持范围以上游为准。

不要在 issue 中粘贴真实会话、完整启动 JSON、工具参数、日志、密钥或 KV 快照。提问时提供引擎版本、硬件、档位、合成复现步骤和计数即可。

本项目由社区独立维护，使用 [MIT 许可](LICENSE)。[上游授权与署名](THIRD_PARTY.md)。
