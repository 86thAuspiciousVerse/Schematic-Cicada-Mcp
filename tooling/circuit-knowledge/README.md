# 电路知识图景首版基线

[knowledge-map.schema.json](knowledge-map.schema.json) 已于 2026-10-02 获用户采纳为首版基线；暂保留 `0.1-draft` 格式号，不因设计采纳而改变字段或迁移产物。[example.json](example.json) 是无真实器件参数的合成结构示例，不是研究结果。采纳不等于完整管线或电气验收通过，也不禁止以后基于实际问题调整格式；格式号仅识别契约，不引入历史版本管理。

每个任务一个 `knowledge_map.json`，不加入 datasheet 共享库，不新增查询工具或 index/detail 分拆。main 提供已确认的用户要求，knowledge 研究功能结构、候选器件与依据；研究角色在明确获授权的指定工作区目录增量落盘，若当前权限限制为只读则由 main 接收候选并落盘校验。[knowledge 角色与交接](../../.agents/skills/cicada-schematic/references/knowledge-agent.md) 已提供，编排依靠 skill 指导，不是后台自动调度程序。

整理 blocks/design_rules 前，完整读取共享的[知识拆分与粒度](../../.agents/skills/cicada-schematic/references/knowledge-grouping.md)。按可独立推理的设计问题确定边界，和 datasheet 保持问题级可对接，不强制一块对一组，不套具体电路目录。

## 字段与职责

| 字段 | 表达什么 |
| --- | --- |
| task_id、request_summary | 任务定位与简短需求摘要，不当作文档 UUID |
| requirements | main 提供的用户硬要求/偏好，以及明确标注的假设或建议 |
| blocks | 功能块、是否纳入、抽象接口、相关要求/器件与设计约束 |
| relations | 功能块接口之间的预期关系，不是导线或实际 net |
| parts | 需明确选型的器件角色、候选/用户指定身份、选型依据 |
| research_needs | 为满足本次设计尚需确认的问题；不强制派发 agent |
| sources | 可定位来源，区分实读资料、搜索预览与推断 |
| gaps | 缺项、影响对象及是否阻塞受影响设计 |

所有集合允许为空，用于局部研究；空集合不能作为完整设计已覆盖的证明。`basis` 区分 user_required/user_preferred/recommendation/assumption，不能将参考电路做法升级为用户要求。`conditions` 保留适用条件；明确无额外条件可写“本次设计范围内无额外条件”，未知不能写成无条件。

块的 included 表示当前方案纳入，不等于用户强制；可选/禁止或不纳入/待定分别用 optional/excluded/unresolved。禁止或不纳入原因用相关 requirement 或 design_rule 说明，不能把 excluded 当作所有方案都不允许。

ports 的 id 仅在所属块内唯一，name/role 是开放语义标签，不是物理引脚号；可以表达接口组而不展开每个信号。relations 的 kind 同样开放，例如供电、控制、反馈、数据交换；direction 表达功能流向，不决定电气引脚类型。共同地/共享电源可按需要引入功能分配块或说明关系，不强制构造引脚网表。不要加入 refdes、pin_number、net_id、坐标、连线段或 MCP 操作；也不得在文本中嵌入完整引脚网表绕过边界。

parts 不要求完整 BOM。普通无须明确选型的阻容通过块设计约束表达，特殊晶振、连接器等可以登记。用户只指定系列时保持 part_number=null，并在 role/rationale/gaps 记录系列和待定项；不能补成已确认料号。已知精确身份才填 manufacturer/part_number/package，未知为 null。user_specified 表示用户指定的信息，不承诺所有字段都已明确；proposed/alternative 是研究建议，不能代表 main 已采用。main 的最终选择与实际对象关联进入后续台账，不通过这个文件表示“已放置”。

state=alternative 时必须用 alternative_to 指向被替代的 part ID，其他状态不填写该字段。替代引用只能指向同一器件角色的非 alternative 条目，不能自指或串成替代链；同一角色的备选不表示同时使用。未有偏好时可由一个 unresolved 角色占位，其他候选指向它。relations 的 conditions 须明确不同器件/连接方案的选择条件；两种互斥关系不能都写成无条件连接。未决方案进入 gaps，由 main 选择，不因两端块 included 就自动执行所有关系。

research_needs 列出需要的知识，不使用“IC 必须读、无源器件禁止读”的分类规则。part_id 可为空表示方案层问题，block_ids 可定位影响范围；无精确选型时先解决选型缺口。main 对候选查库，核对身份、范围、覆盖，再按缺项安排阅读；alternative 的知识需求不意味着必须处理所有备选。

sources 中 document/web_page 只用于实际读过的内容，locator 提供 URL、资料 ID 加页/章节或文件定位；search_preview 不能冒充正文阅读。user_input 定位实际任务/澄清；engineering_practice/inference 使用 note 说明依据/推导，不伪造外链。source_ids 是本任务局部 ID，不是 datasheet source_id 或 library_key。只给 URL 不证明内容已读或支持结论，schema 也不检查来源真实性。

## 渐进搜索

1. 根据 main 给定的需求与已有资料，先形成待解决的问题。陌生方案广搜官方参考设计/应用说明；已指定方案或局部修改可以直接定向搜索，不强制先跑一遍广搜。
2. 阅读有价值的结果正文，识别功能块、选型候选、必要约束及缺口，再按缺口深入。搜索语言按资料来源选择，不强制英文；优先原厂/原始设计资料，二手资料可作线索。
3. 边研究边补充同一图景；资料推翻旧建议时明确替换受影响部分，不无条件保留初稿，也不重做无关块。
4. 当所需功能、关系、选型依据与交给 datasheet 核对的问题足以供 main 推进，就停止。不要试图在这里穷尽所有器件参数；未知项如实进入 gaps/research_needs。
5. 结果重复且不再缩小关键缺口，或达到 main 给定时间/调用预算时，停止搜索并回报已有结果和缺口。没有固定 2–5 轮完成保证。需要用户选择的事项交给 main；用户让 agent 自决时，main 可在授权内选择并记录假设，不能将选择伪装成用户要求。

这是一种阅读/研究指导，不新增确定性搜索引擎、强制状态机或搜索记录数据库。

## 校验边界

JSON Schema 检查字段、类型、必填项、枚举和数组内重复 ID 字符串。[validate.py](validate.py) 在 schema 通过后检查以下引用一致性，不修改输入文件：

- 各顶层集合内 id 唯一；requirements 与全部 design_rules 的 claim ID 全局唯一；ports 在各块内唯一。
- source_ids、requirement_ids、block_ids、part_ids 等引用存在；relations 端点 port_id 确实属于指定块。
- alternative_to 的目标存在、非备选且不是自身；同角色/互斥条件的实际语义仍由阅读和 main 判断。
- 用户要求/偏好的 source_ids 至少引用 user_input，外部资料有 locator。optional/excluded/unresolved 块上的关系只返回条件核对警告，不当作非法连接或默认执行连接。

这些检查不证明资料支持结论、参数正确、图景完整或最终电路已实现。正式阅读与绘图验收另行进行；旧 design_intent 示例不自动迁移。

用法：`python tooling/circuit-knowledge/validate.py <knowledge_map.json路径>`。标准输出为 valid/errors/warnings/counts；通过退出 0，输入/结构/引用错误退出 1，参数用法错误退出 2。路径使用 JSON Pointer。警告不使 valid=false；main 必须读条件并判断。无效 JSON、重复 JSON 键、非有限常量与无法读取的文件返回输入错误；schema 错误不继续做引用检查，避免把坏格式误判成引用问题。不会自动修复、入库或检查 URL 内容。

回归：在已安装 jsonschema 的环境运行 `python tooling/circuit-knowledge/test_schema.py` 与 `python tooling/circuit-knowledge/test_validate.py`；本项目依赖可仅在当前进程将 `tooling/skill-validation-deps` 加到 PYTHONPATH，不修改全局环境。回归不执行真实研究，也不声称已检查文本里隐藏的引脚网表。历史实验仅作为只读格式样本，不证明新 persona 已端到端验收。
