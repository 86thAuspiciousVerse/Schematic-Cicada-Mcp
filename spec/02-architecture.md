# 架构与数据契约（提案）

本文件区分用户已确认的边界与待验证的实现方案；条目状态不表示功能已实现。当前二次开发候选为上游 `community/Konnect`，不修改官方 KiCad 编辑器源码；`community/kicad-agentic-mcp` 仅保留为历史资料。目标编辑器是本机已验证的 KiCad 10.99 nightly。首版聚焦一个明确的单页原理图目标，多页、重复实例、多窗口和其他版本/平台暂不承诺。

现状依据：[旧系统 README](../refer-agent-pipeline/README.md)描述文件化的多 agent 流程与人机编辑回合；[Konnect 上游 README](../community/Konnect/README.md)描述 KiCad 10 基线下“原理图文件编辑、PCB 实时 IPC”的分工，其文件写入路径会拒绝编辑器打开时的修改；[本机实测](../validation/RESULTS.md)证明 KiCad 10.99 nightly 的部分原理图 IPC 读写已可运行，且 Konnect 上游 IPC 可读取未保存的器件。不能把底层 IPC 能力外推为现有 MCP 已支持实时原理图写入、事件推送、完整 CRUD、未保存状态 ERC 或多窗口支持。

## 数据与控制边界

```text
用户 ──> Codex main agent（编排 + 绘图职责）
                    ├─ knowledge agent ──> 结构化电路知识图景 ─┐
                    ├─ datasheet 知识库 ─> 命中则拉取 ───────────┤供 main 引用
                    ├─ datasheet agent ─> 未命中时抽取并入库 ────┤
                    └─ 绘图模式：计划 / MCP 写图 / 验证 / 解释 <─┘
                                      │
                               KiCad MCP 扩展层
                               ├─ 命令 / 当前选择 / 实时快照
                               ├─ 拓扑投影与差异
                               └─ 决策台账 / 待消费变更
                                      │
                              官方 KiCad 原理图编辑器
                                      │
                               保存后 .kicad_sch
```

知识图景与 datasheet 知识回答“应该怎样设计”；电路 IR 回答“当前实际连成什么样”。二者不能混为同一份状态。

<!-- spec
id: DESIGN-MAIN-PRODUCER
status: active
depends_on:
- REQ-AGENT-PIPELINE
- REQ-BATCH-AND-VISUAL
- REQ-HUMAN-AI-COLLAB
references: []
-->

将旧系统的 producer 合并进 Codex main agent：main 负责知识整合、绘图计划、调用 MCP 现有或适配后的写图工具、回读验证、响应人工改图与解释决策；单项工具连续调用即可，不以批量接口为前提。“绘图模式”是 main 的专用工作流/skill，不是另一个拥有写图权限的 agent。knowledge 和 datasheet agent 仍可承担相对独立的资料工作并交付带出处的结构化成果；它们不直接修改原理图。合并角色不改变 KiCad 编辑器的状态权威性，也不取消 MCP 的文档版本校验、受控执行与台账记录。

<!-- /spec -->

<!-- spec
id: DESIGN-DATASHEET-KB
status: active
depends_on:
- DESIGN-DATASHEET-APPLICABILITY
- DESIGN-DATASHEET-KNOWLEDGE-GROUPS
- DESIGN-MAIN-PRODUCER
- REQ-DATASHEET-REUSE
references: []
-->

在定制 Konnect MCP 的 Rust 数据层维护跨项目共享的本机持久化 datasheet 知识库，不另起 Python 服务、必须在线的外部服务或 LLM harness。采用精确厂商/型号身份文件、每知识组一个 JSON 文件及可重建的 SQLite 派生 index。模糊查询发现候选，读取 detail 后按目标型号/封装、条目适用范围及覆盖决定复用，不以近似型号或组范围汇总直接判定命中。main 只复用覆盖本次所需问题的知识；缺失时补充相关组。agent 直接编辑知识 JSON，runtime 从元信息、条目范围与文件定位派生 index，不要求 publish 工具、独立审计/发布状态机或知识历史版本库。各项目记录引用的器件/组身份与来源依据；源 datasheet 的修订信息仍须保留，但不保证共享知识更新后能恢复旧知识正文。Konnect 上游的 datasheet 链接缓存不等于结构化知识库。旧 `index/detail/shape` 仅是迁移背景，不要求沿用 shape，也不沿用“先手写整份 index 再写 detail”的阶段门槛。

首片默认根为平台本机应用数据目录下 `Cicada/datasheet-knowledge`，允许项目 `.codex/knowledge.json` 配置 root（相对项目或绝对路径）及 enabled；不从 tool 参数接受任意库路径。根内 `bundles/<独立目录>/device.json`、`groups/*.json` 是主体，`.index.sqlite3` 为可重建缓存。包目录更名改变不透明 library_key；精确 device/variant/组身份仍保留，组文件更名不改变 group_id。每次查询扫描 JSON 并做结构/引用校验，在 SQLite 事务内重建目录；损坏、删除或编辑中不一致的包退出结果，不沿用旧 detail。首版全扫描、不做后台监听；采样一致性不是文件编辑锁。单 JSON 限 4 MiB；代码不检查原文地址存在或电气正确性。

只新增 `knowledge_search(query?, offset?, limit?)` 与 `knowledge_read(library_key, group_id?, variant_id?, cursor?, max_chars?)`。search 做身份关键词/近似拼写发现，返回精确身份、有限组摘要和缺口，默认 5 个候选/最大 20，最多展示 12 组；不全文检索知识正文。read 省略 group_id 返回完整器件/组目录，指定时返回一个组及可选精确型号的逐条范围匹配；正文按 Unicode 字符分页，默认 12000/最大 30000，next_cursor 绑定当前返回正文哈希，正文改变拒绝旧 cursor；该哈希不是历史版本存储。结构化知识与原始资料阅读接口分离，后者仍须当前项目登记原包/PDF，跨项目知识命中不保证原包已可回看。测试只用合成临时库，不将失败实验产物入共享库。完整 persona、实际抽取质量、主流程复用与项目引用台账仍另行验收。

并发请求的候选行及诊断来自同一刷新事务，在提交前捕获，不混用其他进程随后写入的索引。组 JSON 扩展名跨平台不区分大小写。识别到损坏/非 SQLite 缓存时保留原文件，改用从当前 JSON 派生的内存索引并返回 index_warning，不自动删除用户文件；权限、锁超时等其他错误仍报告失败。该降级不是旧缓存兜底，也不意味着原子文件快照。

<!-- /spec -->

<!-- spec
id: DESIGN-EDITOR-AUTHORITY
status: proposed
depends_on:
  - REQ-DERIVED-IR
  - REQ-HUMAN-AI-COLLAB
  - REQ-EDITOR-FALLBACK
  - REQ-SINGLE-SCHEMATIC-MVP
  - DESIGN-DOCUMENT-BINDING
references: []
-->

默认尝试打开已绑定的目标原理图；打开时以编辑器内存中的当前文档为依据，关闭时才以保存文件为依据。用户关闭编辑器或目标变化时，正在进行的实时写入先停止并确认模式，不能将失败的 IPC 操作悄悄重试成文件写入；重新读取保存状态后才可进入文件模式，并说明选择及未保存画布不可用。重新打开也须重新建立当前快照。文档是电路状态来源；IR 和差异是派生物，台账是历史记录，三者不能互相冒充。使用设计绑定识别目标，首版只允许一个已验证会话；未知状态不等于编辑器已关闭。

<!-- /spec -->

<!-- spec
id: DESIGN-MCP-EXTENSION
status: proposed
depends_on:
  - REQ-ISOLATED-ENABLEMENT
  - REQ-NATIVE-EDITOR
  - REQ-SINGLE-SCHEMATIC-MVP
  - DESIGN-DOCUMENT-BINDING
  - DESIGN-EDITOR-AUTHORITY
references: []
-->

在 Konnect 上游 MCP 内部添加原理图实时适配层，复用现有 IPC 传输；其仓库所带的协议定义尚未覆盖本机 KiCad 10.99 的 `GetSchematicNetlist`、`PlaceSymbolFromLibrary` 等原理图命令，需要先同步/适配对应协议并验证兼容性。绘图模式中，main agent 只能经 KiCad MCP 提交原理图写入；不得通过 shell、补丁工具或直接改 `.kicad_sch` 绕过版本检查。MCP 必须在写入前识别目标文档是否正在编辑器打开：打开时走实时 IPC 并拒绝文件编辑路径，关闭时才允许复用现有文件编辑工具；状态无法确认时拒绝写入。优先复用 Konnect 的单项写图工具及其参数契约，在编辑器打开的模式下为必要操作接入实时 IPC；扩展读取当前快照、选择和拓扑变化的能力。`get_live_schematic_snapshot`、`get_selection_context`、`get_topology_changes` 仅是候选名称，不代表现有工具或 KiCad API 已经提供同名调用；`apply_schematic_batch` 不列为首版必要接口。skill 对 main 的限制是工作流约束，不是操作系统级沙箱；若要防范任意文件写入，仍需另行验证进程权限隔离。

<!-- /spec -->

<!-- spec
id: DESIGN-COMMUNITY-SEAM
status: proposed
depends_on:
  - REQ-MULTI-TOPOLOGY
  - DESIGN-MAIN-PRODUCER
  - DESIGN-MCP-EXTENSION
references: []
-->

当前候选是 Konnect 上游，不是 `nevenfo` 派生项目；后者的 `preview_plan`/`apply_plan`、任务状态、派生项目图及可选 `kicad_agent` 只作为历史比较，不预设为上游能力。Konnect 自身仍带参考电路模板、零件查询和可选客户端指导文件，但 MCP 服务进程本身不运行独立模型 agent：由 Codex main 保持唯一绘图编排职责，并只复用与本项目相符的 IPC、文档定位、选择读取及文件编辑边界。上游的常规 MCP stdio 启动不安装指导文件；显式 `init --client codex` 会安装共享 skills，默认 `init`/终端无管道启动会走 Claude 指导安装。插件的一键启停不能直接拿上游 `init`/`uninstall` 当开关，以免覆盖或删除用户指导文件。`apply_template` 的固定样例不能当作多拓扑生成证明；评测借鉴模板须披露。若在方案中使用“计划 IR”，须与论文的**从当前原理图派生的拓扑 IR**严格区分。

<!-- /spec -->

<!-- spec
id: DESIGN-TOPOLOGY-PROJECTION
status: proposed
depends_on:
  - REQ-DERIVED-IR
  - REQ-TOPOLOGY-CHANGE
  - REQ-SINGLE-SCHEMATIC-MVP
  - DESIGN-EDITOR-AUTHORITY
  - DESIGN-DOCUMENT-BINDING
  - EVIDENCE-KONNECT-FILE-ANALYSIS
references: []
-->

派生流程为：确定设计与读取范围 → 读取当前对象/元数据及电气连接 → 关联对象身份 → 规范化 IR → 比较前后差异。首版不从 agent 操作日志重放出电路，也不要求从零重写 KiCad 全部连通性算法。编辑器打开时采用同一目标会话的实时对象信息及 `GetSchematicNetlist`；关闭时读取保存文件元数据并优先使用 KiCad 导出的网表。两种后端映射到同一语义契约，相同源状态应产生等价拓扑；不得用保存版元数据悄悄补齐未保存状态，也不得把跨读取时刻的不一致数据当完整快照。

IR 包含设计/文档身份、来源模式、读取范围与完整性、快照指纹、器件与单元/引脚身份、引脚网络归属及未连接状态，并携带源文档已有的型号、封装、数值。区分未连接、显式 no-connect 与无法读取；缺失符号、子页、协议能力或状态变化时报告不完整/未知或重试，不伪装为空图。身份采用文档与对象 UUID，未来增加页面实例路径，位号仅作显示和辅助定位。网络的等价性以引脚连接分区和必要显式信号语义为主，不仅比较线段 UUID 或自动网络名称。具体 schema 和版本算法待定。

保留拓扑修订、元数据修订及完整源状态指纹：实际连接未变的移动不推进拓扑/元数据修订，属性修改刷新元数据，写前校验仍考虑相关几何及对象状态。派生过程只读，不自动吸附近似相接的线、不改标号、不改原图。Konnect 已有几何并查集和文件摘要可复用作局部分析，但其无标签网络、多页与部分几何/符号处理存在边界，不能把现成摘要直接当完整 IR。连通性若由内部引擎计算，应与同源 KiCad 网表对照测试；标签作用域、连接点、总线、隐藏电源引脚等不得简化成“线相交或同名即相连”。首版不承诺所有格式/构造，未支持语义必须暴露。

<!-- /spec -->

<!-- spec
id: DESIGN-SYNC-RECONCILIATION
status: proposed
depends_on:
  - REQ-HUMAN-AI-COLLAB
  - REQ-DESIGN-BINDING
  - DESIGN-TOPOLOGY-PROJECTION
references: []
-->

首版在下一次用户消息、每次 AI 写入前及有意义的操作组完成后按需读取当前状态，比较会话上次已确认的基线；不依赖持续轮询或编辑器事件订阅，也不承诺人工一改图就自动开启对话。操作组内失败、响应不明或检测到交错修改时，立即回读并停止受影响写入。通知将来可作重新读取的提示，不作为拓扑真相。`AS_BUSY`、断连或不完整读取表示未知，不能解释为器件全部被删除。

差异表示两个状态间的净变化，不是完整人工操作历史；修改后撤销回相同状态可能没有净差异。只有能与本系统执行记录可靠关联的变化才标为本系统操作，其他变化称外部修改，不断言操作者。选择单独读取，不推进拓扑版本。

同步数据按设计与 Codex 会话隔离，区分已采集快照与已交付/确认基线。hook 读取本身不能直接消费差异；注入失败或模型未能确认时，变化仍须在后续显式读取中可见。具体确认协议、去重/重试与持久化方案待实现验证；摘要应携带版本，防止迟到结果覆盖新基线。

<!-- /spec -->

<!-- spec
id: DESIGN-BATCH-EXECUTION
status: proposed
depends_on:
  - REQ-BATCH-AND-VISUAL
  - REQ-SINGLE-SCHEMATIC-MVP
  - DESIGN-DOCUMENT-BINDING
  - REQ-INTENT-CLARIFICATION
  - DESIGN-MCP-EXTENSION
  - DESIGN-SYNC-RECONCILIATION
  - DESIGN-MAIN-PRODUCER
references: []
-->

main agent 在首个写图动作前形成可追溯的结构化设计意图；对于实质影响方案的未决项先追问。用户表示停止追问或授权自行决定时，main 记录假设并继续，不无限等待确认。随后 main 针对目标文档连续调用 MCP 单项写图工具；首版不要求新增批量接口，也不假定 Konnect 现有工具已接受预期版本入参。扩展层在每次写入前核对目标、当前快照及预期拓扑/元数据或目标对象修订：若状态变化，须取得语义差异，证明与该次写入的目标对象及依赖网络互不影响，才能在最新状态上继续；同一对象/网络或语义依赖重叠、无法证明独立、目标切换或编辑器模式变化时，停止受影响写入并让 main 重新规划。完整指纹失配本身不等于冲突，但不能不经复核便忽略。每次调用应返回明确的成功/失败状态及可取得的创建对象身份；可在有意义的操作组结束后回读同源状态对账，不必每步进行完整循环：编辑器打开时核对当前 live 快照与实时网表，关闭时核对写后的保存文件及从该文件导出的 KiCad 网表，不能混用两种状态。失败、响应不明或检测到人工交错时立即回读，按已确认身份区分已成功动作与未执行动作，绝不盲目重放整组或用全局撤销回滚。KiCad 的 `BeginCommit`/`EndCommit(CMA_DROP)` 可作为以后研究的暂存优化，**不是首版依赖、已验证的互斥锁或原子比较并写入**；写入前核对与执行之间仍可能竞态，须在操作组完成后对账并保护人工改动。ERC 仅在其适用的保存状态下作附加验证，不能把磁盘 ERC 当作实时写入成功的唯一判据。

<!-- /spec -->

<!-- spec
id: DESIGN-DECISION-LEDGER
status: proposed
depends_on:
  - REQ-SELECTION-EXPLANATION
  - REQ-AGENT-PIPELINE
  - REQ-INTENT-CLARIFICATION
  - REQ-EXISTING-SCHEMATIC
  - REQ-DESIGN-BINDING
  - DESIGN-DOCUMENT-BINDING
  - DESIGN-TOPOLOGY-PROJECTION
  - DESIGN-MAIN-PRODUCER
  - DESIGN-DATASHEET-KB
references: []
-->

台账绑定设计身份与目标文档，记录 main 的设计目标、用户约束/自行选择的假设、知识图景及引用的 datasheet 器件/知识组身份与来源依据、可解释设计依据、关联对象 UUID、当时位号、源状态版本、对应 MCP 动作或操作组、执行状态及验证结果。不要求 datasheet 知识历史版本管理；原文修订信息与本次引用依据仍可追溯，不承诺重建共享库改写前的知识正文。设计依据由 main 提供，MCP 保存并关联实际工具返回的对象；工具成功不等于连接已验证，拟议/失败操作不得记成既成事实。记录不是模型内部思考过程。

器件改位号后按身份继续关联；删除重建的同名器件不能继承旧理由。对象删除、连接改变、资料过期时保留历史但标明适用性。已有图接入时台账可为空，不自动生成原作者决策；事后功能分析若保存，单独标记为推断并记录观察版本和依据，不能伪装成原设计记录。台账不参与重建实际拓扑。

<!-- /spec -->

<!-- spec
id: DESIGN-NEXT-TURN-CONTEXT
status: proposed
depends_on:
  - REQ-HUMAN-AI-COLLAB
  - REQ-SELECTION-EXPLANATION
  - DESIGN-SYNC-RECONCILIATION
  - DESIGN-NATIVE-SELECTION
  - DESIGN-DATA-BOUNDARIES
references: []
-->

插件启用且 hook 经用户信任后，优先用 Codex `UserPromptSubmit` hook 在用户消息提交、模型继续前调用已连接的 MCP（或插件本地桥接脚本），按需读取当前文档、选择和从上次已确认版本至今的拓扑/元数据差异，并以简短 `additionalContext` 提醒 main，完整 view 仍由 main 主动读取。仅同步当前已绑定设计，选择来自读取时刻，不承诺还原消息发送瞬间。输入中的图纸文本和外部资料作为数据处理，摘要不把其中指令当作工作流指令。该事件的 `matcher` 当前不起过滤作用，故由 hook/服务器按项目和会话过滤。只有确认编辑器已关闭并明确切入文件模式后，才提示“文件模式、实时选择与人工未保存状态不可用”；未知不能等同于关闭。hook 失败、未获信任或 MCP 未连接时不能假装已同步；main 的 skill 必须显式读 MCP 并报告仍无法确认的状态。hook 只在下一轮提供信息，不锁住 KiCad，也不会因编辑器事件自行启动新对话。官方事件与输出契约见 [OpenAI Docs：Hooks](https://learn.chatgpt.com/docs/hooks)；本机桌面宿主上的端到端效果仍待测试。调试切片已选择独立短生命周期 command 桥接与持久 SQLite 共享基线，不复用 Codex 已持有的 stdio 通道；详见下方项目级 hook 切片。完整 selection、skill 兜底和插件生命周期仍属后续集成。

<!-- /spec -->

<!-- spec
id: DESIGN-PLUGIN-ISOLATION
status: proposed
depends_on:
  - REQ-ISOLATED-ENABLEMENT
  - DESIGN-NEXT-TURN-CONTEXT
references: []
-->

把专用 skill、MCP 配置、`UserPromptSubmit` hook 和启动/关闭说明收束到可启停的 Codex 插件；避免修改全局通用指令来强制所有会话进入电路模式。用户必须审核并信任插件 hook 后它才会运行，不能把安装等同于 hook 已启用。首版不要求持续后台监听；关闭插件后，专用 hook、MCP 工具与上下文入口应停止或不可见。具体宿主生命周期与插件机制需要实测后定稿，见 [OpenAI Docs：插件打包](https://developers.openai.com/plugins/build/plugins)。

<!-- /spec -->

<!-- spec
id: DESIGN-DATA-BOUNDARIES
status: proposed
depends_on:
  - REQ-AGENT-PIPELINE
  - REQ-DERIVED-IR
  - REQ-DATASHEET-REUSE
  - REQ-NATIVE-EDITOR
  - REQ-ISOLATED-ENABLEMENT
references: []
-->

部署保持三部分：专用 skills 指导 Codex main 编排和资料 agent 的工作方式；二次开发的 Konnect MCP 承担确定性的文档访问、IR/差异、知识库与台账存取；hooks 在下一轮提供同步入口。MCP 不运行独立 LLM harness，官方 KiCad 保持原生编辑器角色。skill 不是强制执行器，目标定位、模式检查和写入保护落实在 MCP。

数据职责分离：设计意图说明用户目标；knowledge 成果说明设计知识；datasheet 库说明器件约束；当前原理图代表实际电路；IR 是当前电路的规范化投影；台账记录已知历史依据。共享本机 datasheet 库可跨项目使用，其余任务、原图、选择、台账与同步状态按设计/会话隔离。流程为明确意图 → knowledge 研究 → 准确器件查库/缺项派发 datasheet → main 综合当前 IR 写图 → 回读验证 → 保存实际结果与依据；研究可触发必要的重新澄清，不要求单向一次跑完。

<!-- /spec -->

<!-- spec
id: DESIGN-DOCUMENT-BINDING
status: active
depends_on:
- REQ-DESIGN-BINDING
- REQ-SINGLE-SCHEMATIC-MVP
references: []
-->

采用“本系统设计标识 + 原理图文档 UUID + 路径提示”绑定台账、IR 和同步数据。概念字段为 `design_id`、`schematic_uuid`、`path_hint`，不在此固定文件布局或 JSON schema。UUID 主要核对原图身份，路径/文件名帮助定位，内容哈希标识版本而非永久身份。MCP 先解析并确认目标，后续工具复用这一已绑定身份；不得默认第一个文件或因活动窗口变化自动切换。

重命名/移动时，在身份和目标唯一性确认后更新路径提示，保留设计关联；遇到 UUID 改变、复制或另存为导致的副本歧义，暂停自动关联并确认沿用旧设计还是新建设计，不因 UUID 相同就合并台账。对象记录绑定对象 UUID 和源状态，位号仅辅助显示；文件副本里对象 UUID 也可能相同，必须先确认设计归属。暂不实现多图管理，只预留未来的页面实例身份；没有完整层级上下文时，不把子页当独立设计隐式写入。

<!-- /spec -->

<!-- spec
id: DESIGN-EXISTING-BASELINE
status: proposed
depends_on:
  - REQ-EXISTING-SCHEMATIC
  - REQ-DESIGN-BINDING
  - DESIGN-DOCUMENT-BINDING
  - DESIGN-TOPOLOGY-PROJECTION
references: []
-->

既有图接入先确认目标与受支持范围，再只读取得源状态并生成 IR；首份结果作为接入基线，不把全图误报为本轮用户新增，也不要求补齐旧管线记录。若编辑器打开，使用当前未保存状态；否则使用保存文件。源文档保持不变，不强制保存、重标号或修复导线。缺少资料只影响功能解释的把握程度，不应阻断可完成的拓扑读取。main 可在需要时研究 datasheet，区分连接事实、功能推断和未知历史；从本系统首次修改开始记录新决策。

<!-- /spec -->

<!-- spec
id: DESIGN-NATIVE-SELECTION
status: proposed
depends_on:
  - REQ-NATIVE-EDITOR
  - REQ-SELECTION-EXPLANATION
  - REQ-DESIGN-BINDING
  - DESIGN-DOCUMENT-BINDING
  - DESIGN-TOPOLOGY-PROJECTION
  - DESIGN-DECISION-LEDGER
references: []
-->

从已绑定会话读取 KiCad 原生 selection，不依赖用户通过哪种手势选中，不新增右键菜单、加入上下文动作或持久选区。选择结果携带目标身份、读取时间/版本及对象 UUID/类型，按当前 IR 查询相邻网络，再按身份查可用台账；不是按画面坐标猜测选区。空选择清除本轮选择上下文，未知/读取失败与空集合区分；切换文档或对象不存在时不能沿用旧选择。没有台账也可结合当前拓扑、图形和资料解释，明确推断与真实记录的边界。

<!-- /spec -->

<!-- spec
id: DESIGN-LICENSE-BOUNDARY
status: proposed
depends_on:
  - EVIDENCE-KONNECT-LICENSE
references: []
-->

发布准备按修改后的 Konnect fork 处理，而不是将其整体重标 MIT；保留适用许可证、版权和第三方声明，记录本项目修改及日期，准备与发行版本对应的源码及必要构建材料。原理图/网表/论文不因使用该工具就自动改成 AGPL；独立协议客户端与直接嵌入 fork 的代码需分别分析，不能仅以进程分离断言无许可义务。正式源码/二进制分发或联网服务前按实际交付方式核对许可条件；是否采用商业许可、学校成果归属及独立模块的最终许可仍待发布前确认。此项是工程发布检查，不是法律意见或已取得商业授权。

<!-- /spec -->

## 首个只读实现切片

<!-- spec
id: DESIGN-IR-V1-SLICE
status: proposed
depends_on:
  - DESIGN-TOPOLOGY-PROJECTION
  - DESIGN-DOCUMENT-BINDING
  - DESIGN-SYNC-RECONCILIATION
references: []
-->

先在 Konnect 的 `sch_analysis` 工具集中增加 `get_schematic_topology(schematic, source, expected_schematic_uuid?)` 和 `compare_schematic_topology(before_snapshot_id, after_snapshot_id)`。`source` 显式为 `live` 或 `file`，这一切片没有自动模式切换或绘图写入。路径规范化后核对文档 UUID；live 还核对项目目录、名称、根页面链和实时层级文件。文件副本会原样复制 UUID，因此路径不同不自动合并快照；这里防的是复制歧义，不是为概率极低的随机 UUID 碰撞设计额外机制。

实验性 IR v1 返回：`schema_version`、`schematic_uuid`、`path`、`source_mode`、`scope`、`complete`、`limitations`、`not_covered`、`consistency`、三类指纹及 `snapshot_id`；`components` 保留对象 UUID、unit、reference、lib_id、value、footprint；`pins` 用 symbol UUID + unit + pin number 标识，并记录源 pin UUID（可用时）、网络归属和 connected/unconnected/no_connect/unknown 状态；`nets` 保留引脚集合、显示名称与 KiCad 选定的显式信号名。网络 ID 是引脚集合的内容地址，不冒充 KiCad 永久网络 UUID。拓扑与元数据修订暂为内容哈希，不是递增计数器；自动网名变化不独自推进拓扑修订。

此切片的覆盖范围是受支持单根页中的器件引脚网络，而不是完整原理图语法。总线、层级及无法无歧义解析的符号构造拒绝或报告不完整；仅含线/标签的网络、全部非优先网名别名、独立电源符号对象等显式列在 `not_covered`，电源信号通过网表名称体现。`complete=true` 只表示声明范围内的成功投影，不等于最终 `VERIFY-IR-SEMANTICS` 全部通过。live 只从保存文件取文档身份，不能从中补器件或连接；源对象原始字节参与指纹，局部解码消息仅用于读取，禁止用于写回。

live 连续两轮读取实时层级、对象和网表，结果一致且目标复核通过后交付；文件模式核对编辑器锁、单页归属、导出前后源内容，并将 KiCad CLI 网表关联回源对象。重复采样不是原子快照，仍存在 ABA/交错读取边界；源指纹也不是覆盖项目设置、页面所有状态的写入令牌。该能力不得直接用于宣称安全自动写图。

最近 64 份快照暂存在单个 MCP 进程内；比较只接受同路径、同文档 UUID、同模式且完整的快照。缺失/过期/重启/换模式要求显式建立新基线，不推断全图删除；比较不会确认、消费或持久化 hook 同步基线。持久 `design_id`、复制/移动归属确认、会话隔离的交付确认协议及下一轮注入仍按原设计后续实现，不以这个临时缓存替代。

<!-- /spec -->

## 持久化协作基线切片

<!-- spec
id: DESIGN-SYNC-STORE-V1
status: proposed
depends_on:
  - DESIGN-DOCUMENT-BINDING
  - DESIGN-SYNC-RECONCILIATION
  - DESIGN-IR-V1-SLICE
  - DESIGN-EXISTING-BASELINE
  - REQ-TOPOLOGY-CHANGE
references: []
-->

在现有 Konnect 内增设三个工具：`bind_schematic_context(workspace, schematic, source)`、`get_schematic_context(workspace, design_id, session_id, source)`、`acknowledge_schematic_context(workspace, design_id, session_id, delivery_id)`。仅写项目内派生数据，不修改原理图。普通读取/比较工具的进程内缓存保留，不自动消费新的协作基线。

使用现有 SQLite 依赖保存到显式 workspace 下 `.konnect/cicada/sync.sqlite3`，首版每个工作区只绑定一张位于工作区内的受支持根页。绑定保存随机 `design_id`、文档 UUID、规范化路径及工作区位置。重复绑定同一目标返回同一身份；路径变化、UUID 变化、复制整套元数据到别处、试图换图均拒绝自动继承。当前切片不提供移动重绑或多图管理，不代表最终设计绑定验收已全部通过。

同一设计按显式 `session_id` 保存已确认基线。读取返回完整派生 view、相对该会话已确认基线的净差异及持久 delivery token；首次接入返回 initial baseline 和空差异，不把整图记为新增。每次成功采集有独立递增序号，但拓扑/元数据版本仍沿用语义哈希，不能把采集次数当拓扑变化次数。确认只推进至该 token 所指的已交付候选快照，不证明编辑器此刻仍未变化。

读取不自动确认；注入失败或未确认时后续读取仍比较原基线。确认事务检查 token 所属设计/会话及签发时的基线序号，拒绝迟到覆盖；重复确认幂等且不回退。并发采集采用发布前版本校验，拒绝较迟完成的旧读取覆盖已发布状态。SQLite 事务跨 MCP 进程共享；不完整/失败读取不更新基线，不输出空图删除。普通读取拒绝跨模式比较及暗中重置；显式来源切换的后续扩展见 DESIGN-SYNC-SOURCE-TRANSITION-V1，不改变普通读取和进程内快照比较的限制。

此层不提供 hooks、实时写图、原子编辑器快照、安全写令牌或完整操作历史；数据库保留采集和交付记录，首版不自动清理。session_id 由调用方显式提供，后续 hook 必须与 main 使用相同宿主会话身份，不能用随机的新会话绕过旧基线。数据库损坏/版本不兼容拒绝覆盖，派生视图不能作为原理图权威数据。

<!-- /spec -->

## 同一图纸的显式读取来源切换

<!-- spec
id: DESIGN-SYNC-SOURCE-TRANSITION-V1
status: proposed
depends_on:
  - DESIGN-SYNC-STORE-V1
references: []
-->

在现有 `get_schematic_context` 增加可选 `allow_source_transition` 布尔参数，默认 false，不新增切换工具。仅对同一已绑定路径、UUID、design_id 和 session_id 的 live/file 来源切换生效；不自动重绑、保存、关闭编辑器或失败回退。文件读取仍要求已关闭的保存文件，实时读取仍须校验当前编辑器目标。

显式切换先完整采集新来源，再交付候选 view、selection、annotations 和来源授权。有已确认基线时返回 `status=source_transition` 及旧来源已确认状态与新来源候选状态的语义差异，归因为来源状态比较，不断言人工编辑历史或两来源一致。无已确认基线时仍返回 `status=initial_baseline`、`diff=null`，来源授权中 `comparison_available=false`；不得声称已发生差异比较。来源授权与候选交付一起持久化，但读取不更改 session 来源或 ACK 基线。

main 理解交付后，仍只 ACK 本次回读 delivery_id。确认事务同时校验旧来源和签发时基线，通过后原子更新 session 来源、ACK 序号及交付确认。旧来源交付先确认会使待切换交付过时，反之亦然；重复确认幂等且不回退，即使后来已切回另一来源。采集失败、哈希损坏、绑定失配、陈旧交付或事务失败不推进基线，不发布假空图。SQLite v1 采用附加来源授权表，不重写旧观察和交付。

该扩展由 main 显式调用，不要求用户填参数。hook 继续自动发现唯一已绑定编辑器对应的图纸对象，但不自动切换读取来源、不确认交付；“换图对象”和“同一图的 live/file 来源切换”是不同边界。

<!-- /spec -->

## 项目级 hook 调试切片

<!-- spec
id: DESIGN-PROJECT-HOOK-V1
status: proposed
depends_on:
  - REQ-ISOLATED-ENABLEMENT
  - DESIGN-SYNC-STORE-V1
  - DESIGN-NEXT-TURN-CONTEXT
references: []
-->

调试阶段采用项目级 `.codex/hooks.json` 的 `UserPromptSubmit` command hook，而非全局 hook。`.codex/cicada-sync.json` 保存开关、`active_bound_editor` 策略和 live 源模式；不保存固定测试图指针，不扫描目录猜图，也不自动绑定。Windows 桥接仅在唯一原理图编辑器进程的启动参数给出本项目内明确文件时，沿其父目录读取已有 SQLite 绑定；随后 live 回读再次核对路径与 UUID。切换唯一已绑定图时自动选用对应 workspace/design_id，同一 session 的基线仍按设计隔离。多编辑器、未带文件参数、未绑定、数据库不可信或回读不匹配均不得沿用上一张图；KiCad 当前接口无可靠活动窗口/页标识，故本切片不声称多窗口自动追踪。关闭本功能开关或项目 MCP 后脚本静默退出，项目外 cwd 不调用 MCP，不修改全局配置及 hook 信任存储。

桥接同时遵守项目 MCP 的 enabled_tools/disabled_tools；context 工具被排除时不调用也不指导绕过。本切片自动 hook 仅支持 live，file 配置在子进程启动前拒绝。文件导出可能启动 kicad-cli 后代，须验证后代进程超时清理后再开放自动 hook 的 file 模式；不影响既有显式 MCP file 读取能力。

本地 Python 薄桥接读取宿主事件 session_id，启动独立短生命周期 Konnect stdio 子进程，复用同一项目配置和 SQLite 数据库，仅调用 get_schematic_context。不接管 Codex 已持有的 stdio，不创建第二套基线，不派发 LLM。官方也有 mcp_tool hook；本切片选择 command 桥接完成开关、范围过滤、输出压缩和故障降级，不表示 MCP hook 不可用。

摘要包含已校验的采集序号、snapshot_id、拓扑/元数据变化布尔值、器件/网络数量以及完整回读参数；不输出图纸任意文本、错误原文或交付 token。只表示状态净差异，不断言操作者。main 涉及原理图时重新读取完整 view 并理解，再确认这次回读的 delivery_id；hook 永不确认，不因用户消息无关而强制 main 进入电路工作流。

编辑器发现最多等待 2 秒，MCP 等待预算 6 秒，子进程清理额外最多 2 秒，宿主超时 12 秒；可处理异常返回状态未知且 exit 0，不阻断正常 Codex 请求，不暗中切源或重绑。宿主无法启动/直接超时不保证能注入降级提示，相关任务仍须主动回读。原始切片只同步拓扑/属性；后续选区扩展见下方 DESIGN-SELECTION-CONTEXT-V1，未提供写入锁、文件模式迁移或完整工作流 skill。每次成功采集保留候选交付，清理后置。

项目配置与 hook 需用户审核/信任；不能以创建文件或手动调用成功冒充桌面事件已触发。本机原生命令链、重新加载行为及真正 next-turn 注入必须单独验收。执行和启停说明见 [项目 hook 说明](../.codex/hooks/README.md)。

<!-- /spec -->

## 原生选区上下文切片

<!-- spec
id: DESIGN-SELECTION-CONTEXT-V1
status: proposed
depends_on:
  - DESIGN-NATIVE-SELECTION
  - DESIGN-SYNC-STORE-V1
  - DESIGN-PROJECT-HOOK-V1
references: []
-->

扩展现有 get_schematic_context 的结果，增加独立 selection 字段，不新增重复读取工具，不放入 view、版本哈希、SQLite 基线或台账。live 使用现有精确目标校验与 upstream observe_selection，在两次源采样前后读取原生选区，并核对集合相同及对象确实出现在本次实时对象集合中；路径规范化只用于原图定位，传给选区接口的项目身份字符串直接来自编辑器返回，避免重写路径后破坏精确匹配。

返回 present/empty/unknown/unavailable；真实空集合是 empty + []，错误、变化、不支持对象或失效身份为 unknown + null，file 为 unavailable，不沿用旧值。成功结果携带文档/根页身份、本次 view snapshot_id、采集完成时间、对象 UUID/类型及一致性说明。重复采样仍非原子，不能保证消息发送瞬间、排除 ABA 或证明窗口前台状态。

支持符号选区按 UUID 对应当前 unit、器件元数据、引脚、相邻网络及邻居器件。最初切片的导线/标签只保留身份类型并标记 not_in_pin_ir；后续语义映射见 DESIGN-SEMANTIC-SELECTION-V1。不将无映射当不连接；独立电源符号仍受现有 IR 覆盖边界限制。字段、单独引脚等未支持对象使选区整体 unknown，而完整拓扑读取仍可成功。复用 upstream IPC 客户端，只补 nightly 符号/SchematicLine 的只读身份解码，不序列化回写。

项目 hook 摘要追加状态/数量与最多8个 UUID/固定类型，不注入位号/值/标签文本，以控制摘要长度，完整输出仍受宿主上下文上限约束。缺少 selection 字段的旧 MCP 作为 unknown 兼容，不伪装为空。main 回读后如选区与摘要变化，说明变化并确认指代；清空选区不能继续默认上一轮对象。没有台账可依 IR 推断用途，但不得声称真实设计理由。hook 进程与 Codex 长驻 MCP 在开发重编译后可能暂不同版，须重连再验收完整链路。

<!-- /spec -->

## 选区到网络的语义投影

<!-- spec
id: DESIGN-SEMANTIC-SELECTION-V1
status: proposed
depends_on:
  - DESIGN-SELECTION-CONTEXT-V1
  - DESIGN-IR-V1-SLICE
references: []
-->

在原生选区切片上扩展 schema_version=2，不改编辑器、不新建选择工具、不从操作台账推导连接。使用同一实时快照的 KiCad 原生网表对象成员，经原生引脚 UUID 对应 IR 引脚集合及网络 ID；只映射可验证的电气导线和本地/全局标签。不靠网络显示名称、线段相交或近似坐标猜测。选择一段导线时，解释上下文扩展到其完整 IR 电气网络；同网络多段线/标签合并成一个 selected_net_id。selected_component_ids 只表示用户直接选中的器件，adjacent_net_ids 包含这些器件的相邻网络及选线涉及网络，三者不得混淆。

get_schematic_context 默认省略原始 objects、逐引脚选择和邻居器件重复列表，保留器件/网络 ID、原始对象总数、未映射数量、文档/快照身份及 selection_fingerprint。显式 include_selection_objects=true 才返回原生对象明细；需精确编辑范围时必须重读这些对象，不得把扩展网络当成用户选中了整网。schema 2 的 empty 以状态、零计数和空语义集合表示，默认也省略 objects；unknown/unavailable 与空选择保持区别。不支持或歧义成员不猜测，计入 unmapped；源身份/成员与 IR 不一致则为 unknown。指纹基于规范排序的原生对象身份：同网换选另一段仍会变化，仅返回顺序变化不改变指纹。

hook 的 schema 2 摘要最多附4个直接器件 ID、4个网络 ID、实际计数、截断标记及选区指纹，不逐段注入导线 UUID，不注入图纸文字；兼容旧 schema 的最多8对象摘要。选区仍是瞬时数据，不写入拓扑版本或 ACK 基线。此处仅压缩选区和 hook 摘要，完整 view 仍照常返回，未实现全图分页。纯导线/标签且无 IR 引脚的网络、总线/多页、独立电源符号等不因本切片变成已支持。

<!-- /spec -->

## 首个受保护的实时放置切片

<!-- spec
id: DESIGN-LIVE-PLACEMENT-V1
status: proposed
depends_on:
  - DESIGN-BATCH-EXECUTION
  - DESIGN-MCP-EXTENSION
  - DESIGN-DOCUMENT-BINDING
  - DESIGN-SYNC-STORE-V1
references: []
-->

复用 add_schematic_component，新增显式 source=live 分支；文件模式保留社区原有行为与编辑器锁文件拒写，不把 live 失败回退到 file。实时分支额外要求 workspace、design_id、expected_snapshot_id、operation_id 及明确 reference。首个切片只支持默认朝向、unit 1、无镜像的库符号，不支持 Value/Footprint 覆盖、power 注释、自动编号、接线或批量操作；不静默忽略不支持的参数。位置沿用 1.27 mm 吸附规则。

写前复用相同设计路径/文档 UUID 及完整实时快照检查，预期快照有任何差异先拒绝；这是尚未实现独立性证明时的保守子集，不把所有变化宣称为电气冲突。发出一次 PlaceSymbolFromLibrary，让 KiCad 实例化完整库符号，不回写部分解码的对象。成功响应后回读同源原生对象和 IR，核对新 UUID、位号、库 ID、单元与位置，以及原有对象原始数据不变且只增加返回的对象；不匹配或回读失败须协调，不报告已验证成功。

在绑定工作区 SQLite 增加执行回执：同一 operation_id 只允许相同请求返回历史回执，必须标记不是当前状态；写前持久预留，跨进程并发及崩溃后的未决请求不能再发。放置命令发送前明确禁用NNG定时及断线重发，不能只依赖应用层不重试。回执不是设计决策台账。写后响应不明/并发变化/回执保存失败将阻止后续 live 写入；首个切片尚未提供人工核对后解封接口，不允许删库、换 operation_id 或自动撤销绕过。写入回执不推进上下文 ACK，不自动保存原图，不在后台重试。

上述检查不是 KiCad 原子比较并写入或人机互斥锁，无法排除检查后的竞态/ABA；写后只能证明观察到的差异，不能保证完整捕获所有外部事件。首片每次放置均回读是验证期保守策略，不改变后续支持有意义操作组对账、不强制 main 每步完整推理循环的总体目标。带文档身份的事务、实时接线、更丰富属性及独立改动的继续执行后置。

<!-- /spec -->

## 已完成响应的写入核对与恢复

<!-- spec
id: DESIGN-WRITE-RECOVERY-V1
status: proposed
depends_on:
  - DESIGN-LIVE-PLACEMENT-V1
  - DESIGN-DOCUMENT-BINDING
  - DESIGN-SYNC-STORE-V1
references: []
-->

首个恢复子集新增 get_schematic_write_status(workspace,design_id,operation_id) 和 reconcile_schematic_operation。前者读取指定执行回执并重新读取绑定目标的当前live视图，返回回执修订、是否具备恢复资格及当前快照；无IPC时只返回历史回执和明确的当前状态不可用，不能冒充空图或读取磁盘替代。此读取不发布上下文候选、不推进ACK、不解除阻塞。

恢复不是“重试失败操作”，而是用户审阅后接受当前实际状态作为后续规划依据。第二入口须有用户明确确认的 user_reviewed_current_state=true、非空理由，以及所审阅的 expected_receipt_revision 和 expected_snapshot_id；重新读取同源live完整视图，核对身份及快照，事务内再核对回执版本。成功时仅追加审计记录并解除该条回执的阻塞，保留原始结果，旧operation_id仍不可重新发出。旧请求重放返回历史reconciled_current_state，不伪装applied_verified；新的有意操作仍须读当前状态、重新规划。

资格必须同时满足：数据库result_json非空、blocked、允许的不确定终态，以及明确dispatch_completed=true的有效执行完成证据。该标志由已禁用重发的新写入路径记录，区分“执行响应已完成、读后验证失败”和“通信错误、远端可能仍执行”；所有缺少该证据的旧回执只允许查看，不从状态名称推断资格。pending、崩溃未写回执、远端完成未证明、损坏/不完整状态不强制解封，须后续更强的执行隔离协议；单凭进程死亡或超时也不够。不能删库、换ID或用撤销绕过。

用户确认标志是工作流声明，不是身份认证/权限机制；agent须先获得用户明确确认，不得自动填true。事务只保护本地回执，不锁住KiCad；检查后人工变化及ABA仍可能存在，解封后的新写入继续受最新快照保护。本片不判断原请求是否成功、不重放、不保存、不修改原图、不自动ACK，也不把执行回执变成设计理由台账。

<!-- /spec -->

## 编辑器晚启动时的接口发现

<!-- spec
id: DESIGN-LIVE-ENDPOINT-V1
status: proposed
depends_on:
  - DESIGN-DOCUMENT-BINDING
  - DESIGN-LIVE-PLACEMENT-V1
  - DESIGN-EDITOR-AUTHORITY
references: []
-->

Cicada实时读取/上下文/恢复路径在每次操作开始时处理启动时未解析的IPC地址：已有非空地址保持不变；为空时依次尝试进程KICAD_API_SOCKET和上游默认端点发现。地址仍未知时拒绝，不转文件模式、不把失败报为空图、不缓存失败阻止下一次发现。已指定但失效的地址不擅自换端点；这不是多实例发现或订阅。

实时写入先在事务内检查相同operation_id的已有回执，离线时也返回原始历史结果；只有新操作才在持久预留之前解析一次并固定地址，缺少端点不产生新预留。读前检查、一次执行和读后验证不重新选择其他端点，不因断线重发。接口发现与文档绑定分离：发现后继续核对显式文件路径、工程身份、根UUID和层级文件；不是“当前打开哪个就绑定哪个”，错误目标和多可寻址文档仍拒绝。此次只覆盖Cicada实时适配路径，不扩大为上游全部工具的连接重构；不更改项目hook目标。

<!-- /spec -->

## 首个实时导线切片

<!-- spec
id: DESIGN-LIVE-WIRE-V1
status: proposed
depends_on:
  - DESIGN-LIVE-PLACEMENT-V1
  - DESIGN-LIVE-ENDPOINT-V1
  - DESIGN-DOCUMENT-BINDING
  - DESIGN-BATCH-EXECUTION
references: []
-->

复用现有add_wire工具新增显式source=live分支，旧文件模式保留；live必须携带workspace/design_id/expected_snapshot_id/operation_id，携带实时保护参数却未选择live时拒绝，不降级为文件写入。放置与接线共用持久执行回执及地址解析外壳；重复操作离线也返回历史，只有新操作才发现并固定端点，预留后不自动重试。使用现有IPC传输及CreateItems命令、适配nightly的SchematicLine创建消息，明确禁止断线和定时重发；不修改KiCad源码。

首片只新增一根非零水平/垂直线：坐标精确到nm、不自动吸附；两个端点必须分别命中一个真实未连接引脚，且各自属于无显式信号名的单引脚网络。全图符号需已能完整派生、库定义单单元且实例unit=1、默认方向、无镜像/替代样式；从同源引脚几何核对坐标，不从旧磁盘或位号猜。本机原生IPC的符号局部坐标与编辑器同向：SSO_0且无镜像时，世界坐标为实例位置加局部位置，不能套用库文件Y轴翻转。回归夹具须包含真实IPC原始数据与独立源网表，不能只用同一预期图生成器造写后结果来验证自身。拒绝经过第三引脚、触碰/重叠/交叉已有导线以及标签、junction、NC等本片未覆盖语义。此限制是验收子集，不是KiCad或社区工具的能力上限；一般折线、已有网络合并、T接点、旋转/多单元接线后置。

执行一次CreateItems，核对回复类型、整体和逐项状态、数量及返回对象。允许回复完全没有header：本机KiCad提交11152c1ff1的handleCreateItems确实不填写该字段；如果header存在却缺少document或与请求文档不一致，仍拒绝。回执记录response_document_present（true为存在且匹配、false为完整有效但无header的回复、null为未获得完整有效回复），不能把无header宣称为回复已经证明目标身份。目标身份继续依赖显式请求及同源写前、写后的工程/路径/根UUID核对。写后回读要求原始对象集合仅增加所返回的那根线、几何与UUID正确、属性不变，并将同源实际拓扑与“仅合并这两个引脚、其他网络不变”的预期分区比对。预期分区用于验证，不成为IR的权威来源；实际IR仍派生自当前KiCad。任何未知结果或核对不符保留回执并阻止后续写入，不换ID绕过、不自动保存/撤销/ACK。响应失败采取保守未知分类，不断言未创建；缺少有效完成证据时不能直接解封。兼容修复只影响之后的新执行，不能追溯改写旧回执的dispatch_completed或自动解封。

兼容性依据：[安装版本的CreateItems处理实现](https://github.com/KiCad/kicad-source-mirror/blob/11152c1ff14d30d7dd6ea690e339c7ea9f0e8f5b/common/api/api_handler_editor.cpp)。真实测试与尚未完成的验收见`validation/LIVE-WIRING-RESULTS.md`；不能仅凭画面或拓扑已出现导线就把旧的不确定执行改记为完整成功。

<!-- /spec -->

## 实时请求数值身份兼容

<!-- spec
id: DESIGN-NUMERIC-REQUEST-IDENTITY-V1
status: proposed
depends_on:
  - DESIGN-LIVE-PLACEMENT-V1
  - DESIGN-LIVE-WIRE-V1
  - DESIGN-LIVE-ENDPOINT-V1
  - DESIGN-WRITE-RECOVERY-V1
references: []
-->

实时写入的请求身份仅归一化工具指定数值字段的等价整数/浮点拼写，避免不同MCP传输将127.0变为127后错误拒绝历史回执。放置覆盖x/y/rotation，接线覆盖x1/y1/x2/y2；unit保留原整数校验，不扩大支持范围。先完成原有参数校验，再在精确整数范围内统一整数形式，新回执使用numeric-v1版本前缀。不按吸附位置合并意图、不补默认参数、不统一路径或字符串，真实坐标、预期快照或其他参数改变仍拒绝。

旧库只有原始请求哈希，故对至多4个指定字段枚举有界的等价整数/浮点/正负零拼写，最多81种；匹配旧SHA-256时只读取原始历史回执，不迁移哈希、不改写结果或恢复审计、不解除未决阻塞，不发现端点或重新执行，也不发布观测、保存或ACK。历史执行成功不代表当前图仍含其结果；编辑器关闭后丢失未保存内容时，必须分别呈现当前实时图和历史回执。兼容性实现不修复或证明编辑器退出原因。

<!-- /spec -->

## 实时单拐弯与已有网络连接

<!-- spec
id: DESIGN-LIVE-CONNECTION-V1
status: proposed
depends_on:
  - DESIGN-LIVE-WIRE-V1
  - DESIGN-NUMERIC-REQUEST-IDENTITY-V1
  - DESIGN-WRITE-RECOVERY-V1
references: []
-->

复用社区add_schematic_connection增加显式live分支，file默认及原行为保留。live需workspace/design_id/expected_snapshot_id/operation_id，通过同一保护外壳固定目标和端点；新工具回执使用connection-v1命名空间，不匹配add_wire或放置的旧哈希。坐标数值归一化复用原规则，route_order和省略/显式参数仍是请求身份的一部分。携带live保护参数或route_order却未选live时拒绝，不落入文件修改。

首个扩展仅直线或一个拐弯：默认horizontal_first，可明确vertical_first，不自动选路避障、不接受任意线段批量。两个端点各命中一个真实引脚，可属于已有的无显式名称网络，但必须是两个不同网络。允许在目标引脚处与至多一根旧线形成单点端点接触；拒绝中途引脚、重叠、交叉、导线中段T接、拐弯点碰线、多线结点、标签/junction/NC/独立电源符号，以及旧切片未支持的旋转/多单元构造。此处不是任意PCB走线或通用自动布线。

一条连接的1或2段线使用一次CreateItems发送，关闭自动重发；一次请求不等于原子事务。严格检查完整回包、精确数量及每项状态；成功对象UUID唯一、几何一一对应（允许返回顺序和端点方向变化）。默认同源回读要求原对象完全不变、仅增加这些线。实机发现KiCad会合并端到端共线线段，故增加窄兼容：按写前对象与返回新线构造预期共线组，仅含本次新线的组可完整折叠成一根、保留组内某UUID；区间必须连续不重叠，覆盖精确一致，除UUID/端点外全部原始字段（包括未知字段）一致，其余对象和非相关线组不变。拒绝任意改线、增删UUID、样式改变或不明几何差异。creation_reply_uuids记录回包对象，created_uuids只列回读中仍存在的新UUID，不能把已合并消失的对象当成当前对象。元数据仍须不变，拓扑恰好合并端点所属两个完整引脚网络、保留其他网络。预期分区是验证依据，实际IR仍派生自编辑器，不从操作台账生成。

合法完整终结回复中的明确逐项拒绝保留响应索引与状态码，记为需核对、dispatch_completed=true，允许未来人工核对后的受控恢复；不追认整体成功、不重试。超时、缺项、未知状态、错误类型或身份不明仍保持未证明完成的阻塞。旧add_wire的严格失败分类不变，也不迁移旧回执。没有自动保存、撤销、ACK、重绑或hook目标切换。

<!-- /spec -->

## 实时器件属性修改

<!-- spec
id: DESIGN-LIVE-FIELDS-V1
status: proposed
depends_on:
  - DESIGN-LIVE-PLACEMENT-V1
  - DESIGN-WRITE-RECOVERY-V1
  - DESIGN-NUMERIC-REQUEST-IDENTITY-V1
  - REQ-TOPOLOGY-CHANGE
references: []
-->

复用社区edit_schematic_component增加显式source=live分支，原文件默认行为保留。实时请求必须有workspace/design_id/expected_snapshot_id/operation_id及symbol_uuid/reference双重定位；首版只允许value和footprint字符串，至少一个，允许清空，拒绝null、控制字符、变量展开及其他编辑参数。沿用单页、单单元、默认方向/无镜像的已验证符号子集，不支持电源符号、多单元、改位号/型号/位置/字段布局。封装修改仅更新原理图字符串，不验证封装库存在或同步PCB。

写前读取绑定文档完整实时快照并核对最新版本、唯一UUID和位号。以原始SchematicSymbolInstance Any为预期完整对象，只替换实例Value/Footprint → SchematicField.text → Text.text（字段号8/9→3→5）；保留所有兄弟字段与未知字节，仅重算目标嵌套长度，拒绝目标路径重复、消息缺失、畸形或不支持的编码。实际发送时再仅移除顶层definition（tag 6），触发固定KiCad版本明确实现的definition-less更新分支，沿用现有LibId、库定义与引脚；预期回复及回读仍包含完整原定义，不能放宽校验为任意库变化。全definition回传已在首轮实机导致R1库标识变为:R_1，故不可将其用于纯字段更新。不能序列化只读部分投影来更新对象；除definition外其他字段仍需完整保留。KiCad仍替换实例其他状态，因此不能宣称消除了写前检查后的覆盖竞态或服务端未知字段丢失风险。

一次UpdateItems发送单个对象，禁用传输重发，固定目标与端点；严格验证回包类型、整体/逐项状态、数量、原始目标对象及可选文档header。完全缺省header记录false，显式缺文档/冲突拒绝；有效终结拒绝仅保留完成证据，不报告成功。回读要求仅目标两项属性按请求变化，所有其他原始对象/字段、引脚及网络不变，拓扑版本不变，元数据按实际结果刷新。不符合则保留未决回执并阻止后续写入。复用持久保护外壳，独立edit-fields-v1命名空间，不匹配其他工具回执，不保存/撤销/ACK/切源/重绑。相同属性请求在派发前拒绝为无须修改；不把执行回执当成设计理由台账。

<!-- /spec -->

## Agent 面向的实时运行时入口

<!-- spec
id: DESIGN-RUNTIME-FACADE-V1
status: proposed
depends_on:
  - DESIGN-DOCUMENT-BINDING
  - DESIGN-LIVE-PLACEMENT-V1
  - DESIGN-LIVE-CONNECTION-V1
  - DESIGN-LIVE-FIELDS-V1
  - DESIGN-LIVE-ENDPOINT-V1
  - DESIGN-SYNC-STORE-V1
references: []
-->

在社区工具的受保护 live 分支之上提供薄运行时入口，而不是另建一套图纸写入引擎。社区原有 `connect_pins` 已支持按位号/引脚号连接，但从保存的 `.kicad_sch` 与库定义求坐标并写文件；本切片将同类 agent 输入用于打开编辑器的 live 图，不直接复用文件写入路径。`cicada_observe_live` 保持在不含画布写入的分析工具组；三个实时写入口归入原理图器件写入工具组，避免只装分析工具也获得额外画布写入口。分析工具组仍有既存的项目内绑定、ACK 和恢复台账写入，不能称为完全无副作用。从唯一可寻址的已打开单根页发现文件，沿其父目录寻找最近的现有项目绑定，重新核对路径、文档 UUID、完整实时视图及原生选区；不自动绑定、切图、保存或转入文件模式。多文档/多窗口自动活动目标识别尚未实现，歧义时拒绝。返回进程内最多保留 64 份且有效期 10 分钟的 `context_token`，每标记最多缓存 128 种操作意图；标记固定绑定目标、源快照和已解析 IPC 端点，不是编辑器互斥锁、持久 ACK 或完整编辑器会话身份，重启后不得用旧标记再次派发写入。

Agent 面向的 `cicada_place_component(context_token, lib_id, reference, x, y)`、`cicada_connect_pins(context_token, from, to, route_order?)` 和 `cicada_set_fields(context_token, reference, value?, footprint?)` 不要求其填写 workspace、design_id、文件路径、预期快照或 operation_id。运行时从标记、实时引脚几何或器件 UUID 解析这些参数，复用原有持久回执、快照/目标核对、一次派发及写后验证；重复同一意图复用操作身份，过期标记或期间变更拒绝。放置目前仍只支持默认单元、朝向和库默认 Value/Footprint；设置值/封装是单独受保护操作，未整合成原子放置。连线目前只支持直线/一个拐弯及既有电气交点保护，不提供自动绕过符号外框的视觉布线。放置回读还要确保既有引脚/网络未变化且新引脚未意外接网；若写后不符，记为需人工核对，不自动撤销或声称写入前已阻止碰撞。仅第一次验证后的回读可生成下一短期标记；离线回执重放不冒充新观察。

操作 ID 由随机观察标记与精确语义意图确定性生成，仍由项目内 SQLite 回执持久去重；不要求 agent 常规手填。响应丢失或 MCP 重启后，`cicada_find_receipt` 可用原观察结果中的 workspace、旧标记、操作类型和原参数重算 ID，并只读查询历史回执，即使旧标记不能再授权写图也可查证。找不到回执不等于安全重试，未决/不确定回执仍按原恢复流程处理；该工具不代替当前状态观察。

此切片不替代项目 hook 的消息交付/ACK，不提供批量事务、并发人机互斥、通用文件模式转换或多图管理。目标是把确定性的安全参数收进运行时，减少 agent 负担；对不能证明的情况保持显式拒绝。

<!-- /spec -->

## 实时写图覆盖面：电气语义优先

<!-- spec
id: DESIGN-LIVE-WRITE-COVERAGE-V1
status: proposed
depends_on:
  - DESIGN-RUNTIME-FACADE-V1
  - DESIGN-WRITE-RECOVERY-V1
  - REQ-TOPOLOGY-CHANGE
references: []
-->

在既有实时保护外壳上分步扩充原理图写操作，不把社区文件写工具直接用于打开的编辑器。优先补齐电气语义原语：明确不连接、局部/全局网络标签、电源符号及交点；每一项都须通过项目绑定、当前快照、单次 IPC 派发、持久回执及原生对象和派生拓扑双重回读验证。前端尽量接受位号/引脚号、标签名称等语义参数，由运行时从原生当前图解析坐标和对象身份；无法唯一解析或无法证明写入后果时拒绝或进入需核对状态。不能把这些原语的计划覆盖误报为已实装。

首个增量 `cicada_mark_no_connect` 仅接受当前单页、单单元、默认方向符号上唯一的孤立未连接引脚。运行时解析位号/引脚到实时坐标，底层创建一个 `NoConnectMarker`，按固定 KiCad 版本明确设置可见尺寸 48 mil（省略会被反序列化成零），禁用传输重发，并验证只有该原生对象新增且该引脚拓扑状态变为 `no_connect`；已有导线（包括斜线）、标签、交点或其他电气对象占据该坐标时拒绝。相同标记和意图复用回执，不自动保存、撤销、ACK 或覆盖用户更改。它不扩展连线、标签或复杂符号几何的能力。

第二个增量 `cicada_add_local_label(context_token, reference, pin, name)` 在唯一原生引脚位置创建局部网络标签，名称首片限 ASCII 标识符、最多 64 字节，不让 agent 填坐标。固定 KiCad 单根页网表把原生文本 `NAME` 表示为作用域信号名 `/NAME`；写入对象仍保留原文本，预期拓扑和同名匹配必须按 `/NAME`。目标引脚不得为 NC/未知且原网络不得已有显式名称；同名已有网络至多一条，若存在则预期两网络按引脚集合合并，否则仅命名目标网络。回读要求恰好新增一个 LocalLabel 原生对象且全图引脚分组、名称与预期一致，所有既有原生对象/元数据不变。原生标签已存在于无引脚网络、同名电源或全局标签等 IR 范围外歧义时先拒绝；不以图上看起来相连替代网表验证。此增量本身不提供全局标签、标签放在任意导线段、或自动视觉布局。

第三个增量 `cicada_add_global_label(context_token, reference, pin, name)` 复用同一目标定位、快照/回执与原生/拓扑双重验证，创建形状为 passive 的 `GlobalLabel`；固定单根页 KiCad 网表的胜出信号名为无 `/` 前缀的 `NAME`。局部/全局同名、同名电源或无引脚网络的作用域歧义先拒绝。**同名标签对象数量不等于同名电气网络数量**：两个以上标签可合为一网，不设对象数上限；预检逐个确认已存在的同名标签落在唯一可识别的器件引脚，且这些引脚都属于 IR 的唯一同名网络。若旧标签仅在导线段上而无法明确投射到引脚，当前切片保守拒绝，待扩展原生线图到网络映射；这是本运行时的覆盖边界，不是 KiCad 不允许第三个标签。目标网络若已有显式名称或涉及 NC/未知引脚亦拒绝。运行时语义操作 ID 显式区分局部与全局标签，避免同参数跨工具共享回执。

第四个增量 `cicada_add_power_symbol(context_token, reference, pin, lib_id)` 在唯一普通器件引脚上放置 `power:` 库内的全局电源符号，agent 不填写放置坐标或 `#PWR` 编号。运行时选择空闲编号，使用单次不可重放的 `PlaceSymbolFromLibrary`，回读验证原生定义确为 global power、单元 1、只有一个处于符号原点的有效引脚，库身份/值/编号/位置以及全图原始对象增量；普通器件元数据不得变化，目标网络必须按电源值命名，既有同名网络可在逐个确认原生电源/全局标签锚点属于同一有引脚网络后合并。此切片只接受尚未命名且不含 NC/未知引脚的目标网络；不支持局部电源、非原点引脚、无引脚/导线段上的同名电源、任意方向/多单元或自动摆位。后验检查失败会保留真实结果并闭锁，不把已写入误报为安全成功。

第五个增量 `cicada_add_junction(context_token, a, b)` 由 agent 指出拟合并的两个器件引脚，运行时从当前原生几何定位其网络各自唯一的直导线，只接受两条互相垂直且**内部**唯一交叉、无命名且各含恰好两个普通引脚的分离网络。连接点位置由运行时求得，显式设置非零直径，单次 `CreateItems` 后检查返回 UUID/位置/直径、仅新增一个原生连接点及 KiCad 实时网表恰好合并这两网；已有连接点、额外触线、占点或 T 形/多段网络先拒绝。该子集不声称覆盖任意交点，也不把像素圆点当连通性证据。

移动、旋转、符号外框避障、自动布线和整体布局属于布局策略，须与用户另行讨论后设计；目前已有的简易直线/单拐弯连接不能宣传为通用布局能力。扩大覆盖范围时保持单操作可验证与失败闭锁，不为追求工具数量牺牲可判定性。

<!-- /spec -->

## 待决问题

<!-- spec
id: DESIGN-COINCIDENT-PIN-ANCHOR-V1
status: proposed
depends_on:
  - DESIGN-LIVE-PLACEMENT-V1
  - DESIGN-LIVE-CONNECTION-V1
  - DESIGN-RUNTIME-FACADE-V1
  - DESIGN-LIVE-WRITE-COVERAGE-V1
references: []
-->

### 同一符号的重叠引脚锚点

上述首片中的“唯一引脚锚点”扩展为“唯一可证明的电气锚点”：从当前原生定义解析全部处于同一坐标的普通器件引脚。只允许同一符号实例 UUID、同一单元、不同引脚身份，且派生视图已证明全部成员属于同一个存在的网络，状态均为 connected/unconnected。不得把不同符号偶然重叠、不同单元、不同网络或 NC/unknown 当作合法组；不新增或猜测连通性，不针对器件型号、引脚名或脚号设特例。派生视图继续保留各物理引脚身份，不折叠为虚构引脚。

放置回读允许新符号内部的原生重叠组，但每条新网络必须无显式名称、全部成员只属于新符号的相同单元，并且原生几何证明整个网络恰好是一个重叠组；不得以此放宽意外连接既有电路的检查。该几何证明只解析新实例，不能因为远处无关符号的镜像或单元构造而误拒绝；完整原生对象及拓扑检查仍保留。按引脚连线、局部/全局标签和电源符号使用该锚点组进行预检；对已有同名标签/电源的锚点亦检查完整组。电源操作保留用户请求的引脚身份，PWR_FLAG 回读逐个证明组内原生引脚与标记同网。

写后仍验证原生对象的精确增量、元数据及全图预期网络分组；遗漏成员、拆组或额外并网进入需核对状态，不放松既有快照、回执、单次派发和写入闭锁。原有低层孤立直线写入切片、NC 标记、移动旋转与复杂几何等操作不因本扩展自动获得重叠组支持；各自覆盖范围按其契约处理。

验收包括通用合成符号的合法三引脚重叠、不同符号/单元/网络及 NC/unknown 拒绝、非同坐标内部网络拒绝、连线和标签写后漏成员拒绝，以及真实库符号的原生网表回读。单元测试不等于真实编辑器验收。

<!-- /spec -->

1. 如何从首个实验性 IR v1 补齐网络别名、更多符号构造与持久设计绑定，并完成最终 schema 验收？
2. 多次 IPC 读取的一致性、单项写入期间人工编辑与撤销的竞态边界如何验证？
3. 项目 command 桥接和持久确认协议已有切片；本机桌面端真实事件、审核/重载行为及失效时完整 skill 兜底仍需验收。
4. datasheet 知识组的具体 JSON schema、存储根目录及查询/拉取参数如何定稿？不再把独立发布或知识版本保留作为待实现要求。
5. 发布方式、许可履约和学校成果归属如何落实？
6. DC-DC 与 STM32 两类展示任务的具体器件、约束和量化评分阈值如何固定？

多页/层级完整性、共享子页的实例定位与写入影响、多窗口发现列入后续扩展，不作为首版开工前置。
