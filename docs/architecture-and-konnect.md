# 架构与 Konnect 改造面

## 系统分层

| 部分 | 负责什么 | 不负责什么 |
| --- | --- | --- |
| 官方 KiCad 原理图编辑器 | 原理图设计、人工编辑、原生选择与撤销 | 不需要修改编辑器源码 |
| 定制 Konnect MCP | 实时读写、派生拓扑、写保护、回执、依据投射、资料阅读和查库 | 不运行内部 LLM harness |
| 项目 skill | 指导 main 编排、研究角色、布局、验证与交接 | 不是确定性后台调度器 |
| 项目 hooks | 用户提交消息时发现当前图与选区变化，注入短提示 | 不常驻监听、不自动开启对话、不代 main ACK |
| 辅助脚本 | MinerU 准备、schema 校验与测试 | 不自动把所有步骤包装成 MCP 工具 |

## 我们是怎样改 Konnect 的

本项目直接修改上游源码，并在其内部新增模块，不是保持上游完全不动的外挂。当前基线是 `9de9d0dcb8fa43e54c2eff24246bfad9fd879c98`（2026-09-24，版本号 0.12.1），尚未合入 v0.13.0。

主要源码位置：

- [`sch_topology/`](../community/Konnect/crates/konnect-core/src/tools/sch_topology/)：派生模型、实时采集、选择投射、同步存储、runtime、回执恢复及受保护的原理图操作。`annotations.rs` 管理视图关联依据，`preview.rs` 提供原生绘图预览。
- [`konnect-ipc/src/`](../community/Konnect/crates/konnect-ipc/src/)：在客户端基础上新增原理图读取、创建、修改、删除、预览相关 IPC 适配。开发版接口的可用性需通过实际编辑器验证。
- [`datasheet.rs`](../community/Konnect/crates/konnect-core/src/tools/datasheet.rs) 与 [`datasheet/`](../community/Konnect/crates/konnect-core/src/tools/datasheet/)：原文访问层、JSON 知识库、schema 及测试。
- 原有工具、注册、MCP 请求处理和启动配置等文件也有修改，用于接入新能力与安全边界；因此升级上游不能简单覆盖这些文件。

外部配套在 [.agents/](../.agents/)、[.codex/hooks/](../.codex/hooks/)、[tooling/](../tooling/) 和 [validation/](../validation/)。上游的库解析、S-expression、检查与文件模式等能力尽量复用；原有文件工具并不因此全部变成实时工具。

## 三类“图景/知识”不能混淆

| 数据 | 来源与用途 |
| --- | --- |
| 任务级 `knowledge_map.json` | 电路研究形成的预期功能结构、候选与约束，不是实际引脚网表 |
| 器件 `device.json` + `groups/*.json` | 从 datasheet 提取的可复用知识，带精确身份、证据和适用条件 |
| 原理图派生 `view` | 从实际 KiCad 状态读取的器件、引脚、电气网络，是观察结果而非研究建议 |

原理图设计来源仍是 KiCad：实时任务读取编辑器当前内存，显式文件模式读取已保存文件。派生视图不靠记录 AI 操作来重建，所以已有原生图也能建立基线。视图侧结合独立持久的理由记录形成组合视图；理由本身不能凭空从原图恢复。

源码公开时仍须保留 Konnect 的 AGPL-3.0-only 许可与上游声明。当前 Konnect 是嵌套 Git 仓库，发布前需确定纳入方式，确保改造源码被完整保存。项目暂不提供一键安装包。
