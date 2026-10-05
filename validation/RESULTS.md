# KiCad 原理图实时 IPC 验证

验证日期：2026-09-24。实际运行版本：10.99.0-4187-g11152c1ff1，Windows。

## 实测结果

所有操作仅针对 ipc-smoke.kicad_sch 测试图，未修改业务原理图。

| 测试 | 结果 |
| --- | --- |
| 获取运行版本、打开的原理图 | 成功 |
| BeginCommit / PlaceSymbolFromLibrary / EndCommit 放入 R1、R2 | 成功，打开的画布即时显示 |
| 从原生编辑器界面选中 R1，再 GetSelection | 返回 R1 及稳定 UUID |
| 从原生属性窗口修改 R1 的值，再 GetItems | 返回界面修改后的 R10k（测试输入追加了原有 R） |
| CreateItems 添加 R1.1 到 R2.1 的导线 | 成功，界面显示导线，网络从 4 个变为 3 个 |
| 原生编辑器 Ctrl+Z 撤销导线，再 GetSchematicNetlist | 网络恢复为 4 个，两个 1 脚重新独立 |
| 未保存状态读取 | 以上全部在未保存时完成，磁盘 SHA256 始终不变 |

界面选择、属性修改、撤销是测试人员通过 UI 自动化模拟人类操作，不是通过 IPC 发起的修改。它们证明编辑器操作后的内存状态可以被 IPC 读取，并非证明真实用户事件推送。

磁盘初始/测试结束 SHA256：eaab02e852a98095a47c6a50239a883b9d09180b82c77d058d254a25baefdd85。

## 配置和依赖

- KiCad 安装位置：C:/Program Files/KiCad/10.99。
- 已将用户 10.99/kicad_common.json 的 api.enable_server 设为 true。
- 实际端点：ipc://C:/Tmp/kicad/api.sock。
- 隔离依赖：工作区 .venv-kicad，没有修改全局 Python。
- 已发布 kicad-python 0.8.0 的原理图模块导入遇到 PageSettings 缺失。因此本测试使用 pynng 和与实际构建匹配的官方 Protobuf 定义，不依赖该高层模块。
- proto 来源：KiCad/kicad-source-mirror，提交 11152c1ff14d30d7dd6ea690e339c7ea9f0e8f5b，api/proto；保留原始许可证头。
- generated 为 grpcio-tools 从这些协议生成的代码。

只读复查（要求测试图仍打开）：

```powershell
& .venv-kicad\Scripts\python.exe validation\probe.py inspect
```

probe.py 是绑定此测试图和固定端点的诊断脚本，不是生产 MCP。seed/wire/select 会修改测试编辑器状态；不要将其当作通用安全工具。

## 边界与下一步

- 属性模态窗口打开时，GetItems 实测返回 AS_BUSY；适配器应等待/重试，不能误判为断开。
- 尚未验证：原生事件订阅推送、多页复杂原理图、ERC、并发冲突、批量操作单次撤销语义、长期稳定性。
- 尚未实现：MCP 封装、派生 view.json、拓扑差异检测、Codex 下一轮上下文注入。
- 本次证明支持从打开的官方编辑器读取未保存状态。轮询后比较规范化拓扑是可实现的后续方案，不等同于已具备原生推送。
- view.json 应派生自符号/引脚数据与实时网表。拓扑比较应基于引脚连接集合，不能直接比较导线 UUID 或网名；属性和选择可单独维护版本。
- 测试结束保留编辑器打开，含两个电阻、R1 值 R10k、无连接线；文件仍未保存。

## 社区 MCP 构建与实时读取复查（2026-09-24）

这是后续的独立复查；上节的“测试结束”描述的是最初 IPC 探针结束时的状态，不代表此处复查时的磁盘内容。复查时 `ipc-smoke.kicad_sch` 已保存 R1、R2，编辑器中另有未保存的 R3。未对用户业务原理图运行写入测试。

工作目录：`C:\CodeX\Schematic-Cicada-With-Mcp\community\kicad-agentic-mcp`。Rust 版本 1.96.0，`protoc` 版本 36.2，KiCad 版本 10.99.0-4187-g11152c1ff1。以下是在 PowerShell 中执行的关键设置与命令：

```powershell
$env:PROTOC='C:\CodeX\Schematic-Cicada-With-Mcp\tooling\protoc-36.2\bin\protoc.exe'
$env:PATH='C:\Users\深蓝\.cargo\bin;C:\Program Files\KiCad\10.99\bin;'+$env:PATH
$env:NO_PROXY='localhost,127.0.0.1,::1'
$env:KICAD10_SYMBOL_DIR='C:\Program Files\KiCad\10.99\share\kicad\symbols'
$env:KICAD10_FOOTPRINT_DIR='C:\Program Files\KiCad\10.99\share\kicad\footprints'
cargo check --workspace --locked
cargo test --workspace --lib --tests --locked -j 1 --quiet
$env:KICAD_API_SOCKET='ipc://C:/Tmp/kicad/api.sock'
$env:KONNECT_LIVE_KICAD_SCHEMATIC='C:\CodeX\Schematic-Cicada-With-Mcp\validation\ipc-smoke.kicad_sch'
cargo test -p konnect-ipc --test live_schematic_read --locked -j 1 -- --ignored --nocapture
```

结果：`cargo check` 退出码 0；全量测试退出码 0（原仓库按条件忽略的测试仍为 ignored）；`live_schematic_read` 单项测试显式运行两次，每次 1 passed、0 failed。该测试默认被标为 ignored，不能把全量测试的通过当成它已运行。Windows 资源不足时默认并行链接曾报错，因此全量测试使用 `-j 1`；本机回环代理曾影响一个测试，设置 `NO_PROXY` 后通过。社区项目的能力矩阵测试依赖完整 Git 历史，浅克隆需先补齐历史。

## Konnect 上游候选复查（2026-09-25）

当前二次开发候选改为 `community/Konnect`（克隆时 `main` 提交 `9de9d0d`）。上面的 `community/kicad-agentic-mcp` 是保留的历史候选，不把其全量测试结果记作 Konnect 上游的结果。本次只对上游 `konnect-ipc`、`konnect-core` 做构建检查，并新增独立只读现场测试；未运行上游全仓库测试，也未对用户业务原理图写入。

工作目录：`C:\CodeX\Schematic-Cicada-With-Mcp\community\Konnect`。PowerShell 关键设置与命令：

```powershell
$env:PROTOC='C:\CodeX\Schematic-Cicada-With-Mcp\tooling\protoc-36.2\bin\protoc.exe'
$env:PATH='C:\Users\深蓝\.cargo\bin;C:\Program Files\KiCad\10.99\bin;'+$env:PATH
$env:NO_PROXY='localhost,127.0.0.1,::1'
cargo check -p konnect-ipc --locked
cargo check -p konnect-core --locked
$env:KICAD_API_SOCKET='ipc://C:/Tmp/kicad/api.sock'
$env:KONNECT_LIVE_KICAD_SCHEMATIC='C:\CodeX\Schematic-Cicada-With-Mcp\validation\ipc-smoke.kicad_sch'
cargo test -p konnect-ipc --test live_schematic_read --locked -j 1 -- --ignored --nocapture
```

三个命令退出码均为 0；现场测试 1 passed、0 failed。它比较测试图的磁盘符号数与当前打开编辑器通过上游 `GetItems(KOT_SCH_SYMBOL)` 得到的符号数，且确认返回 `SchematicSymbolInstance`；测试要求编辑器中至少有一个未保存符号，默认被忽略，只有显式 `--ignored` 才运行。此结果证明上游 IPC 层能读取未保存器件，不证明已有 MCP 暴露实时原理图拓扑或写图工具。

上游当前原理图编辑以 `.kicad_sch` 文件路径为主，编辑器打开时拒绝该文件写入路径；其已有编辑器选择/文档定位工具可复用，但不能代替实时拓扑视图。本机 KiCad 10.99 协议含 `GetSchematicNetlist`、`PlaceSymbolFromLibrary` 等命令，上游仓库所带原理图协议尚未包含这些定义，需要先同步和验证。上游 MCP stdio 启动不会自动安装指导文件；显式 `init --client codex` 会安装共享 skills，默认 `init` 或终端无管道启动会安装 Claude 指导文件，因此不应把 `init`/`uninstall` 当作本项目插件的一键开关。
