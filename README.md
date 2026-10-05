# Schematic Cicada

基于大语言模型与硬件中间表示的原理图生成及人机协作系统。毕业设计研究原型，仅面向原理图，不涉及 PCB layout。

基于 [Konnect](https://github.com/mixelpixx/Konnect) 二次开发，结合项目级 Codex skill 与 hooks，在官方 KiCad 编辑器中完成研究、绘图及人工修改后的协作解释。

## 核心能力

- 从实际原理图派生拓扑视图，不以 AI 操作记录代替设计状态。
- 受保护的实时写图，下一轮交互同步人工变化与语义选区。
- 与视图对象/依赖关联的设计依据，改图后重新判断匹配状态。
- 按需研究电路方案、增量提取 datasheet 知识，模糊查库、精确型号复用。

已完成 Windows + KiCad 11 开发构建下的多轮原型验证，包含稳压电路、STM32 最小系统及隔离知识库复用测试。无法保证通用电气正确性或生产可用性认证；多页、macOS 实测、一键安装与通用自动避障尚未完成。编排通过 skill 指导。

## 文档

- [架构与 Konnect 改造面](docs/architecture-and-konnect.md)
- [编排管线](docs/orchestration.md)
- [Knowledge agent：电路研究](docs/circuit-knowledge.md)
- [Datasheet agent 与知识库](docs/datasheet-knowledge.md)
- [MinerU 精准解析、凭据配置与资料登记](docs/mineru-and-sources.md)
- [实时 runtime、hooks、选区与决策依据](docs/realtime-collaboration.md)

完整导航见 [docs](docs/README.md)。普通说明文档不纳入 Spec Align；[spec](spec/) 保留需求/设计契约及阶段性计划，[validation](validation/) 保存测试脚本和验证记录。

项目执行指导：[英文 cicada-schematic skill](.agents/skills/cicada-schematic/SKILL.md)。详细规则按角色加载，研究产物和用户沟通不强制英文。

## 开发与许可

当前是开发工作区，尚无一键安装包。MinerU 转换需要用户自己的**精准解析 API token**，目前是 URL-only 辅助脚本而非 MCP 工具。凭据、下载包、构建产物和本机配置不提交。

我们直接修改 Konnect 并新增内部模块，基线为 `9de9d0d`（版本号 0.12.1），尚未合入 v0.13.0。Konnect 使用 **AGPL-3.0-only**，二次开发须遵守其许可并保留上游声明。

`community/Konnect/` 当前仍是独立嵌套 Git 仓库；公开发布前需整理源码纳入方式和安装说明。
