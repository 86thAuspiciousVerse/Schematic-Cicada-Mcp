# 项目级 hook 验证（2026-09-26）

## 已实现

- 项目 `.codex/hooks.json` 注册 UserPromptSubmit；没有全局配置、信任状态或 KiCad 源码修改。
- 项目 JSON 开关及明确目标指针；只读桥接复用 Konnect get_schematic_context 和持久 SQLite。
- 无 bind/ack/写图；注入固定短摘要，要求 main 在相关任务中回读完整 view 后确认。
- 7 秒 MCP 等待、独立子进程清理、12 秒宿主超时；可处理失败 exit 0、状态未知。

## 测试证据

`test_project_hook.py`：15 项通过，含关闭/范围/目标/会话、未知状态、初始及无变化结果、文本不注入、超时、通知交错、只读工具限制、损坏 stdin 不阻断、工具白名单/黑名单，以及 file 在启动前拒绝。

独立审阅发现并修正：原实现未遵守 enabled_tools 白名单；支持 file 时只结束直接 MCP 子进程不能清理 kicad-cli 后代。前者增加双向工具策略检查且停用时不指导绕过，后者将自动 hook 范围明确收敛为 live-only。后续开放自动 file 模式前必须补齐后代进程管理；本版不宣称具备进程树清理能力。

修复后的独立复审通过：7 个额外内存探针覆盖白名单/黑名单组合、file 拒绝及允许的 live 采集，未发现该范围内剩余阻塞问题；审阅 agent 已关闭。桌面事件缺口仍保留。

`project_hook_smoke.py`：两次人工调用真实 hook 子进程成功，耗时均 0.187 秒。实际 MCP live 读取 3 个器件、3 个网络，topology_changed=false、metadata_changed=false；snapshot_id 为 e08090bdf78d24f778f7b86b36f0041e7433b9bb29280c3d8d56a640ef671854。会话 01a0b431-dbe8-7a32-acfa-d2940e11fa2a 的已确认 ack_seq 仍为 4，仅产生候选序号 5、6，源文件哈希前后不变。没有在真实画布制造修改。

CLI 版本 0.152.0，features list 返回 hooks stable true；该证据不适用于断言桌面内部运行时版本或事件成功。

原有 `context_mcp_smoke.py` 四进程回归也通过：重启恢复、未确认差异保留、跨会话/迟到确认拒绝、重复确认幂等和源模式失败保留基线。仅操作临时副本。本次未修改 Konnect Rust 源码或二进制。

## 后续真实宿主验收：本图案例通过

用户审核后手工断开 R3 下端，再发消息；模型在工具调用前实际收到 hook 追加上下文，采集序号7、拓扑变化true、属性变化false、3器件/4网络。main 回读序号8，snapshot_id=739351462c7f854032e948465b5e1fc4e9d248007311352484f0ece706210097 与 hook 一致，确认 R3.2 从 R1.2/R2.2 网络脱离。hook 后 ack_seq 仍为4，main 明确确认此次回读 token 后推进为8；下一轮序号9摘要无变化。不是手动运行脚本替代事件。该测试图的下一轮自动注入链路已通过，多场景、重载异常、选区和插件完整生命周期另行验收。

官方依据：[Hooks](https://learn.chatgpt.com/docs/hooks)。本地用法与开关：[README](../.codex/hooks/README.md)。selection、关闭编辑器后的源模式迁移、完整专用 skill、写图安全及完整插件启停均不属于本切片已验收内容。
