# 从 Strata 切换到 Extensa，运行 Qwen4 MoE NVFP4

如果手头只有 Strata 的 UD-IQ4_XS 文件，请继续使用 [Strata 档位](../README.md)。下面的流程需要 Extensa 支持的 NVFP4 safetensors 权重和匹配的 DFlash2 草稿模型。两套引擎可以轮流监听本机 8080，权重和 KV 快照各自保管。

## 在 Windows 上启动

1. 保存需要保留的 Strata 会话，停止其服务。用 `Get-NetTCPConnection -LocalPort 8080 -State Listen -ErrorAction SilentlyContinue` 检查监听进程。若仍有输出，先确认端口归属。
2. 参照 [Extensa 构建说明](https://github.com/dialectmaterial/extensa/tree/f8d6844) 编译 Qwen4 MoE 目标。在 Windows、VS 2022、CUDA 13.0.48 下，若编译器提示 `cudaConditionalNodeParams` 缺少 `ctx`，见 [编译修复 PR #19](https://github.com/dialectmaterial/extensa/pull/19)。该补丁只处理编译问题。
3. 在 Extensa 源码根目录打开 PowerShell，替换下面两个路径。先核对 inspect 输出，再启动服务。这里给出原生 CLI 示例，便于单独检查后端。

```powershell
$model = 'D:\models\qwen4-moe-nvfp4'
$draft = 'D:\models\qwen4-dflash2'
.\build\extensa.exe inspect $model --ctx 131072 --kv-mode int8
if ($LASTEXITCODE -ne 0) { throw 'Model inspection failed' }
.\build\extensa.exe serve $model --dflash $draft --spec-window 6 `
  --ctx 131072 --kv-mode int8 --buffered-ple --vram-headroom 440 `
  --model-name qwen4-nvfp4 --host 127.0.0.1 --port 8080 `
  --effort high --temp 1 --top-p 0.95 --top-k 20
```

在另一个 PowerShell 窗口验证实际模型和一次短请求。客户端的 OpenAI 兼容地址填 `http://127.0.0.1:8080/v1`，模型 ID 使用接口返回值。

```powershell
$base = 'http://127.0.0.1:8080/v1'
$id = (Invoke-RestMethod "$base/models").data[0].id
if ($id -ne 'qwen4-nvfp4') { throw "Unexpected model: $id" }
$body = @{
  model = $id
  messages = @(@{ role = 'user'; content = 'Compute 13 + 29.' })
  reasoning_effort = 'low'
  max_tokens = 1024
  stream = $false
} | ConvertTo-Json -Depth 5
$reply = Invoke-RestMethod "$base/chat/completions" -Method Post -ContentType 'application/json' -Body $body
$reply.choices[0].message.content
$reply.choices[0].finish_reason
```

预期结果为 42。若 DSH 等客户端把思考档位放在 `chat_template_kwargs.reasoning_effort`，请检查实际请求。上述版本的原生聊天接口读取顶层 `reasoning_effort`。本地适配器会转发嵌套值，直接调用时请像示例一样显式传入顶层字段。

切回时先结束请求，在运行 Extensa 的终端按 Ctrl+C。确认端口释放后，按原档位启动 Strata，重新查询模型 ID 并更新客户端。不要跨模型恢复 KV，原版和修改过的同架构权重也应分目录存放。

## 一次本地短测

测试机为 RTX 5060 Laptop 8 GB、Core Ultra 9 275HX、32 GB 内存，Windows、CUDA 13.0。模型为自行转换的 Rewrite4 Wave29 Abliterated NVFP4，权重在 SSD。使用基于 f8d6844 的本地修改版、网页受管启动、标准 DFlash2、INT8 KV。启动至就绪共 **53.12 秒**，含一次预热。总窗口 131072，适配器限制输出最多 32768，思考和正文共享输出预算。

三道题依次各测一次，每次请求使用低思考、流式输出、最多 1024 tokens。两列延迟均从发出请求开始计时。首个 token 可以是思考内容，正文时间指第一次收到非空正文。解码速度由服务端报告，包括思考。

| 任务 | 首个 token | 首段正文 | 总耗时 | 输出 tokens | 解码 tokens/s |
|---|---:|---:|---:|---:|---:|
| 中文改稿，保留时间与因果 | 0.453 s | 1.125 s | 1.250 s | 125 | 155.50 |
| Python 两次遍历找首个不重复字符 | 0.297 s | 0.766 s | 1.156 s | 122 | 142.95 |
| 两位数，数字和 11，交换后小 27 | 0.282 s | 1.485 s | 3.485 s | 452 | 141.09 |

三次均正常停止，未触发重复干预。改稿将“末班公交车”简写成“末班车”。代码经人工检查逻辑正确，额外带了 Markdown 围栏。数学题答对 74，正文比另外两题晚出现。评估聊天等待时间时，建议同时记录首个 token 和首段正文。

本地版还包含重复检测、实时进度和会话快照扩展，启动器有额外的内存调度设置。本仓库未分发这些扩展、草稿模型或权重。上面的原生命令用于验证接入，未用它单独复测表中数字。三条短请求无法推断满窗速度、长期稳定性或与 Strata 的性能差距。
