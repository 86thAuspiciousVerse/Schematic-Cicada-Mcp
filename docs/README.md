# 项目说明文档

这些是普通说明文档，不是 Spec Align 管理的需求契约。`specalign.yaml` 只管理 `spec/`；本目录说明当前实现、使用步骤与边界。机器字段以实际 schema 为准，工具能力以当前连接的 MCP 返回为准。

| 文档 | 内容 |
| --- | --- |
| [架构与 Konnect 改造面](architecture-and-konnect.md) | 上游复用、内部修改、外部配套与数据职责 |
| [编排管线](orchestration.md) | main/producer 合并、按需研究、产物交接与绘图验证 |
| [Knowledge agent](circuit-knowledge.md) | 渐进搜索、功能图景、拆分哲学、字段和校验 |
| [Datasheet agent 与知识库](datasheet-knowledge.md) | 通读、图表检查、增量知识组、适用范围和查库 |
| [MinerU 与资料登记](mineru-and-sources.md) | 凭据、URL 转换、解压包、登记配置与验证 |
| [实时协作与 runtime](realtime-collaboration.md) | 目标绑定、保护、hooks、选区、决策依据与预览 |

执行指导在 [.agents/skills/cicada-schematic](../.agents/skills/cicada-schematic/SKILL.md)，已用英文编写并按任务路由；中文文档用于解释系统，不要求每个 agent 全量加载。研究产物和用户沟通不强制使用英文。

当前完成多轮 Windows + KiCad 开发构建下的原型验证；没有宣称通用电气正确性、生产可用性、完整自动部署或跨平台验收。测试范围与结果见 [validation](../validation/)，设计契约与历史计划见 [spec](../spec/)。
