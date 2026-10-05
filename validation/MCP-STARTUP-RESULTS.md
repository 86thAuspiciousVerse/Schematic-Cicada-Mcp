# 项目级 MCP 首次工具发现修复 — 2026-09-26

## 原因与改动

当前 Codex 会话的初始工具目录没有随 Konnect 的 `load_toolset` 扩充。
服务端已加载 `sch_analysis` 不等于模型获得了工具调用入口。
这是本会话的实测现象，不宣称所有 Codex 版本均不支持动态工具刷新。

本地 Konnect 增加可选 `startup_toolsets` 配置，在 transport 开始服务前加载。
CLI 与 FFI 使用相同构造路径；旧调用入口保留。配置语义：

- 缺省或空数组：保留上游 starter kit 和客户端自适应行为。
- 非空数组：starter kit 加指定工具组，禁止客户端名称触发自动全量加载。
- 显式 `eager_toolsets = true` 仍全量加载。
- 未知工具组名启动报错；重复名称幂等。
- 此项是启动加载策略，不是服务端授权/安全隔离机制。

`.codex/konnect.toml` 为本项目预加载 `editor_navigation`、`sch_components`、
`sch_wiring`、`sch_analysis`、`sch_export`、`library`，另保留 `project`、`config`。
不预加载 PCB、制造、独立 AI 评审、模板、总线、层级、批量工具组。

共享工具组仍含部分 PCB/封装功能，故 `.codex/config.toml` 的 `disabled_tools`
在本项目 Codex 连接中屏蔽这些专用入口，同时屏蔽动态 `load_toolset`/`unload_toolset`。
后续增减工具组应修改配置后重连，不再依赖运行时工具列表通知。
通用编辑器导航和工程工具仍可能认识 PCB；例如 `mutate_editor_selection`
支持更改 PCB 选择。这不是一个禁止任何 PCB 访问或操作的安全沙箱。
没有修改全局 Codex 配置，也没有删改上游工具实现。

独立审阅后补充项目顶层 `mcp_optional_startup_grace_ms = 0`，避免可选 MCP
在默认 1 秒初始目录等待窗口结束后才就绪。保持 `required = false`；
失败不阻断普通对话。本项目会按每个可选服务器的 `startup_timeout_sec` 等待，
慢服务器可能延长启动时间；此共享设置不只影响 Konnect，但不影响其他项目。
依据：[OpenAI 官方配置参考](https://learn.chatgpt.com/docs/config-file/config-reference)。
当前 Codex 版本对该设置的实际生效仍随重连验收，未声称实测出冷启动超时。

## 本机验证

- 客户端适配/启动预加载测试：8 passed（含本轮新增 4 项）。
- 完整 MCP handler 回归：44 passed（包含上述 8 项，不重复计数）。
- CLI/FFI 共用配置解析测试：24 passed（含本轮新增 1 项）。
- `cargo build -p konnect --locked -j 1`：成功。
- 本轮 Rust 文件格式检查及 `git diff --check`：通过。
- 独立审阅未发现 Rust 预加载阻塞缺陷；已补启动等待配置及三个过滤项的回归断言。
- `topology_mcp_smoke.py` 不再调用 `load_toolset`：initialize 后首次 tools/list
  即包含两个拓扑工具及完整 inputSchema；服务端 110 个工具，按配置过滤后 94 个。
- 过滤条目均存在；符号搜索及拓扑工具保留；PCB placement 未加载。
- file：临时副本 4 器件、8 引脚、7 网络；相同快照比较通过，失效快照明确拒绝。
- live：专用测试图 3 器件、6 引脚、2 网络；拓扑版本
  `9c531e47f0b9e32bf019061345f81fd7d23680c5ac8cfecd1815b6c5f233a2cf`。
- 保存文件读取前后 SHA-256 一致：
  `045b37b94dcb913a63656bda8dcddf0341fe12cf7b7fe2427af93de17186cfb6`。
- 未修改、保存或操作用户原理图。未验证现有写图工具具备实时并发保护。

注意：上述真实协议测试是独立 stdio 客户端启动同一二进制/配置，
对 Codex disabled_tools 的验证是配置静态校验，不是假称已重连 Codex。
最终“本会话模型能直接调用”须在用户重连后验收。

## 启用与恢复

新版位于原配置路径 `community/Konnect/target/debug/konnect.exe`。
旧文件保留为 `konnect-before-startup-tools-20260926.exe`，没有终止旧会话进程。
重启 Codex 后回到本项目，再直接调用 `get_schematic_topology` 验证入口。
单纯重启 KiCad 不会更新 Codex 的工具目录。

重建前需配置工作区自带的 protobuf 编译器：

```powershell
$env:PROTOC='C:/CodeX/Schematic-Cicada-With-Mcp/tooling/protoc-36.2/bin/protoc.exe'
cargo build --manifest-path community/Konnect/Cargo.toml -p konnect --locked -j 1
.venv-kicad/Scripts/python.exe -B validation/topology_mcp_smoke.py --live validation/ipc-smoke.kicad_sch
```

回退旧二进制时一并移除 `startup_toolsets` 配置、本轮客户端过滤及启动等待配置。
替换前先断开使用该二进制的 MCP 连接；不要强行终止 KiCad 或丢弃原理图修改。
