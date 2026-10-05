# 电路知识图景设计

本文件记录知识图景与渐进搜索设计；不是完整角色管线已完成的证据。

2026-10-02 用户确认首版 schema 与问题驱动的拆分哲学。格式保留 0.1-draft，采纳不等于已完成全流程验收；历史测试结果不重写。

<!-- spec
id: DESIGN-CIRCUIT-KNOWLEDGE-MAP
status: active
depends_on:
- DESIGN-DATASHEET-ROLE-CONTRACT
- DESIGN-KNOWLEDGE-GROUPING-PHILOSOPHY
- DESIGN-MAIN-PRODUCER
- REQ-AGENT-PIPELINE
- REQ-DERIVED-IR
references:
- DESIGN-DATA-BOUNDARIES
-->

用户已允许 knowledge 表达功能块之间的预期连接，并暂采纳首版契约；它研究应该如何设计，不能冒充当前原理图派生 IR 或引脚级网表。每任务一个 knowledge_map.json，契约见 [schema](../tooling/circuit-knowledge/knowledge-map.schema.json) 和 [字段说明](../tooling/circuit-knowledge/README.md)。使用 requirements、blocks、relations、parts、research_needs、sources、gaps，保留用户要求与研究建议的身份边界，不重复旧 features/functional_blocks，不新增知识图景共享数据库或 index/detail 流程。

main 提供用户已确认的意图，knowledge 给功能结构、选型建议、设计约束和出处。ports 是块内抽象接口，relations 连接块与接口并标注条件和流向，不包含物理引脚、实际 net、位号或几何。器件身份未知允许 null，研究候选不代表 main 已采用；main 最终选择与图上实际对象关联留给台账。research_needs 提出所需知识，不按 IC/无源类别硬编码是否读资料，不取代 main 查库和实际派发决策。研究角色默认在分配的工作区目录增量保存 knowledge_map.json，测试使用指定测试目录，main 读取实际产物整合；明确只读限制时才由 main 保存候选。

已提供 schema、合成格式示例、通用只读格式/引用校验器与 knowledge 角色参考，AMS1117 独立模拟的原样产物另见[评估](../validation/knowledge-agent-ams1117-20261002/RESULT.md)。不迁移旧产物，不添加自动编排、知识图景读取 MCP 或数据库。通用校验保证明确列出的结构/引用一致性，不证明资料、电气语义或图景完整；模拟目录的历史检查不作为生产入口。完整研究到画图编排及新 persona 端到端验收仍待实现。共享拆分原则指导知识粒度，不增加 schema 字段或固定功能分类。

备选器件用 alternative_to 指向同角色的非备选目标，避免把备选当成同时所需。互斥连接通过 conditions 明确方案选择条件，未决条件列入 gaps；included 功能块不意味着其间所有候选关系都必须执行。保持简单引用与文字条件，不新增多方案状态机；实际互斥语义仍由 main 整合判断。

<!-- /spec -->

<!-- spec
id: DESIGN-CIRCUIT-KNOWLEDGE-VALIDATION
status: active
depends_on:
- DESIGN-CIRCUIT-KNOWLEDGE-MAP
references: []
-->

使用 [validate.py](../tooling/circuit-knowledge/validate.py) 作为通用只读本地校验入口，研究角色落盘后调用，main 核对真实产物与结果；不写文件、不自动修复、不入库、不新增 MCP 工具。先检查 JSON/格式，再检查集合内 ID、全局 claim ID、块内端口、来源与对象引用、端口所属、备选目标。用户依据必须关联 user_input，外部来源必须有定位。JSON 重复键、非有限常量和读取失败明确报告，不静默取后值。

输出 valid/errors/warnings/counts 与 JSON Pointer 定位；通过退出 0，输入/结构/引用失败退出 1，用法错误退出 2。涉及非 included 块的关系只提示 main 核对方案与条件，不拒绝全部条件关系。代码不判断同角色语义、互斥条件真假、来源是否真的支持结论、图景覆盖或电气正确；不能从 valid 推导允许画图或完整管线验收。历史产物仅作只读格式回归样本。

<!-- /spec -->

<!-- spec
id: DESIGN-KNOWLEDGE-ROLE-CONTRACT
status: active
depends_on:
- DESIGN-CIRCUIT-KNOWLEDGE-MAP
- DESIGN-CIRCUIT-KNOWLEDGE-VALIDATION
- DESIGN-KNOWLEDGE-GROUPING-PHILOSOPHY
- DESIGN-KNOWLEDGE-PROGRESSIVE-SEARCH
- DESIGN-MAIN-PRODUCER
- REQ-AGENT-PIPELINE
references:
- DESIGN-DATASHEET-ROLE-CONTRACT
-->

在现有项目 skill 中按需加载 [knowledge-agent.md](../.agents/skills/cicada-schematic/references/knowledge-agent.md)，不另注册 agent_type 或嵌入 MCP harness。main 给已确认意图、真实来源/已有图景、范围、权限与参考绝对路径；角色实际读取字段说明、共享拆分哲学和 schema，不依赖父上下文/链接自动注入。研究角色仅在分配目录增量写入图景和必要研究笔记、运行已有校验器，回传路径与摘要；main 读取真实文件整合。明确禁止研究产物写入时才返回完整候选，由 main 及时落盘和真实校验。无子 agent 能力时 main 自行加载指导，不伪造派发。

角色按问题渐进研究并增量调整功能与证据，保留需求/建议、未知身份与条件、具体阻塞范围；不混入委派权限，不生成引脚网表，不代表当前 IR，不入 datasheet 库，不自行改图或再派角色。main 整合候选、查库核对精确身份和所需知识，缺项再分派 datasheet；用户让自决时的采用权仍在 main。返回本次状态、真实产物路径、校验结果、实读覆盖和剩余事项，不将完整 JSON 重复塞入 main 上下文；明确只读回退时未写文件 artifacts 为空、未运行 validation=not_run。main 确认并读取实际文件后关闭子 agent。此参考不等于自动管线/台账已实现，也不以旧模拟替代新 persona 的端到端验证。

<!-- /spec -->

<!-- spec
id: DESIGN-KNOWLEDGE-GROUPING-PHILOSOPHY
status: active
depends_on:
- DESIGN-DATASHEET-KNOWLEDGE-GROUPS
- DESIGN-MAIN-PRODUCER
- REQ-AGENT-PIPELINE
references: []
-->

围绕可独立推理的设计问题组织知识：内部保持局部因果解释链，外部通过接口、条件和稳定引用关联。不按器件、术语或原文章节机械拆分，也不按组数/字数或某一电路的预设目录确定粒度。共同支持同一决定的目标、必要关系和约束优先聚合；强耦合变化倾向合并、可独立改变的内容倾向拆分、多处复用的知识倾向共享引用。这是辅助判断，不将所有相互依赖的电路合成一个组。

按原文证据增量组织，允许拆分多个独立决定或合并重复解释。knowledge 组织任务级功能/方案决定，datasheet 组织可复用的原文器件知识；通过具体问题与条目条件对接，不强制同名/一一对应。局部问题频繁遍历过多组或单组带入大量无关内容时检查粒度/定位，但真实跨主题问题不受组数硬上限。原则共用[一个参考文件](../.agents/skills/cicada-schematic/references/knowledge-grouping.md)，由知识图景指导和 datasheet 阅读指导明确路由加载。

知识块不等于绘图功能区、物理元件集合或当前 IR。缺口说明阻塞的具体决定/保证及可继续的部分，不自动阻塞全部任务；执行权限与交付约定不混入电路 requirements。本决定不修改字段、不强制新映射文件/状态机、不改旧测试产物，不声称新的分组行为已经实际验收。

<!-- /spec -->

<!-- spec
id: DESIGN-KNOWLEDGE-PROGRESSIVE-SEARCH
status: active
depends_on:
- DESIGN-CIRCUIT-KNOWLEDGE-MAP
- DESIGN-MAIN-PRODUCER
- REQ-AGENT-PIPELINE
references: []
-->

保留旧 knowledge 的渐进搜索思想，但作为按需指导，不设必须执行的广搜→深搜阶段或固定轮数。陌生方案先发现参考设计/应用说明；明确选型、已有资料或局部问题可直接定向研究。读取正文后按功能/选型/约束缺口深入，优先原始资料，搜索语言按资料选择，不强制英文。已有结论遇到新依据允许局部修订，不无条件冻结初稿。

以本次所需功能、预期关系、选型依据与交给 datasheet 核对的问题足以让 main 推进为停止条件，不追求穷尽器件参数。重复结果不再缩小关键缺口或耗尽任务预算时回报部分结果及缺口，不为凑轮数继续搜索。资料预览与实读正文分开，假设与用户要求分开。用户选择经 main 澄清；用户授权自决时由 main 选择并记录假设。此指导不新增搜索 runtime/数据库，不声称已验证实际搜索行为。

<!-- /spec -->
