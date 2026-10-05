# 视图上的设计依据注解

<!-- spec
id: DESIGN-VIEW-ANNOTATIONS-V1
status: active
depends_on:
  - REQ-DESIGN-BINDING
  - REQ-EXISTING-SCHEMATIC
  - REQ-SELECTION-EXPLANATION
  - DESIGN-DOCUMENT-BINDING
references:
  - DESIGN-DECISION-LEDGER
  - DESIGN-TOPOLOGY-PROJECTION
  - DESIGN-SYNC-STORE-V1
  - DESIGN-PROJECT-HOOK-V1
-->

采用用户确认的“派生视图附带理由”方案，不采用独立历史台账子系统。旧 DESIGN-DECISION-LEDGER 是未采纳的历史提案，不以本切片声称它已实现。KiCad 是实际电路权威，理由来自 main 提供的持久注解；二者组合返回，不能从电路自动推回未记录的历史理由。注解存于相同 workspace `.konnect/cicada/sync.sqlite3`，绑定同一 design_id；持久内容不是可删除的派生缓存，不能因重建 view 而丢失。

解释目标使用原生组件 UUID+unit 或具体 PinId，不仅用位号、线段 UUID 或派生 net.id。目标与依赖分开：解释对象可有多条理由，一条理由可有多个目标；依赖明确观察器件字段、两个端点连通性、完整网成员或显式信号名。资料定位/外部条件保存为文本，不假装代码能证明其真实性。原图的事后分析须标记 origin=analysis，区别于本次设计选择 origin=design_decision。

投射状态为 matched / needs_review / dormant，分别表示声明的目标与依赖匹配、部分目标缺失或依赖失配、全部解释目标消失；matched 不是电气验收。对象删除后暂存理由，同身份撤销恢复可重新匹配，同名新对象不能继承；不维护重建历史电路的版本系统。显式 remove 只清理该注解，不能级联删除共享对象、其他理由或操作回执。

默认 `get_schematic_context` 和 `cicada_observe_live` 在 view 同级返回 annotations 轻量索引，最多 20 项，选区相关优先、再优先复核项，并明确 total/truncated。选中部分导线时依据当前网络成员关联理由，仅作解释范围，不扩大编辑授权。正文用 `cicada_read_design_annotation(context_token,id)`；不指定 id 时分页读全部索引。理由及适用性有独立 revision，不进入 topology_revision/metadata_revision/snapshot_id，也不进入画布操作身份或历史回执。

写注解由 `cicada_edit_design_annotation(context_token,id,action,...)` 完成：put 创建/修改、rebind 明确接受当前依赖、remove 单项清理。稳定 id 支持相同状态的重复提交；只改文字不能重置基线，改目标/依赖须显式接受，新建须明确给出 targets/dependencies。main 在有意义的操作组后确认实际对象再记录理由，不把每个低层绘图调用当决策，也不增加每次写图的理由参数。首片没有预决策自动绑定操作 ID、事务跨越绘图与理由或无编辑器的注解编辑；注解采样后的人工编辑由下次投射发现，不声称原子锁。

发布同步交付时，在同一 SQLite 事务冻结完整注解索引快照，与 observation_seq 关联；ACK 仍指向交付时快照，不指向注解表最新状态。注解差异相对已 ACK 的冻结快照，初次/旧交付没有注解基线时返回未知，不报整库新增。内容变化和依赖状态变化都可产生 annotation_diff，实际拓扑差异仍独立。选择只影响当前呈现，不进入注解修订/ACK。

项目 hook 只发送经校验的注解变化及总数、复核/休眠/选区关联数量，不带任意理由、资料文本或交付 token。main 涉图回读 view/selection/annotations 并理解后才 ACK；hook 不自动确认。可执行文件校验允许项目内受限版本构建路径，不固定某一旧二进制。自动宿主 next-turn 注入和人工协作须与本地脚本/协议验证分开验收。

<!-- /spec -->

## 电源符号依赖切片

<!-- spec
id: DESIGN-POWER-ANNOTATION-EVIDENCE-V1
status: proposed
depends_on:
  - DESIGN-VIEW-ANNOTATIONS-V1
  - DESIGN-IR-V1-SLICE
references: []
-->

增加可选 `view.power_symbols` 作为同源电源符号身份与接网成员证据，不把电源符号改成普通 components/pins/net members。首片保留当前适配器隐藏位号（# 前缀）对象范围，不宣称通用电源角色分类或从库名证明 ERC 输出。保留 UUID、unit、位号、lib_id、值、封装；实时单引脚符号仅以原生网表 UUID 关联得到同网普通 PinId 集合。保存文件端或无法关联时 connected_pins 为未知/null；空成员仅表示没有同网普通引脚，不等于符号悬空。

在既有注解 dependencies 中增设 `power_symbol_field`，以真实符号位号/可选 unit 解析并保存 UUID+unit，观察 present、lib_id、value、footprint、reference 或 connected_pins。存在依赖不能代替接网依赖，也不能证明模拟电路或 ERC 正确。删除、同名异 UUID 重建、属性/接网成员变化使关联的普通器件/引脚理由待复核；同 UUID 原状态恢复可重新匹配。unknown 不能作为新依赖或 rebind 的已观察值；原有依赖无法读取时 unresolved/needs_review，不能推断 false 或空集合。

辅助源证据进入 snapshot_id，但不重定义既有普通器件拓扑/元数据哈希；旧 v1 view 缺少 power_symbols 时按未观察处理并省略序列化，保持旧快照完整性校验。原有注解冻结、ACK 和 hook 的 annotation_diff 机制复用，不新增工具、不自动接受新状态。不改当前图、不迁移历史记录。直接电源注解 targets、选中电源符号的理由定位、文件电源接网投影及通用角色分类留待后续验证实现。

<!-- /spec -->
