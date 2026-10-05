# Datasheet 知识组织与交接

2026-10-01 用户确认以下决定。active 表示设计已采纳；候选 JSON 格式、本地校验及 Konnect 共享知识查询已有实现，datasheet 角色指导已接到项目 skill；完整角色编排、真实知识质量与主流程复用仍待验收。旧 `0.1-test` 抽取实验保留，不通过修改旧产物来掩盖失败。

<!-- spec
id: EVIDENCE-DATASHEET-KB-V1
status: active
depends_on:
  - DESIGN-DATASHEET-KB
  - DESIGN-DATASHEET-APPLICABILITY
references:
  - VERIFY-DATASHEET-REUSE
  - VERIFY-DATASHEET-KNOWLEDGE-GROUPS
-->

2026-10-01 在现有 Konnect 的 datasheet 工具集中接入 knowledge_search/read，本机 JSON 主体及可重建 SQLite 索引，不另起服务。合成临时库的独立 stdio 测试验证两个项目/进程共享读取、模糊发现/精确身份、Unicode 分页、改动刷新、旧 cursor 拒绝、损坏/删除包退出索引和坏缓存内存降级；确定性事务交错与后期 B-tree 损坏另有 Rust 用例。19 项资料/知识 Rust 测试、21 项 Python 格式回归、20 项 stdio 协议及 6 项目录回归通过。旧实验产物哈希未改且未入库，原文阅读回归 205 个源文件未改。两轮独立只读评审所发现边界已修复，评审 agent 已关闭。

完整 Rust 全库仍有两个既有 realtime 工具约束失败，详见[结果与边界](../validation/knowledge-library-smoke/RESULT.md)，不得宣称全库全绿。v10 独立进程已验证，项目配置指向新版。2026-10-01 用户重启后，在当前 Codex 连接调用安装信息确认实际执行 v10，哈希与报告一致；knowledge_search("ams1117") 成功返回空库、无诊断，knowledge_read 对不存在的测试 key 明确拒绝。正式库有效 detail 读取仍由此前独立合成测试覆盖，本次没有创建真实知识包。这确认了工具重连与入口，不等于真实抽取质量、完整角色编排、项目引用台账或减少 datasheet 重复派发的正式验收；真实共享库未加入实验知识。

<!-- /spec -->

<!-- spec
id: DESIGN-DATASHEET-KNOWLEDGE-GROUPS
status: active
depends_on:
  - REQ-DATASHEET-REUSE
references:
  - DESIGN-DATASHEET-SOURCE-READER
-->

datasheet agent 根据实际原文阅读增量组织知识，而非先猜测提纲或先完成一份独立 index 再按它读取 detail。阅读到新的功能/设计主题时创建组，后续章节发现相关内容时回补已有组，收尾再整理重复、交叉或过大的组。归组以可复用功能与设计主题为依据，不机械复制章节结构，也不强制固定芯片模板；封装/引脚、工作条件等跨功能主题允许独立成组。知识阅读清单与知识 index 不是同一产物。首次建包默认按原文顺序分段通读整份已登记资料，当前电路问题只作重点核对，不限定知识覆盖；已有包补缺或明确局部问答才缩小范围。按阅读进度增量保存文件，未读完交付 partial，不把目录浏览或主题搜索当通读完成。

采用一个知识组一个 JSON 文件，另有器件级身份与来源覆盖范围文件；这组文件是知识主体，不强制所有 detail 合并为一个大 JSON。组含稳定 ID、名称、agent 根据已读内容写出的摘要、正文、缺口与来源依据；具体事实条目声明适用性，组不再手写第二套范围上限或作为省略条目范围时的继承来源。文件名只负责定位，改名不改变组身份。`device.json`、`groups/*.json` 为主体；候选字段见 [schema](../community/Konnect/crates/konnect-core/src/tools/datasheet/knowledge.schema.json)，由 Rust 内嵌与 Python 校验共享同一格式文件。index 可作为 JSON 预览或 SQLite 缓存，不强制维护独立 index.json 文件。存储根与查询契约由 DESIGN-DATASHEET-KB 定义。来源保留文档身份、修订信息和实际页/章节/图表；解析块 ID 只定位当前包，不是长期知识身份。

index 由 runtime 从器件与组文件元信息、条目范围及定位确定性派生，可重建，不是第二份人工维护的知识主体。runtime 只提取、汇总和定位，不负责电路理解或摘要生成；agent 修改组文件后下一次 search/read 刷新当前主体，错误包不以旧缓存遮蔽。禁止直接编辑 index 来修复知识主体错误。原始 MinerU 内容索引用于找原文，与此处供 main 选择知识的 index 分离。

组存在、index 可生成不代表知识完整；增量草稿不能被目录摘要伪装为完成结果，须说明适用范围、阅读覆盖和资料缺口。agent 直接编辑知识 JSON，不设置独立发布工具、人工审批状态机或知识历史版本管理，仍保留内容核对与原文追溯。

<!-- /spec -->

<!-- spec
id: DESIGN-DATASHEET-KNOWLEDGE-HANDOFF
status: active
depends_on:
  - DESIGN-DATASHEET-KNOWLEDGE-GROUPS
  - DESIGN-DATASHEET-APPLICABILITY
  - DESIGN-MAIN-PRODUCER
references:
  - DESIGN-DATASHEET-ROLE-CONTRACT
-->

main 与 producer 合并后，不新增知识 index 的专用上下文注入系统。未命中时 datasheet agent 通过任务结果回传生成/更新的器件与知识组身份、定位、适用型号/封装、覆盖主题及重要缺口，main 按需读取组 detail；命中时由知识库查询结果提供轻量 index 与定位，再拉取所需组。交接摘要不替代知识文件，也不把阅读中间草稿当作可复用完成结果。

index 的组范围汇总用于发现候选，不授予整组统一适用性；main 读取 detail 后逐条检查目标型号范围与 conditions。范围尚未明确的内容可返回为带说明的候选，不作为该型号已确认的保证参数；模糊查询用于找到候选，精确厂商/型号/封装及实际适用性决定复用。

阅读和增量分组指导放在项目系统 skill 的角色参考文件，实际承担阅读的 agent 按需加载；main 只编排时只需知道参考位置，不必先读取全文再转述。Markdown 链接不是自动注入机制；角色路由、任务输入及结果约定由 DESIGN-DATASHEET-ROLE-CONTRACT 定义。本决定不声称完整编排已实现。

<!-- /spec -->

<!-- spec
id: DESIGN-DATASHEET-ROLE-CONTRACT
status: active
depends_on:
- DESIGN-DATASHEET-KB
- DESIGN-DATASHEET-KNOWLEDGE-HANDOFF
- DESIGN-DATASHEET-SOURCE-READER
- DESIGN-MAIN-PRODUCER
references: []
-->

datasheet persona 是现有项目 skill 的[按需角色参考](../.agents/skills/cicada-schematic/references/datasheet-agent.md)，不是 MCP 内部 agent、独立 harness 或新增宿主 agent_type。main 先模糊查库并核对精确身份、实际条目范围及本次覆盖，缺失或不足时才安排资料研究。分派提供目标/未确认身份、问题、真实来源 document_id、已有组与缺项、参考绝对路径、产物路径及写权限；子任务实际读取角色及阅读/格式指导，不依赖父上下文或 Markdown 链接自动注入。保持职责分离与渐进加载，符合 [Codex skill 的职责边界](https://developers.openai.com/plugins/build/skills)。

遵守宿主实际子 agent 能力和当前委派规则，默认沿用当前模型，不固定旧 harness 或模型，不新建用户对话替代子任务。研究角色默认直接在所分配工作区目录增量编辑知识包及必要阅读笔记，测试产物写指定测试目录；main 协调同包写入，负责整合、系统代码与绘图。只有明确禁止研究产物写入时才返回候选，由 main 及时落盘校验。不改原文、派生索引或原理图，不新增服务、自动下载/云解析或嵌套 agent。正式库使用查询返回的实际 library_root，测试产物隔离；不同宿主的本机数据目录可能不同，不承诺跨宿主自动共享。

任务回传包含本次 complete/partial/blocked、精确身份与未确认部分、真实产物路径/已知库 key、组 ID 和主题、实际阅读覆盖、校验结果及缺口。状态只描述本次研究范围，不引入知识发布状态机。角色保存实际包并执行已有校验器，回传路径、组摘要及覆盖；首次建包分段通读整份资料，补缺/局部问答明确范围。只读回退时 main 保存候选并执行真实校验；不能虚构产物或校验。main 按需读取 detail，逐条判断条件与适用性；partial 允许利用已确认部分，不把未知条目算作满足设计。main 核对并读取实际产物后关闭子 agent，不能依赖聊天记忆替代文件；知识 key 与 agent ID 分离。本轮只实现指导与路由，不声明实际抽取交接或完整生成管线验收通过。

<!-- /spec -->

<!-- spec
id: DESIGN-DATASHEET-APPLICABILITY
status: active
depends_on:
  - REQ-DATASHEET-REUSE
  - DESIGN-DATASHEET-KNOWLEDGE-GROUPS
references: []
-->

每条知识用 applicability 明确区分 document、variants、unspecified。document 绑定一个 source_id，只覆盖该来源在器件身份文件声明的 variant_ids，且该条证据引用同一来源；其含义是原文明确作为本来源范围内的共通知识，不是从同属系列或型号栏空白自动推断。variants 引用已登记的精确 variant_id，且不超出本条证据引用来源的已登记覆盖范围；器件身份依据也来自覆盖它的来源。这是登记范围一致性检查，不是原文支持结论的证明。unspecified 必须保留原文范围说明及尚不能确认之处，不分配猜测型号。三种形式不能混用，不将自然语言说明句放入 ID 数组，不从组继承范围。引脚映射另需已确认的精确型号/封装与视角。

index 的 applicability_summary 只汇总条目指定型号、共通来源、未确认范围标记与说明。代码验证格式、ID、来源及封装引用和组间关联，不判断原文是否支持范围或电气语义；来源页/块地址有效性和内容仍需阅读层核对。文档覆盖范围是抽取者基于来源明确登记的元信息，也需要阅读依据，不能由代码按料号前缀猜测。

候选格式 `0.2-draft` 及只读校验/index 预览见 [本地实现](../tooling/datasheet-knowledge/knowledge.py) 和 [角色格式指导](../.agents/skills/cicada-schematic/references/knowledge-format.md)。格式号标识契约，不引入知识历史版本管理、publish 工具或审批流程。收尾执行真实校验并修复结构错误；结果仍区分格式通过、覆盖缺口与内容正确性。关键应用图记录连接端点/极性，多个温度或型号条件的参数拆为小条目，不以长数字串替代条件化量值。

<!-- /spec -->

<!-- spec
id: VERIFY-DATASHEET-KNOWLEDGE-GROUPS
status: proposed
depends_on:
  - DESIGN-DATASHEET-KNOWLEDGE-GROUPS
  - DESIGN-DATASHEET-KNOWLEDGE-HANDOFF
  - DESIGN-DATASHEET-APPLICABILITY
references: []
-->

在最终 schema 和派生实现完成后，以短器件资料及长系列资料验证：无预写知识 index 时能按原文创建组；后续章节补入已有组而非重复维护同一事实；组改名保留 ID；增加/更新组后 index 反映当前主体，删除派生 index 后能重建等价结果。核对 index 的摘要确实提取自 agent 写入的元信息，detail 与来源/适用范围仍保留，不由 runtime 猜测。未读章节或资料缺口不能被摘要变成完成覆盖。验收任务回传与命中查询两种交接均能定位所需 detail，无专用 index 注入、publish 或知识历史版本库依赖。本条未执行，静态指导检查不能代替实际抽取/查询验收。

结构回归另验证三种适用性、精确引用错误、混合主题组无范围继承、文档共通不跨来源覆盖、未明确条目不伪装适用、引脚型号/封装对应和 index 重建。确定性夹具通过不是新格式真实抽取或知识库跨项目复用验收；本次用户选择不再派发 datasheet agent 模拟。

<!-- /spec -->
