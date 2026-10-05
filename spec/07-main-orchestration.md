# Main 按需编排

本轮实现项目 skill 的编排指导，不新增后台执行器；完整电路闭环另行验收，设计依据注解切片见独立决定。

<!-- spec
id: DESIGN-MAIN-ORCHESTRATION
status: active
depends_on:
- DESIGN-CIRCUIT-KNOWLEDGE-VALIDATION
- DESIGN-DATASHEET-KB
- DESIGN-DATASHEET-ROLE-CONTRACT
- DESIGN-DOCUMENT-BINDING
- DESIGN-KNOWLEDGE-ROLE-CONTRACT
- DESIGN-MAIN-PRODUCER
- REQ-BATCH-AND-VISUAL
- REQ-EDITOR-FALLBACK
- REQ-EXISTING-SCHEMATIC
- REQ-INTENT-CLARIFICATION
- REQ-SELECTION-EXPLANATION
- DESIGN-VIEW-ANNOTATIONS-V1
references:
- DESIGN-DECISION-LEDGER
- DESIGN-PROJECT-HOOK-V1
- DESIGN-RUNTIME-FACADE-V1
-->

在现有项目 skill 入口按需加载 [main-orchestration.md](../.agents/skills/cicada-schematic/references/main-orchestration.md)。main 兼任 producer，按新建、局部修改、选区解释或纯研究/布局任务进入必要环节，不固定五阶段、不每次重跑研究，不增加独立 producer、MCP 内部 harness、布局 runtime 或任务 schema。指导只作用于相关电路任务，不改变通用能力或全局配置；独立研究角色不必加载 main 编排。

需求足够就推进，实质缺项可澄清；用户要求自决时由 main 在授权内选择并明示假设，用户停止整个任务则停止执行。研究按已有 knowledge 角色在指定工作区目录增量落盘并做通用校验，main 阅读真实产物整合；图景是预期设计，不能当实际 IR。main 按问题模糊查库、精确核对身份/范围与条目覆盖，缺项才委派 datasheet，明确首次建包、已有包补缺或局部问答：首次建包默认分段通读整份已登记资料，当前电路问题不是覆盖上限；datasheet 角色增量保存所分配知识包、执行真实校验，main 核对文件与覆盖。测试/草稿不混入正式库，正式主体保存后查询派生索引，不添加 publish 或历史版本流程。研究角色只编辑所分配研究产物，不修改系统代码或图纸；明确只读限制时才返回候选供 main 保存。main 接收并读取实际文件后关闭角色，不以聊天记忆替代文件。

涉及图纸先核对实际目标与绑定，通过现有 get_schematic_context 读取当前来源、拓扑、差异和选区，hook 仅提示变化；读取整合后才确认对应交付。首次接入只读建基线，空选区不复用旧选区，无历史台账也可分析功能但不能编造原作者理由。实时写用 cicada_observe_live 和现有受保护入口，安全目标/快照/身份由 runtime 解析；成功且有有效下一令牌可连续操作，在功能块/操作组节点复核。响应不明先查回执和当前图，不盲目重发、回滚人工改动或自行解封。原理图权威状态、知识图景、历史回执始终分离。

画图请求默认帮助打开明确目标，不为纯研究/方案请求开图；目标歧义不自动切换/重绑/关闭其他窗口。确认编辑器关闭后可明确读取保存文件，研究/查库仍可用，不宣称实时选择可用。现有实时写工具无自动文件降级；关闭状态继续写图的产品目标仍有实现缺口，需要重开目标或说明未完成，不借指导假装已支持。保存是独立授权动作，不为通过验证偷偷保存或丢弃人工内容。

main 按实际符号/引脚与资料约束制定绘图计划，遵循现有功能分区指导，不把物理引脚/几何回写进图景。连接核查用实际拓扑/网表，图面核查用原生实时预览，不截桌面；现有文件 ERC 只证明对应保存来源的检查结果，不证明未保存画布。交付区分真实完成、已执行检查、保存状态和剩余缺口。对已存在的实际对象按 DESIGN-VIEW-ANNOTATIONS-V1 记录重要理由，读取同步交付时也整合注解索引，正文按需读取，不把失配理由或事后推测当原始设计意图。本决定完成的是指导/路由，不是端到端电气或行为验收。

<!-- /spec -->
