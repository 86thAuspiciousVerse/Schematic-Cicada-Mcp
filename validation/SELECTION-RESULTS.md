# 原生选区切片（2026-09-26）

实现位置：Konnect get_schematic_context 新增 selection；项目 hook 追加身份摘要。未改 KiCad 源码、全局配置、选择集合或原图。

## 已完成的测试

- Rust 拓扑/持久化/选区：43 passed、2 个原有真实集成测试 ignored；其中4个新增测试覆盖器件邻接、不影响 view、多选/空选、失败/漂移/失效及混选线段保留类型。
- Hook：18 项通过，包括选区身份过滤、摘要数量上限、空与未知分离、选区未知不丢弃有效拓扑摘要。
- 真实新 MCP 只读空选区：empty/[]，snapshot 与 view 一致，保存原图未变、ack_seq 仍12。拓扑/元数据仍与原基线相同。
- 原有四进程 context smoke 通过，重启/未确认差异/并发ACK/会话隔离未回归。

4 项 IPC 回归测试通过：符号、缺失ID、nightly SchematicLine，以及错误响应类型/缺失回包不能被当成空选区。独立审阅发现并修复 upstream GetSelection 未校验响应 Any.type_url 的缺口；合法 SelectionResponse 空集合仍可正确返回 empty。用户原生选择 R1+R2、R3、清空，以及新 selection 的桌面 hook 注入尚待交互验证。空选区成功不能证明选中符号成功。

最终构建通过，独立复审无剩余阻塞项、审阅 agent 已关闭。最终新二进制再次只读获取 empty/[] 成功；人工调用 hook 用时0.171秒，注入 selection.status=empty、count=0，并保留拓扑/元数据无变化的摘要。ack_seq 仍12、保存原图未变。该次仍是脚本级测试，不冒充新 selection 的真实桌面事件。65项已运行测试=43 core+4 IPC+18 hook，另2项旧集成默认ignored。

## 边界

后续实际交互补记：用户选中 R1、R2 和六段导线，桌面 hook 序号21返回8对象，main 序号22回读确认；清空并仅改变导线形状后，hook 序号23和回读序号24为空选择，拓扑/元数据未变，仅源快照改变。以下“网络关联未实现”描述原始切片，现已扩展，见 [语义选区验证](SEMANTIC-SELECTION-RESULTS.md)。上文“尚待交互验证”保留为当时测试范围，不是最新状态。

重复选择读取不是原子快照。选择不进入 view 指纹或持久基线。符号关联当前引脚网络；线段/标签身份保留，但其网络关联未实现。未知对象类型返回 unknown 而非丢掉该对象伪装完整。无台账只允许功能推断，不伪造原始设计理由。

旧运行二进制保留为 target/debug/konnect-before-selection-20260926.exe，未结束 Codex 长驻 MCP。新版 hook 新子进程可使用新构建，但 main 工具需 Codex 重连才能使用同版结果。

复现：`.venv-kicad/Scripts/python.exe -B validation/selection_mcp_smoke.py --expect R1 R2`；真实画布只读，需用户先选中。新版 `--expect` 不带值验证未直接选中器件（可能仍有选中导线）；可配合 `--expect-net-count` 验证网络数量。不传 expect 时只验证当前选区和只读边界。
