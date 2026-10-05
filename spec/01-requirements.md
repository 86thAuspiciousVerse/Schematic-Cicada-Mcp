# 产品需求与边界（初稿）

论文题目：《基于大语言模型和硬件中间表示的多拓扑电路网表自动生成系统设计与实现》。本文档区分用户已明确的目标与待验证的实现方案；“active”表示本项目当前明确的需求，不表示功能已实现。

<!-- spec
id: REQ-SCOPE
status: active
depends_on: []
references: []
-->

系统从自然语言电路需求出发，生成、解释和修订 **KiCad 原理图及其电路网表**。PCB 布局、布线与制造文件不在本阶段范围内。示例任务是“画一个 STM32 最小系统板”的原理图，而非 PCB 板。

<!-- /spec -->

<!-- spec
id: REQ-MULTI-TOPOLOGY
status: active
depends_on:
  - REQ-SCOPE
references: []
-->

系统应保持场景中立，不把生成能力写死为某一种器件或一种固定电路模板；能根据不同自然语言需求组织不同的电路拓扑网络。论文首版以经典 DC-DC 转换电路、STM32 最小系统等小至中等复杂度原理图展示能力。这里的“多拓扑”指跨电路场景的拓扑多样性，并非承诺任意电路均可正确生成；实际能力仍须逐例评测。

<!-- /spec -->

<!-- spec
id: REQ-AGENT-PIPELINE
status: active
depends_on:
  - REQ-SCOPE
references: []
-->

Codex main agent 理解用户目标、编排工作，并承担原 producer 的原理图规划、绘制、验证与解释职责；不再把 producer 作为独立执行 agent。knowledge agent 搜索并整理电路知识图景；需要芯片细节时由 datasheet agent 提取结构化器件约束，供 main agent 绘图时引用。datasheet agent 只处理知识库未命中或缺失的器件资料。知识图景、datasheet 结构和 main agent 的绘图决策依据要能被追溯，而不是仅保留最终图片。旧系统已有 `design_intent.json`、datasheet 索引/详情与 producer 专属绘图工具的先例，见[旧流程说明](../refer-agent-pipeline/README.md)及[STM32 示例](../refer-agent-pipeline/examples/stm32-minimal-system/design_intent.json)；这只是迁移依据，不要求照搬旧 harness 的 agent 分工。

<!-- /spec -->

<!-- spec
id: REQ-DATASHEET-REUSE
status: active
depends_on:
  - REQ-AGENT-PIPELINE
references: []
-->

系统应持久保存已经处理的 IC datasheet 结构化知识，采用跨项目共享的本机知识库。每次任务确定所需 IC 后，main agent 先按准确器件身份查库：覆盖本次需要且适用的知识命中时拉取并复用，不再为该 IC 派发 datasheet agent；缺失、不完整或不适用时才派发处理或补充。知识质量以原文阅读、来源依据和内容核对为重点，不强制独立发布工具、人工审批状态机或知识历史版本管理；agent 可直接编辑知识 JSON。项目记录实际引用的器件/知识组身份与来源依据，保留原始 datasheet 身份及修订信息，不把一个型号的知识无条件套给相近型号，也不承诺共享知识改写后仍可复现旧知识版本。旧系统的[查库与拉取流程](../refer-agent-pipeline/README.md)仅作为迁移背景，其发布与版本机制不作为新系统要求。

<!-- /spec -->

<!-- spec
id: REQ-INTENT-CLARIFICATION
status: active
depends_on:
  - REQ-AGENT-PIPELINE
references: []
-->

main agent 可针对尚未明确、会实质影响电路方案的事项详细追问，但追问不能无限进行。获得足以完成任务的设计意图后开始绘图；用户主动停止追问、要求 agent 自行决定时，main 可选择合理假设继续，并在设计意图与决策台账中明示这些假设。

<!-- /spec -->

<!-- spec
id: REQ-DERIVED-IR
status: active
depends_on:
  - REQ-SCOPE
references: []
-->

电路中间表示（IR）是从**当前原理图文档**派生的拓扑视图，不是第二份权威原理图：编辑器打开时派生自未保存的当前文档，关闭时派生自保存的 `.kicad_sch` 及其解析结果。派生不得依赖 agent 操作日志、设计意图或历史台账；受支持的既有原理图即使没有任何管线记录，也应能独立建立 IR，删除可重建的 IR 缓存后应能从同一源状态重建等价拓扑。main 可主要读取结构化拓扑，而非原始文件或仅凭截图判断连通性。IR 至少描述器件、引脚、网络及其连接关系；可携带源文档中已有的型号、封装和数值，缺失字段不得臆造。datasheet 推断的引脚功能不要求放进 view。IR 是原理图语义的计算性投影，不要求 JSON 字面上是原文件字段的真子集；具体 schema 待定。台账仅提供来源、历史和解释，不得用计划或操作成功日志替代实际连接。

<!-- /spec -->

<!-- spec
id: REQ-TOPOLOGY-CHANGE
status: active
depends_on:
  - REQ-DERIVED-IR
references: []
-->

仅在规范化后的电路拓扑真正发生变化时推进**拓扑版本**。实际连接未改变的图元移动、缩放等视觉操作不应伪装成拓扑变化；不能仅按“移动”这一操作名称判断，因为移动也可能断开连接。增删器件、引脚连接变化、影响网络归属的标签或层级关系变化应能触发更新。器件型号、封装或数值变化虽不一定改变连通性，却必须刷新 view 中相应元数据；其修订与拓扑版本分开表示，不能让属性悄悄过期。

<!-- /spec -->

<!-- spec
id: REQ-HUMAN-AI-COLLAB
status: active
depends_on:
  - REQ-DERIVED-IR
  - REQ-TOPOLOGY-CHANGE
references: []
-->

实时协作模式下原理图编辑器保持打开。人能在图上看到 agent 的操作，也能直接修改原理图；agent 在下一次相关交互时获知人工修改后的当前状态及拓扑差异。不能把磁盘上未保存的旧版本当成编辑器当前状态。同步机制不得默认覆盖人的未保存编辑；如果人和 AI 的操作交错发生，系统应基于最新快照判断改动是否真正独立：互不影响的对象/网络变化可重新校验后继续，同一对象、同一网络或语义依赖重叠以及无法证明独立的变化则停止受影响的自动写入并以当前文档重新规划，而不是假装存在编辑器级互斥锁。

<!-- /spec -->

<!-- spec
id: REQ-EDITOR-FALLBACK
status: active
depends_on:
  - REQ-SCOPE
  - REQ-HUMAN-AI-COLLAB
references: []
-->

任务开始时系统默认帮助用户打开 KiCad 原理图编辑器。用户主动关闭编辑器后，原理图任务仍应可通过已保存文件路径继续；依赖实时画布、当前选择或人工未保存状态的人机协作能力自然不可用。下一轮相关对话中应告知用户编辑器已关闭及由此失去的实时能力，不得继续假装读取了打开画布。

<!-- /spec -->

<!-- spec
id: REQ-SELECTION-EXPLANATION
status: active
depends_on:
  - REQ-HUMAN-AI-COLLAB
  - REQ-AGENT-PIPELINE
  - REQ-NATIVE-EDITOR
  - REQ-EXISTING-SCHEMATIC
  - REQ-DESIGN-BINDING
references: []
-->

用户使用 KiCad 原生点选、多选或框选后，可直接询问“这些是做什么的、为什么这样画”。系统读取当时编辑器实际返回的选择集合，不新增右键“加入上下文”、持久选区或自定义编辑器交互。选择为空时不能默用上一轮选区；对象类型须区分器件、导线、标签等。回答关联当前拓扑与可用台账，区分实际连接事实、基于拓扑/画面/datasheet 的功能推断、真实历史设计依据。没有台账仍须能够分析功能，不能编造原作者意图；明确指代上一轮对象的自然语言讨论不等于持久保存原生选区。

<!-- /spec -->

<!-- spec
id: REQ-BATCH-AND-VISUAL
status: active
depends_on:
  - REQ-HUMAN-AI-COLLAB
references: []
-->

常见绘图允许 main agent 连续调用 MCP 的单项放置、连接等写图工具完成多器件、多连接任务；首版不要求新增批量写图接口。可在有意义的操作组或决策节点验证结果，不要求每放置一个元件都完整执行“观察—决策—执行—验证”循环；但每次写入仍须有可确认的结果，遇到失败或状态不明时不能盲目继续。批量接口可作为后续效率优化。图形预览与多模态检查可辅助布局和可读性判断，但不能代替连通性数据及网表校验。

<!-- /spec -->

<!-- spec
id: REQ-ISOLATED-ENABLEMENT
status: active
depends_on:
  - REQ-SCOPE
references: []
-->

专用能力应打包为可启停的 Codex 集成，关闭后不改变 Codex 的通用行为。优先复用并二次开发社区 KiCad MCP 与官方 KiCad 编辑器，不以重新制作完整原理图编辑器或从零编写 MCP 为前提。

<!-- /spec -->

<!-- spec
id: REQ-NATIVE-EDITOR
status: active
depends_on:
- REQ-SCOPE
references: []
-->

使用官方 KiCad 原理图编辑器，不修改编辑器源码，不裁剪或重做编辑器，不增加专用右键菜单。原生选择、保存与撤销语义保持不变；需要二次开发的读写与协作能力放在 Konnect MCP 及配套 Codex 集成中。

<!-- /spec -->

<!-- spec
id: REQ-SINGLE-SCHEMATIC-MVP
status: active
depends_on:
- REQ-SCOPE
references: []
-->

首版一次任务明确绑定一个受支持的单页 `.kicad_sch` 和一个已验证编辑器会话，不以多页/多原理图管理、重复子页实例或多窗口协作为开工前提。目录中可存在其他文件，但不能扫描后自动合并，也不能随窗口焦点悄悄切换目标。目标不唯一时请求澄清；遇到层级或多页设计，报告超出首版范围，禁止未经支持验证的写入。若允许只读局部查看，须标记覆盖范围和缺失页，不能冒充整设计 IR。未来多图扩展保留实例身份位置，但不要求首版实现。

<!-- /spec -->

<!-- spec
id: REQ-DESIGN-BINDING
status: active
depends_on:
- REQ-SINGLE-SCHEMATIC-MVP
references: []
-->

台账、IR 与同步状态须绑定同一设计及明确目标原理图。原理图文档 UUID 是主要匹配依据，路径/文件名辅助定位，不能仅凭名称绑定；内容哈希用于版本而非永久身份。文件复制可能保留 UUID，副本、另存为或迁移导致的歧义不得自动合并台账，应确认沿用原设计还是建立新设计。对象级记录不能仅靠可变位号关联。

<!-- /spec -->

<!-- spec
id: REQ-EXISTING-SCHEMATIC
status: active
depends_on:
- REQ-DERIVED-IR
- REQ-SINGLE-SCHEMATIC-MVP
references: []
-->

除从空白图生成外，首版支持接入受支持的既有原理图，无须用户提供知识图景、历史台账或 agent 操作记录。首次接入只读建立当前拓扑基线，不为建立基线而修改、重新标号或强制保存原图。可以依据实际连接、器件属性、画面和必要资料分析功能；原始设计理由未知时明确说明。后续修改沿用同一协作流程，从接入后记录新决策，不伪造接入前的历史。

<!-- /spec -->

## 本阶段不作承诺

- 不宣称现有社区 MCP 已实现实时拓扑订阅、Codex 消息注入或完整双向协作。
- 不要求模型只靠像素图像推断电气连接。
- 不在本初稿中锁定单一器件型号、具体 IR JSON 字段名或部署平台以外的兼容性。
