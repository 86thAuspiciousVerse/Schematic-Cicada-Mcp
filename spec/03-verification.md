# 验证计划与当前证据（初稿）

验收原则：结构正确不等于电气正确，图像美观不等于连通性正确，MCP 接口可调用不等于人机协作闭环可用。所有目标测试使用一次性工程或备份；不以用户正在编辑的正式毕业设计文件做破坏性验证。

## 已有证据与覆盖边界

<!-- spec
id: EVIDENCE-LIVE-FIELDS-V1
status: proposed
depends_on: []
references:
  - DESIGN-LIVE-FIELDS-V1
  - EVIDENCE-LIVE-CONNECTION-V1
  - EVIDENCE-WRITE-RECOVERY-V1
-->

2026-09-27 复用edit_schematic_component增加显式实时Value/Footprint分支，UUID+位号定位、独立edit-fields-v1回执，保护与读取复用既有路径。最终核心113项通过（2项ignored），器件135项通过（1项ignored）、接线66项、更新回复解析1项、真实NNG mock发包/断线不重发2项、hook20项通过；四进程context回归通过。实机脚本4项保护测试普通与Python -O通过。独立审阅发现并修复全图电源符号连带误拒绝、空字段插入位置，以及脚本逐步保护/元数据/回执数量核对缺口；电源回归仍是人工Capture，不声称完整电源场景实机覆盖。

在既有独立四电阻测试图执行一次Value=10k，操作257e4f62-f509-4b04-b77b-8e1bfffdba7e回复对象校验通过，但之后回读R1的lib_id从Device:R变为:R_1，额外原始对象变化触发needs_reconciliation、dispatch_completed=true并保持blocked。main再次读取相同异常快照5f1add590958daf0c77e38bc0a29835a0b80032524aebf7bc7b3a024da5b4e8e，四器件/两网络的拓扑与引脚保持原样，R1值已是10k。未继续Footprint、stale/no-op及成功重放测试，不能宣称实时属性完整验收通过。脚本finally核对保存文件、旧库/旧回执/绑定/ACK/配置不变；未解封、重试、保存、撤销或重跑。

固定KiCad提交源码明确支持definition-less更新以保留既有LibId和引脚；随后修正为发送时只移除原始符号顶层definition，所有其他原字节保留，回复与回读仍严格验证完整旧定义和预期属性，不宽容库身份变化。113项核心测试包含该修正及原始字节去定义、无definition发送断言、正确回复不能掩盖回读库标识/定义变化，以及截断/溢出/嵌套tag6保留用例；修正独立复审无阻断，构建通过，审阅agent已关闭。当时新二进制只读预检仍返回异常状态，尚未正向实机验证；后续结果见下段。长驻Codex MCP仍为本轮修改前schema，新代码通过独立项目MCP进程测试。详情见[属性验证记录](../validation/LIVE-FIELDS-RESULTS.md)。

2026-09-28 用户先授权丢弃测试图未保存的异常状态，main关闭时放弃变更并重新打开原保存文件；四电阻均恢复为Device:R、值R、无封装，仍为两个四引脚网络和原生六段线，磁盘SHA-256不变。用户提供当前图截图，确认与main读取一致即可接受继续；main比较截图和实时完整视图后，以快照e5cff0e44c0cf234f37457e37ab8a334be47d09e3439b52b8022e0d53fe33d70执行受控恢复，仅记录当前状态审计、解除旧操作阻塞，原needs_reconciliation结果不追认为成功。复测脚本增加精确快照、保存文件哈希、旧审计和11条旧回执门禁及逐步保护，6项纯测试通过。仅在独立测试图一次执行新操作f51d6111-69ba-4d94-abff-5f65b4318c27（R1.value=10k）和b1bde8de-fbbf-4266-8c18-c70268c49e17（R1.footprint=Resistor_SMD:R_0603_1608Metric），均applied_verified；main直接实时复读同一终态b9204c8b4a07aeaa77407215038a66e264282a297d207ecc4868460c336bd466。R1的lib_id始终Device:R，其他元件属性、两网络、引脚分区、拓扑版本及六段原生导线未变；旧快照/无变化写入拒绝，跨进程重放只回历史回执。保存文件/旧审计/ACK不变，编辑器当前的R1修改尚未保存。当前编辑器进程来自本机KiCad 10.99.0的eeschema.exe（文件版本10.99.0.53382）；脚本没有断言具体构建或与所查源码提交一致。该证据仅覆盖本机当次编辑器的受限普通器件实时属性路径，长驻Codex MCP重载、人工并发、电源/多单元/旋转器件与封装库有效性仍未验收。

<!-- /spec -->

<!-- spec
id: EVIDENCE-LIVE-NO-CONNECT-V1
status: proposed
depends_on:
  - DESIGN-LIVE-WRITE-COVERAGE-V1
references:
  - VERIFY-LIVE-WRITE-COVERAGE-V1
-->

2026-09-29 在独立绑定的 `validation/live-wire-compat-smoke` 图上，预检仅打开这一张原理图、C1.2 为孤立未连接脚、写入门禁无阻塞。新构建的独立 MCP 子进程执行一次 `cicada_mark_no_connect(C1, 2)`：回执操作 ID `911dd6f6-0804-888c-9426-1bf8fa3070d3` 为 `applied_verified`，原生对象 ID `604e6d1f-0a3e-466d-849a-a3ee72d80705`，写后视图 C1.2 为 `no_connect`、其余引脚连接保持不变，且回读验证了原生对象位置与 48 mil 尺寸。随后独立只读 `cicada_observe_live` 和 `live_no_connect_smoke.py --inspect-after` 得到同一现场快照 `19bd3ce5ddbd1476f441ec8726bf773431c4f6c14a88f3786e21063f2aa4cbbc`，门禁仍无阻塞，持久回执未被重试。磁盘文件写前写后 SHA-256 均为 `CBAA143DA8B2DB03E80053E279DC2F668F827B8C13D002597EF03F7F2FD4341B`，没有自动保存。

首次执行脚本在 MCP 返回成功后因测试断言变量遮蔽错误误报 `NC not in derived topology`；已修复脚本，未重复派发写入，以上独立回读与回执确认是真实结果。相关核心 `sch_topology` 125 项通过、2 项 ignored（加入斜线回归后局部 4 项通过）；IPC 回复解析 4 项、NC 真实 NNG mock 单发/断线不重发 2 项通过。此证据仅覆盖该版本 KiCad、单页默认方向普通器件上的一次标记；标签、电源、交点、并发人工编辑和长驻 Codex MCP 重载仍未验收。

<!-- /spec -->

## Agent 面向实时运行时入口的首片验证

<!-- spec
id: VERIFY-LIVE-WRITE-COVERAGE-V1
status: proposed
depends_on:
  - DESIGN-LIVE-WRITE-COVERAGE-V1
  - VERIFY-RUNTIME-FACADE-V1
references: []
-->

新增电气写图原语逐项验收，不以工具出现或单测通过替代现场验收。`cicada_mark_no_connect` 的首片测试包括：语义位号/引脚唯一解析、未连接孤立引脚可写、轴向或斜向导线/标签/既有NC占点时拒绝、目标或快照变化拒绝、失联不重发、回复类型/数量/逐项状态/文档不符处理、写后仅一个 48 mil 可见尺寸的原生NC对象与目标引脚状态变化、其他元数据/网络/对象不变、相同操作回执复用和编辑器关闭时不退回磁盘写图。真实 KiCad 测试应只在独立绑定的临时图上执行，检查保存文件、人工选区及 ACK 不被隐式修改；任何写后差异进入需核对并阻止后续写入。局部/全局标签、电源符号与交点须分别增加同级测试后才算覆盖，不因本首片完成而标记为已验收。

`cicada_add_local_label` 还须验证首次命名与第二个同名标签恰好合并预期两网、重复/非法名称/占点/NC/已命名目标拒绝、无引脚网络的同名歧义拒绝、回包 LocalLabel 类型与文本/坐标/朝向、原生对象差异与元数据不变。相关单测不能代替真实 KiCad 网表与图面回读；失败不得改写为文件模式或自动重试。

`cicada_add_global_label` 需分别验首次全局命名、第二个同名合网以及第三、第四个同名标签继续合入一网；不得再按“标签对象数=胜出网络数”拒绝。还需检查 passive 形状、全局名称不加 `/`、同名局部/电源与无引脚网络歧义拒绝、既有同名标签引脚锚点归属、全局/局部操作 ID 不冲突、运输断线不重发及保存文件不被隐式修改。既有标签只在线段上而尚不能投射到唯一网络时，须说明保守拒绝范围，不误称 KiCad 不支持多标签。

`cicada_add_power_symbol` 验证首次命名与第二个同名符号合网、KiCad 自动实例的 power 类型/库 ID/单元/原点引脚/编号/值/位置、原生对象只有一次新增、普通器件元数据不变；错误库/占点/已有异名目标/同名线段歧义在派发前拒绝。`cicada_add_junction` 验证两根不同网络直导线的唯一正交内交点、不带交点的原始两网、添加后恰好一个可见圆点及四引脚合网；端点/T 形/多段、已连通、额外触线及占点拒绝。两项均测定同标记回执、目标/快照变化、回复类型/数量/逐项状态、失联不重发、保存文件与 ACK 不被隐式修改；独立图的成功不等于复杂图、人机交错与所有电源库符号已验收。

<!-- /spec -->

<!-- spec
id: EVIDENCE-LIVE-LOCAL-LABEL-V1
status: proposed
depends_on:
  - DESIGN-LIVE-WRITE-COVERAGE-V1
references:
  - VERIFY-LIVE-WRITE-COVERAGE-V1
-->

2026-09-29 在同一独立电容测试图上，局部标签 `DATA_1` 的首次现场写入确实新增于 C2.2，原生对象及其他对象的精确差异校验已通过，但旧预期把名称按未加作用域的 `DATA_1` 比较；KiCad 当前完整实时网表实际输出 `/DATA_1`，故操作 `cf641b51-37a6-8192-9faa-9cc7971c3cb7` 被标为 `needs_reconciliation`、`dispatch_completed=true`，项目写入门禁被阻断。后续独立只读观察仍为完整快照 `d62f30ee23bb26c35bb301047ac6700d9fb2e3cff17e6590753ca2a54ce7f797`：C1.2 维持 NC，C2.2 属于单引脚 `/DATA_1` 网络，C1.1/C2.1 原连接未变。没有重试、另发 ID、保存、撤销或自动解除阻塞。

已将局部名称预期修正为 `/NAME` 并加入同名电源、作用域外标签及嵌套文本锚点保护。修正后的拓扑模块测试 132 项通过、2 项 ignored；IPC 测试通过，MCP 独立子进程启动与离线拓扑烟测通过。用户核对测试图截图，确认 C1.2 NC、C2.2 `DATA_1`、原有 C1.1—C2.1 连线不变；main 再次只读检查同一完整快照、原回执 `dispatch_completed=true` 且 `can_accept_current_state=true`，按用户确认以 `accept_current_state` 记录审计并解除该操作的写入阻塞。原操作结果仍为 `needs_reconciliation`，没有追认为成功，也没有重发、保存或撤销。

重新读取无阻塞的完整现场视图后，独立 MCP 子进程只在这张测试图执行一次第二标签操作 `d5bbcc40-4363-833f-b36b-d9f566f8b4c7`：在 C1.1 放置同名 `DATA_1`，创建原生标签 `c04d2fad-c9be-4ee6-8361-f5cc6388400b`，回执 `applied_verified`。写后快照 `36cff67c21144fc58182bafffd43b4ecbd94055125fbb9be14f817f86aa2bf6f` 的 `/DATA_1` 网络恰含 C1.1、C2.1、C2.2，C1.2 仍为 NC；保存文件哈希不变。该电容两脚同网仅是牺牲测试图的命名合网实验，不是可用电路设计。

独立代码复审指出同名旧网络含 NC 的预检缺口及原合网单测仅覆盖两引脚。已加派发前 NC/unknown 检查，以及独立指定三引脚读回网络的单测；局部标签 8 项、拓扑模块合计 134 项通过（2 项 ignored）。首次新命名的正向 `applied_verified` 实机用例、更多标签/电源/交点及人工并发仍待验收。项目级长驻 MCP 当前占用其 Windows 可执行文件，暂不能覆盖部署；新的工具模式尚未在长驻 Codex MCP 重启后核验，实机验证使用的是独立新构建。

<!-- /spec -->

<!-- spec
id: EVIDENCE-LIVE-GLOBAL-LABEL-V1
status: proposed
depends_on:
  - DESIGN-LIVE-WRITE-COVERAGE-V1
references:
  - VERIFY-LIVE-WRITE-COVERAGE-V1
-->

2026-09-29 独立创建并绑定 `validation/live-global-label-smoke` 两电容测试图；保存文件仅有 C1/C2 四个互不相连的引脚，编辑器只打开这一张，实时视图完整且写入门禁无阻塞。最初准备时 MCP 未找到已安装的 `Device` 符号库，只留下空白测试图；核对后显式配置本机 KiCad 10.99 符号目录，才在该空图上添加 C1/C2 并绑定，未覆盖既有图纸。

独立新构建通过项目绑定运行时先后执行四次 `cicada_add_global_label`，每次均先只读观察、单次派发、回执 `applied_verified`、再读原生对象和派生网表，且每次保存文件 SHA-256 不变：C1.1 首次 `SIG_A`（操作 `3273784d-80f1-868b-b2b4-5775d050ba56`）；C2.1 同名合为两引脚网（`dca2d660-1552-8a6e-8a1a-d4a5ec395836`）；C1.2 第三个标签合为三引脚网（`1579553f-2dd0-8498-83d0-75a256f21160`）；C2.2 第四个标签合为四引脚网（`b6348b4c-c394-83be-af57-95dfc9c2da35`）。独立于派发进程的项目 MCP 再读同一终态快照 `69e406b5fd5528e4185e1ef54a874d5f1c8fed98fc3f70c234942d6c41a3f8d6`，仅有包含四引脚的无前缀 `SIG_A` 网络，元数据不变、无阻塞。此图四个电容引脚同网仅是测试，不是可用设计。

复审发现初版 `global_label` 未进入运行时语义身份表，并指出全局与局部同参数可能复用操作 ID、以及对象数比对误拒绝第三个标签。已增加独立全局操作身份及回执查询枚举，并改为逐个检查同名旧标签的原生锚点映射到唯一同名网络；局部/全局共用受保护执行路径。最终相关拓扑模块 140 项通过、2 项 ignored，IPC 全局标签 mock 单发及失联不重发测试通过。实机证据仅覆盖单根页、默认方向普通器件、标签在器件引脚处；手工放在导线段的同名标签、跨页标签、并发人工编辑与项目级长驻 MCP 新工具目录重载尚未验收。

<!-- /spec -->

<!-- spec
id: EVIDENCE-LIVE-POWER-JUNCTION-V1
status: proposed
depends_on:
  - DESIGN-LIVE-WRITE-COVERAGE-V1
references:
  - VERIFY-LIVE-WRITE-COVERAGE-V1
-->

2026-09-29 仅为本轮另建并绑定 `validation/live-power-junction-smoke` 六电容单根页；保存图上 C1.1—C2.1 与 C3.2—C4.1 是两根互相垂直、交叉但未相连的直线，C5/C6 独立。只打开此测试图，使用独立新构建的项目 MCP、明确的 KiCad IPC 端点和每次最新实时标记。测试过程中不保存、不重试未知请求、不撤销、不 ACK，保存文件 SHA-256 每次不变。

电源符号：C5.1 首次放置 `power:+3V3` 操作 `425566b2-ddad-88aa-8d84-0bd8e8a56abd`，新增 `#PWR01`/UUID `dbba67f3-4772-4d26-a40e-88986a5ec2c5`，回执 `applied_verified`，该单引脚网络被命名 `+3V3`。首次尝试给 C6.1 添加第二个同名符号时，现有坐标解析器把已放置电源引脚误要求映射成普通器件 IR，结果 `refused`、`write_attempted=false`（回执 `6b829f61-f079-8a91-b4bc-2ec1f31bbc25`），没有改图；修正为跳过 IR 明确不覆盖的电源符号引脚后，以新观察状态重新测试，操作 `511e60ac-6df5-864f-8eb9-ef279dd87fb1` 新增 `#PWR02`/UUID `21a1399f-5aa9-4452-a3b6-92e3add868df`，同名网络恰含 C5.1、C6.1，`applied_verified`。

连接点：在同一测试图最新快照下，agent 只指定 C1.1 与 C3.2，运行时求得唯一交叉点；操作 `ebc26530-3063-807a-8fb1-1b026cffd4b5` 新增原生 Junction UUID `18807cb4-72bc-4285-ab73-c6ca765f2d3d`，返回 `applied_verified`，KiCad 实时网表恰将原两网合为 C1.1、C2.1、C3.2、C4.1 四引脚网络。两项写入均通过原生对象增量与同源派生拓扑核对。当前证据仅覆盖默认方向普通器件、全局单原点引脚电源及两根直线内交叉；复杂多段/T 形、局部电源、人工交错编辑与项目级长驻 MCP 重启加载新工具仍待验收。

复审后补上写前与回读边界：电源库定义必须先证明是单原点 `power_in` 引脚、`#PWR` 参考名的全局电源；回读的原生符号引脚也须是 `power_in`；连接点预检须检查原生电源引脚而不只看普通引脚 IR。独立重新打开同一保存测试图后，`power:PWR_FLAG` 在 C5.1 被精确拒绝（`write_attempted=false`，快照不变）；随后 `power:+3V3` 在 C5.1、C6.1 分别新增 `#PWR01`/`#PWR02`（操作 `605cd4ab-1199-817a-865a-ffb230436e9d`、`306dcd90-0a4b-8ece-954d-a0515b0e7682`），同名网恰含两引脚；连接点操作 `1652fc32-44b9-89ea-9ea4-f39cdf94b742` 合并四引脚网，三项均为 `applied_verified`。最终只读快照 `d8830b5a9b1b21ecafc904201213a6387f613d7b9a58c92ab007186d38a70a65`，写入闸门清空，保存文件仍未变化。项目级 MCP 配置已加入该机 KiCad 10.99 符号库路径；新二进制已核验哈希并部署，待 Codex 重启后核对新工具目录及项目级环境注入。

最终部署后又从原生 IPC 只读核对当前测试图的 `#PWR01`、`#PWR02`：各仅一个引脚，原生电气类型均为 `EPT_POWER_INPUT`（值 8），位置均为符号原点。未保存或修改图纸。

相关拓扑模块 147 项通过、2 项 ignored；Junction IPC mock 的精确请求与失联不重发 2 项通过。测试脚本：`validation/prepare_live_power_junction_smoke.py`、`validation/live_power_junction_smoke.py`。测试图的未保存改动只用于验证，不是可用电路。

<!-- /spec -->

<!-- spec
id: VERIFY-RUNTIME-FACADE-V1
status: proposed
depends_on:
  - DESIGN-RUNTIME-FACADE-V1
  - VERIFY-BATCH-PRODUCER
references: []
-->

在独立绑定测试图上，唯一打开的原理图经新入口读取应得到与原有实时派生视图一致的器件、网络和压缩选区，不修改保存文件、ACK 或人工选区。只加载分析工具组时不得出现新的画布写入口；专用画布写工具只随写入工具组加载，既存的项目内状态写入不以此项冒充完全无副作用。重复相同标记和同一意图不能重复派发；MCP 重启、标记淘汰、超过十分钟、超过单标记意图上限、编辑器关闭、目标切换、快照变化及多文档歧义必须拒写或要求重读，不切到文件写入。重启后以旧标记和完全相同参数应只读找回持久回执；更改意图不能指向旧回执，找不到回执不能自动重试。按位号/引脚号连接时，运行时应使用实时原生引脚几何而非让 agent 传坐标；按位号改值/封装时应从同一实时图解析 UUID，不要求 agent 再抄 UUID。验证成功连线、属性修改、错误引脚、已有网络、交叉旧线和不支持的视觉障碍边界。放置符号触及既有电气网络时不得报告 `applied_verified`，须保留需核对回执并阻止后续写入；视觉符号外框避障未完成前不得宣传为已支持。成功写入后的下一标记须以新回读为依据，离线历史回执不生成“当前”标记。

2026-09-28 已有初步证据：本地隔离构建的 MCP 子进程调用 `cicada_observe_live`，读取唯一打开的四电阻验证图，得到 4 器件、2 网络、空选区和上下文标记；该调用只读，未执行新入口的写入。相关 `sch_topology` 单测 115 项通过、2 项 ignored；Codex 当前长驻 MCP 仍使用旧可执行文件，需重启后才能检验新工具目录。单元/只读实机证据不能替代上述写入及交错编辑验收。

<!-- /spec -->

<!-- spec
id: EVIDENCE-BASELINE
status: active
depends_on: []
references: []
-->

在本机 Windows 环境中，历史候选 `community/kicad-agentic-mcp` 已使用 Rust 1.96.0、Protobuf 36.2 和 KiCad 10.99 nightly 对应库路径完成 `cargo check --workspace --locked` 与 `cargo test --workspace --lib --tests --locked -j 1 --quiet`，测试进程退出码为 0。部分仓库自带集成测试按其原有条件被忽略；此证据只说明旧候选的基线可构建、可运行，不能直接代表当前 Konnect 上游，更不说明新增协作能力已实现。实际命令、环境变量、日期与结果见[测试记录](../validation/RESULTS.md)。

<!-- /spec -->

<!-- spec
id: EVIDENCE-LIVE-READ
status: active
depends_on:
  - EVIDENCE-BASELINE
references: []
-->

旧候选中的只读现场测试 [`live_schematic_read.rs`](../community/kicad-agentic-mcp/crates/konnect-ipc/tests/live_schematic_read.rs) 在已打开的测试原理图中读取器件实例，并断言编辑器内器件数量大于磁盘上保存的器件数量；该测试以 `--ignored` 显式运行两次均通过，命令见[测试记录](../validation/RESULTS.md)。它证明旧候选的 IPC 底层可读取本机当前未保存的原理图器件，不证明现有 MCP 已能自动订阅变化、生成拓扑 IR、批量写入或注入 Codex 上下文。

另有[本机 IPC 探针记录](../validation/RESULTS.md)验证了指定版本上放置器件、创建导线、读取选择与网表、人工修改和撤销。它与上述社区 MCP 集成测试应分别看待：前者验证 KiCad 接口能力，后者验证社区项目的 IPC 底层可复用；两者合起来仍未验证完整协作闭环。

<!-- /spec -->

<!-- spec
id: EVIDENCE-KONNECT-UPSTREAM
status: active
depends_on: []
references: []
-->

当前候选 `community/Konnect` 已克隆并固定观察到的提交 `9de9d0d`。本机对上游运行 `cargo check -p konnect-ipc --locked` 和 `cargo check -p konnect-core --locked` 均通过；新增独立的[只读现场测试](../community/Konnect/crates/konnect-ipc/tests/live_schematic_read.rs)以 `--ignored` 显式运行，确认上游 IPC 从已打开的 KiCad 10.99 测试图读到比磁盘保存版更多的器件。上游原理图写入工具仍以 `.kicad_sch` 文件编辑为主，打开编辑器时会拒绝该路径；这项测试未验证 MCP 级实时拓扑读取、写入或事件订阅。命令和边界见[测试记录](../validation/RESULTS.md)。

<!-- /spec -->

<!-- spec
id: EVIDENCE-CODEX-HOOK-DOC
status: active
depends_on: []
references: []
-->

[OpenAI Docs 的 Hooks 说明](https://learn.chatgpt.com/docs/hooks)明确列出 `UserPromptSubmit` 事件及 `additionalContext` 输出，也说明该事件的 `matcher` 当前不生效、MCP tool hook 依赖已连接服务；[插件打包文档](https://developers.openai.com/plugins/build/plugins)说明插件可携带 hook，但启用插件不等于 hook 已获用户信任。这是官方文档证据，不是本项目在 Codex 桌面宿主上已经跑通 hook→KiCad MCP 的现场测试。

<!-- /spec -->

<!-- spec
id: EVIDENCE-KONNECT-FILE-ANALYSIS
status: active
depends_on: []
references: []
-->

2026-09-26 对本地固定提交 `9de9d0d` 的只读代码探索确认：[`sch_connectivity.rs`](../community/Konnect/crates/konnect-core/src/tools/sch_connectivity.rs) 已有几何并查集连通性计算；[`sch_export.rs`](../community/Konnect/crates/konnect-core/src/tools/sch_export.rs) 同时有文件摘要和调用 kicad-cli 导出网表的路径，不依赖 agent 操作历史。现有内部摘要主要分析单文件，网络列表来自标签，无标签引脚可能输出 `~`；部分线段附着与缺失内嵌符号处理存在限制，总线完整语义未确认，不能视为任意原理图的完整 IR。

[`tools/mod.rs`](../community/Konnect/crates/konnect-core/src/tools/mod.rs) 已有工程候选、Sheetfile 引用和实例路径遍历；[`editor_navigation.rs`](../community/Konnect/crates/konnect-core/src/tools/editor_navigation.rs) 的 live 目标含页面实例路径与对象身份，而部分文件写工具仍主要按 schematic/reference 定位。上述是静态实现证据，不等于本项目多页读写集成已通过。官方[原理图格式](https://dev-docs.kicad.org/en/file-formats/sexpr-schematic/)定义实例路径；[编辑器文档](https://docs.kicad.org/10.0/en/eeschema/eeschema.html)描述标签作用域及共享子页编辑影响。

<!-- /spec -->

<!-- spec
id: EVIDENCE-KONNECT-LICENSE
status: active
depends_on: []
references: []
-->

本地固定提交 `9de9d0d` 的 [Cargo.toml](../community/Konnect/Cargo.toml) 声明 `AGPL-3.0-only`，不是 MIT；[LICENSE](../community/Konnect/LICENSE) 包含 AGPLv3 全文，[THIRD_PARTY.md](../community/Konnect/THIRD_PARTY.md) 包含第三方声明，[COMMERCIAL.md](../community/Konnect/COMMERCIAL.md) 说明上游另有商业许可选项。许可证第 2 节区分运行与输出，第 5/6 节约束修改版源码/非源码分发，第 13 节规定修改版远程网络交互的对应源码提供要求。该证据不表示已取得商业授权，也不替代针对本项目实际发布方式的法律判断。

<!-- /spec -->

## 拟议验收场景

<!-- spec
id: VERIFY-IR-SEMANTICS
status: proposed
depends_on: 
  - REQ-DERIVED-IR
  - REQ-TOPOLOGY-CHANGE
  - REQ-SINGLE-SCHEMATIC-MVP
  - DESIGN-TOPOLOGY-PROJECTION
references: []
-->

首版使用单页夹具覆盖串联、并联、无标签网络、悬空引脚、显式 no-connect、网络标签、交叉未连接与有连接点的连接，对照同源 KiCad 网表验证引脚连接分区及器件属性。加入旋转/镜像符号；不足以解析的符号或连接构造必须报告不完整，不能静默漏器件或合并网络。实际连接未变的移动不推进拓扑修订；移动导致断开时必须推进。仅改阻值刷新元数据而不伪装成拓扑变化，datasheet 推断不进入源文档没有的字段。

同一保存状态下，文件后端与 live 后端产生等价拓扑；未保存编辑后 live 结果应反映变化而非磁盘旧状态。清除测试目录中的可重建 IR 缓存、不触碰原图或台账后，从同一源重建等价拓扑。连续读取发生变化、读取失败和缺少数据不能被标记为完整快照。跨页/层级/重复实例的完整连通性测试后置，首版只验收范围识别与拒绝误用。

<!-- /spec -->

<!-- spec
id: VERIFY-HUMAN-EDIT
status: proposed
depends_on: 
  - REQ-HUMAN-AI-COLLAB
  - REQ-TOPOLOGY-CHANGE
  - REQ-DESIGN-BINDING
  - DESIGN-SYNC-RECONCILIATION
  - VERIFY-IR-SEMANTICS
references: []
-->

人在目标测试图中增删元件、修改连接、撤销/重做、移动图元；下一次用户消息与 AI 操作组边界应得到正确当前状态及净差异。连接未变的移动和选择变化不报电气拓扑变化；移动断线须报告。两次快照之间改后撤销可返回无净变化，不能声称拥有完整操作历史。未知来源修改不一概标成人工操作；`AS_BUSY`、断连、不完整读取不能报全图删除。

模拟已采集但 hook 注入失败、摘要送达但尚未确认、迟到摘要和重连：再次显式读取仍应看到相对已确认基线的变化，不被另一次 hook 读取提前消费；重复投递不重复执行写图动作。确认状态按设计与会话隔离。

<!-- /spec -->

<!-- spec
id: VERIFY-BATCH-PRODUCER
status: proposed
depends_on:
  - REQ-BATCH-AND-VISUAL
  - REQ-INTENT-CLARIFICATION
  - REQ-EDITOR-FALLBACK
  - REQ-SINGLE-SCHEMATIC-MVP
  - REQ-DESIGN-BINDING
  - DESIGN-BATCH-EXECUTION
  - VERIFY-IR-SEMANTICS
  - DESIGN-MAIN-PRODUCER
references: []
-->

main agent 在同一会话中汇合 knowledge/datasheet 成果，记录结构化设计意图；对于会实质改变电路的未决选择先询问用户，用户停止追问或授权自行决定时记录假设并开工。main 以绘图模式连续调用 MCP 单项工具放置多个器件并连接它们，不派生独立的写图 producer，也不直接改写 `.kicad_sch`；测试不以新增批量接口为通过条件。每次调用的成败和可取得的创建身份须明确，操作组完成后回读的拓扑差异与同源网表应符合预期连接表：打开时验证未保存 live 状态及实时网表，关闭时验证写后保存文件及其 KiCad 导出网表，两种模式分别验收。故意制造过期拓扑版本、仅属性被人工修改但拓扑未变、目标文档不符和中途失败/响应不明，验证冲突与部分成功被明确报告；main 随后回读当前状态，能安全续做或协调，不重复放置、不覆盖人工修改。另在编辑器打开时尝试社区 MCP 原有文件编辑路径，验证它拒绝写入并保留未保存内容。该条保留旧 ID 以保持追溯，正文已按合并后的角色定义验收。

<!-- /spec -->

<!-- spec
id: VERIFY-CONCURRENT-EDIT
status: proposed
depends_on:
  - REQ-HUMAN-AI-COLLAB
  - DESIGN-BATCH-EXECUTION
  - VERIFY-BATCH-PRODUCER
references: []
-->

在 AI 单项写入前、核对与执行之间、两次工具调用之间、操作组对账前后分别安排人工改图，记录每类交错的真实结果。分别测试人工改动与 AI 目标对象及依赖网络确实独立、同一对象/网络重叠、独立性无法判定三类情况：第一类在重新校验最新状态后可继续且不得覆盖人工编辑，后两类须停止受影响写入。不可原子阻止的竞态应在操作组完成后对账并停止受影响的后续写入，要求人工协调或按对象身份安全修复。不得用全局 Ctrl+Z 回滚可能包含人工操作的历史。`BeginCommit`/`EndCommit(CMA_DROP)` 的实际行为可另作探索，不作为首版并发安全的通过条件，更不把协议存在当作已具备互斥锁。

<!-- /spec -->

<!-- spec
id: VERIFY-DATASHEET-REUSE
status: proposed
depends_on:
  - REQ-DATASHEET-REUSE
  - DESIGN-DATASHEET-KB
  - DESIGN-DATASHEET-KNOWLEDGE-GROUPS
  - DESIGN-DATASHEET-APPLICABILITY
references: []
-->

同一准确 IC 首次任务由 datasheet agent 阅读原文、增量整理知识组并保存到共享本机库；第二个独立项目先查库并拉取，不再派发该 agent。核对适用型号/封装、组覆盖和来源依据，缺少所需知识组、身份不匹配或资料适用性无法确认时不得伪命中；补齐缺项后生成新的派生 index，不能以旧 index 遮蔽缺口。项目记录实际引用的器件/组身份和源文档修订依据；不以恢复旧知识版本、独立发布或人工审批状态机作为通过条件。记录命中/未命中及节省的重复处理次数，以支持毕业论文评估。本条完整 agent 工作流仍是待执行验收；合成库两个项目/进程的查询验证不能代替真实抽取、引用台账与减少重复派发的验收。

模糊候选查询不能代替精确适用性判断；混合主题组仅部分事实适用、文档共通范围不覆盖目标或条目范围尚未明确时，不能将整组算作满足任务的命中。未明确内容仍允许带说明返回为候选，由 main 核对或补读。

<!-- /spec -->

<!-- spec
id: VERIFY-MULTI-TOPOLOGY
status: proposed
depends_on:
  - REQ-MULTI-TOPOLOGY
  - REQ-INTENT-CLARIFICATION
  - VERIFY-BATCH-PRODUCER
references: []
-->

从不同自然语言需求分别生成经典 DC-DC 转换电路与 STM32 最小系统原理图，在同一套 agent/MCP/IR 流程下核对器件、引脚网络、关键 datasheet 约束与人工可读性；不得靠针对某个案例硬编码的固定网表或直接套用社区 `apply_template` 通过测试。若借鉴模板作为设计参考，应在台账和实验报告中标明。具体器件、输入输出条件、复杂度和评分阈值应在实验设计中进一步固定，示例通过不等于任意电路均正确。

<!-- /spec -->

<!-- spec
id: VERIFY-SELECTION-ANSWER
status: proposed
depends_on: 
  - REQ-NATIVE-EDITOR
  - REQ-SELECTION-EXPLANATION
  - REQ-EXISTING-SCHEMATIC
  - REQ-DESIGN-BINDING
  - DESIGN-NATIVE-SELECTION
  - DESIGN-DECISION-LEDGER
  - DESIGN-NEXT-TURN-CONTEXT
references: []
-->

在官方未修改源码的编辑器中分别点选、多选、框选器件，再询问用途；MCP 返回读取时刻的原生选择，不需要右键加入上下文。混选导线/标签时保留对象类型；清空选择后不得沿用旧集合；读取失败明确为未知而非空。选择错文档或已失效对象时不串用其他设计记录。

有真实台账时引用其依据；对人工新增、已改动或没有台账的器件，仍能结合当前 IR、画面与必要 datasheet 给出有依据的功能分析，同时明确事实、推断、未知原始理由。事后推断若保存须保留推断身份和观察版本，不能下一轮变成“原作者决定”。选择变化不能推进拓扑版本。

<!-- /spec -->

<!-- spec
id: VERIFY-PLUGIN-BOUNDARY
status: proposed
depends_on:
  - REQ-ISOLATED-ENABLEMENT
  - DESIGN-PLUGIN-ISOLATION
  - DESIGN-NEXT-TURN-CONTEXT
references: []
-->

启用并信任插件 hook 后，`UserPromptSubmit` 在用户消息提交时提供当前状态、选中器件和精简差异；未信任、MCP 不可用或 hook 失败时不得假装同步成功，应走显式读取或报告未知状态。停用插件后，不再自动加载专用提示、MCP 或 hook，普通 Codex 对话不受到原理图上下文影响。重启或临时断连后恢复时，差异不重放成错误的重复修改，也不漏掉最终当前状态。

<!-- /spec -->

<!-- spec
id: VERIFY-EDITOR-FALLBACK
status: proposed
depends_on: 
  - REQ-EDITOR-FALLBACK
  - REQ-DESIGN-BINDING
  - DESIGN-EDITOR-AUTHORITY
  - DESIGN-NEXT-TURN-CONTEXT
references: []
-->

默认打开绑定的目标编辑器；用户关闭后，正在执行的 IPC 动作不得悄悄降级重试成文件写入。下一轮说明保存文件模式、选择和未保存画布不可用；重新读取保存状态后才继续文件任务。关闭时选择保存与放弃保存分别测试，基线必须反映实际结果而不是旧 live 快照。重新打开后读取当前状态，不沿用旧选择/版本；无法确认编辑器状态时不能当成已关闭。

<!-- /spec -->

<!-- spec
id: VERIFY-EXISTING-BASELINE
status: proposed
depends_on: 
  - REQ-EXISTING-SCHEMATIC
  - REQ-DERIVED-IR
  - DESIGN-EXISTING-BASELINE
  - DESIGN-TOPOLOGY-PROJECTION
references: []
-->

用一份受支持的既有单页原理图，初始不提供任何本系统台账、知识图景、IR 缓存或动作日志；只读接入后得到正确 IR，源文件哈希不变，不发生自动保存、重新标号或修线。首份快照标为接入基线而非本轮人工全图新增。再用编辑器未保存修改验证 live 派生；无台账时能回答带明确依据和不确定性的功能问题，不编造原作者理由。首次经系统修改后只记录这次新决策；后续重新接入不丢弃有效绑定，也不重建虚假历史。

<!-- /spec -->

<!-- spec
id: VERIFY-DESIGN-BINDING
status: proposed
depends_on: 
  - REQ-DESIGN-BINDING
  - DESIGN-DOCUMENT-BINDING
  - DESIGN-DECISION-LEDGER
references: []
-->

用一次性文件测试：正常编辑改变内容哈希而不换设计身份；重命名/移动且确认唯一身份后仍关联原台账；复制为另一文件但保留文档 UUID（以及复制项目元数据的情况）时，不自动合并设计记录，须解决副本歧义。路径不变但文档 UUID 改变时不盲用旧记录。器件仅改位号仍按 UUID 关联，删除后新建同名器件不继承旧理由。切换窗口不改变绑定目标，旧对象/旧版本提示不得落到其他图。

<!-- /spec -->

<!-- spec
id: VERIFY-SINGLE-SCHEMATIC-SCOPE
status: proposed
depends_on: 
  - REQ-SINGLE-SCHEMATIC-MVP
  - REQ-DESIGN-BINDING
  - DESIGN-DOCUMENT-BINDING
  - DESIGN-TOPOLOGY-PROJECTION
references: []
-->

在含多个 `.kicad_sch`、同名不同路径文件及备份的目录中明确选定一份独立单页图，验证仅该目标被读取/写入，不因目录扫描或窗口焦点转移而合并/换图。歧义时澄清；层级、共享子页和多页输入只做范围识别，未验证支持前不自动写入。局部只读结果必须标明覆盖范围与缺失内容，不宣称完整项目拓扑；跨页网表正确性与实例级修改留待后续阶段。

<!-- /spec -->

<!-- spec
id: VERIFY-LICENSE-RELEASE
status: proposed
depends_on: 
  - EVIDENCE-KONNECT-LICENSE
  - DESIGN-LICENSE-BOUNDARY
references: []
-->

正式分发前核对固定上游提交、许可证/第三方声明、修改说明、实际发行版本与对应源码/构建材料的一致性；联网服务另核对适用的源码获取入口。独立客户端/skills、嵌入 fork 的模块和生成的设计成果分别说明边界，不能整体误标 MIT，也不把工程检查通过当法律合规认证。未确定学校成果归属或闭源商业方案时将其列为发布待决，不以毕业设计内部测试代替发布审查。

<!-- /spec -->

## 开工门槛与后续里程碑

<!-- spec
id: EVIDENCE-IR-V1-SLICE
status: active
depends_on:
- EVIDENCE-KONNECT-UPSTREAM
references:
- DESIGN-IR-V1-SLICE
-->

2026-09-26 首个只读 IR 切片已在 Konnect 内实现并验证：新增读取/比较工具，25 项拓扑测试（含 2 项本机真实 KiCad 集成）、17 项路由/schema 测试、49 项原分析工具回归通过；新版构建和实际 stdio MCP 读取/比较通过。file 读取一次性复制夹具得到 4 器件/8 引脚/7 网络；live 读取专用测试画布得到 3 器件/6 引脚/6 网络，而磁盘只有 2 个符号；原文件保持不变。独立审查后修正 pin-to-pad 映射拒绝、NC 类型/标记区分、未知对象完整性和空 Value 处理。详见[验证记录](../validation/TOPOLOGY-RESULTS.md)与[实现契约](../community/Konnect/docs/CICADA_IR_V1.md)。

这仅证明声明范围内的读取/规范化/比较能力：同源 file/live 等价、属性/几何/连接差异有单元测试，但完整真实手动编辑—再读取—解释回合尚待运行；live 显式 NC 关联没有正样本验证，未知情况仍报不完整。没有持久 design_id、自动写图、台账、datasheet 库或 hook 注入；未运行整个上游测试集。当前 Codex 旧 MCP 进程仍在运行，新二进制已放到原配置路径并由独立进程测试，重连后才加载新工具。不能把此证据当作最终 IR、写图、协作或并发安全验收。

<!-- /spec -->

<!-- spec
id: EVIDENCE-SYNC-STORE-V1
status: active
depends_on: []
references:
  - DESIGN-SYNC-STORE-V1
  - EVIDENCE-IR-V1-SLICE
-->

2026-09-26 后续验证已超过早期 IR 切片的记录时点：Codex 重启后实际发现 94 个项目工具，直接通过 MCP 读取三电阻并联，再对用户断开 R3 上端的修改读取并比较，得到拓扑变化、属性不变。这证明该图的人工修改—派生视图—解释回合，不证明自动 hooks 已实现。

随后在 Konnect 内实现三工具持久化上下文切片，SQLite 保存设计身份、派生视图、会话已确认基线及交付 token。16 项持久层测试和 23 项旧拓扑单测通过（另 2 项旧真实集成测试默认 ignored）；handler 44 项、router/schema 17 项通过。四个真实 stdio MCP 进程在临时副本上验证基线重启恢复、未确认改值差异不丢失、会话隔离、迟到确认拒绝及跨进程重复确认幂等；原图只读。独立审查发现并修复两个持久 revision 字段损坏漏检的问题，复审通过。详见[本轮记录](../validation/CONTEXT-RESULTS.md)。

本轮三个新工具仍须重连后在 Codex 当前会话验收；workspace 只绑定一张明确根页，移动／复制／换模式只做拒绝保护，不代表完整重绑迁移已完成。尚无 hooks 注入、自动宿主会话绑定、台账、datasheet 库、持久层恢复 UI 或安全实时写图。几何／撤销差异主要为构造测试，真实改值测试只操作临时文件副本，不能称用户画布全流程均已验收。

<!-- /spec -->

<!-- spec
id: PLAN-MVP-DELIVERY
status: proposed
depends_on: 
  - EVIDENCE-IR-V1-SLICE
  - EVIDENCE-SYNC-STORE-V1
  - EVIDENCE-PROJECT-HOOK-V1
  - EVIDENCE-SELECTION-CONTEXT-V1
  - EVIDENCE-SEMANTIC-SELECTION-V1
  - EVIDENCE-LIVE-PLACEMENT-V1
  - EVIDENCE-WRITE-RECOVERY-V1
  - EVIDENCE-LATE-IPC-V1
  - REQ-SINGLE-SCHEMATIC-MVP
  - REQ-BATCH-AND-VISUAL
  - VERIFY-EXISTING-BASELINE
  - VERIFY-DESIGN-BINDING
  - VERIFY-SINGLE-SCHEMATIC-SCOPE
  - VERIFY-IR-SEMANTICS
  - VERIFY-HUMAN-EDIT
  - VERIFY-BATCH-PRODUCER
  - VERIFY-CONCURRENT-EDIT
  - VERIFY-DATASHEET-REUSE
  - VERIFY-SELECTION-ANSWER
  - VERIFY-PLUGIN-BOUNDARY
  - VERIFY-EDITOR-FALLBACK
  - VERIFY-MULTI-TOPOLOGY
references: []
-->

已有证据足够开始 Konnect 原理图适配，但不足以宣称系统完成。按可验收切片推进，所有写入只用专用测试图：

1. 固定单图目标、设计绑定和测试夹具，支持空白图与无历史记录的既有图接入。
2. 完成实时/文件读取、IR 派生与差异。先跑通“人工修改未保存图 → MCP 读取 → agent 正确说明变化”。
3. 复用/适配单项写图工具，跑通“agent 放置器件并连接 → 画布可见 → 回读网表确认”，不做首版必需的批量接口。
4. 验证交错编辑、失败/响应不明、身份歧义、编辑器关闭与重开；安全边界通过后再扩大自动绘图范围。
5. 集成 knowledge/datasheet 工作流、知识库复用及台账；打通原生选择解释和下一轮同步，区分资料事实与历史理由。
6. 完成项目级调试到插件启停的验证，再以 DC-DC 与 STM32 单图案例评估生成、解释、修改及知识复用；多文件/多窗口管理后置。

具体器件、任务约束、评分阈值和 datasheet 审核规则仍待细化。项目 command hook 的拓扑变化、原生混合选区和清空已有本图真实桌面证据；新版语义压缩摘要也已重连确认桌面事件，复杂边界仍待验收。通过配置/只读接口测试不等于写图与协作验收通过，检查工具也不能代替电气正确性验证。

<!-- /spec -->

<!-- spec
id: EVIDENCE-PROJECT-HOOK-V1
status: active
depends_on: []
references:
  - DESIGN-PROJECT-HOOK-V1
  - EVIDENCE-SYNC-STORE-V1
-->

2026-09-26 在 Codex 已重连、三工具实际可用并确认用户修改 R2 为 R22k 后，新增项目级 UserPromptSubmit hook 与本地薄桥接；未修改全局配置或信任状态。15 项单元/传输测试通过，覆盖开关、项目范围、会话/目标验证、不注入源文本、失败降级、超时清理，以及只调用 get_schematic_context 而不确认的边界。独立审阅指出工具白名单漏检和 file 导出后代进程超时清理缺口；已补齐白名单/黑名单停用检查，并将自动 hook 限定为 live，file 在启动前拒绝；显式 MCP file 工具保持不变。

2026-09-28 将固定测试图指针改为项目内唯一打开原理图的已有绑定解析。27 项 hook 单元测试通过，覆盖切换已有绑定、未绑定/无编辑器/多编辑器拒绝、UUID 不匹配拒绝、不可读进程仍计入多窗口、注入内容总长度上限。独立审阅发现不可读命令行可能被进程列表过滤、长选区摘要可能超过 1200 字节注入上限；已改为先计进程数，再压缩摘要并把回读指令置前。本机只开四电阻 `live-connection-smoke.kicad_sch` 时，真实桥接识别其 workspace、design_id `4692e8db-064a-423f-89c1-c83f56c148cd` 与根 UUID，返回 4 器件/2 网络、initial_baseline；后续手动 smoke 增加 1 条候选交付，已确认基线及保存原图未变，摘要 1070 字节。未自动 ACK 或重绑。该手动桥接证明本机目标解析和读取链路，不等于新版桌面 UserPromptSubmit 已实际注入；多窗口活动焦点仍不可识别，须拒绝自动选择。

手动子进程调用真实桥接/MCP 两次均约 0.19 秒完成；现有 live 测试图返回 3 个器件/3 个网络，拓扑和元数据相对上次确认均未变化。两次分别创建候选交付，但该会话 ack_seq 均保持 4，保存原图哈希未变。当前 CLI 0.152.0 的 hooks feature 为 stable/true，仅证明该 CLI 的本地能力，不代替桌面宿主证据。

上述手动测试后，用户审核 hook 并手动断开 R3 下端，下一条消息在任何工具调用前实际注入 UserPromptSubmit 摘要：observation_sequence=7、topology_changed=true、metadata_changed=false、3 器件/4 网络。main 随后 live 回读序号 8，snapshot_id 与摘要一致，确认 R3.2 脱离 R1.2/R2.2，R3 两脚均未连接、R1/R2 仍并联；回读前 ack_seq 仍为 4，显式确认回读 token 后才推进为 8。下一轮自动摘要返回无拓扑/属性变化。该案例证明“手改—下一轮自动注入—main 回读—显式确认”链路，不代替多场景可靠性验证。selection、完整 skill 兜底和插件打包不在这项原始切片证据内；不能据此宣称 VERIFY-HUMAN-EDIT 或 VERIFY-PLUGIN-BOUNDARY 全部通过。复现入口见 [hook 说明](../.codex/hooks/README.md) 与 [验证记录](../validation/HOOK-RESULTS.md)。

<!-- /spec -->

<!-- spec
id: EVIDENCE-SELECTION-CONTEXT-V1
status: active
depends_on: []
references:
  - DESIGN-SELECTION-CONTEXT-V1
  - EVIDENCE-PROJECT-HOOK-V1
-->

2026-09-26 在 Konnect 中为 get_schematic_context 增加独立 selection 结果，并扩展项目 hook 的身份摘要。代码不修改原生编辑器、选择集合或原图；选区不进入 view 哈希及 SQLite。补 upstream 解码器缺失的 nightly SchematicSymbolInstance 与 SchematicLine 只读身份处理。

43 项拓扑/持久化/选区测试通过、2 项旧真实集成默认 ignored；4 项 IPC 解码测试、18 项 hook 测试通过，四个真实 MCP 进程的既有 context smoke 回归通过。独立审阅发现 upstream GetSelection 回包未校验类型，已补精确 SelectionResponse 类型检查及缺失/错类型/合法空响应测试，防止错误回包冒充空选择。新 MCP 在实际打开的三电阻图上读取空选区成功，empty/[] 与对应 view 的 snapshot_id 一致，原图保存内容未变、已确认序号仍12；不以空选择证明符号多选已通过。

随后用户真实选中 R1、R2 及六段导线，桌面 hook 序号21报告8对象，main 序号22回读匹配并显式确认。用户清空选择并仅调整线形后，hook 序号23及 main 序号24均报告空选择；拓扑与元数据未变，仅源快照变化，确认基线推进至24。该证据覆盖此图的混选、清空与几何不触发拓扑变化，不等于所有选区场景通过。最初切片不关联导线网络；后续能力及测试见 EVIDENCE-SEMANTIC-SELECTION-V1。字段/单独引脚等未支持选择返回 unknown。现有独立台账未实现，不编造历史设计原因。记录见 [selection 验证](../validation/SELECTION-RESULTS.md)。

<!-- /spec -->

<!-- spec
id: EVIDENCE-SEMANTIC-SELECTION-V1
status: active
depends_on: []
references:
  - DESIGN-SEMANTIC-SELECTION-V1
  - EVIDENCE-SELECTION-CONTEXT-V1
-->

2026-09-26 实现原生选中导线/标签经网表成员映射 IR 网络、默认语义选区及显式原始明细参数，项目 hook 新增有界 schema 2 摘要。模拟测试覆盖100段线折叠到一个网络、标签/导线去重、缺失与歧义成员、图形线拒绝、外页/不一致成员拒绝，以及同网等数量换选的指纹区别与顺序稳定性。测试结果及复现命令见 [语义选区验证](../validation/SEMANTIC-SELECTION-RESULTS.md)。

用户在当前三电阻图中只选中一小段导线后，新 MCP 子进程只读结果为直接选中器件0、原始对象1、网络1、未映射0；该网络完整引脚集合为 R1.1/R2.1。默认不返回线段 UUID，显式请求仍能读取原始对象。手动调用项目桥接用时0.203秒，输出同一语义网络/指纹；已确认基线保持27、保存原图未变。随后用户重启 Codex、保持原选区：真实桌面 hook 序号35返回新版语义摘要，main 当前 MCP 序号36回读匹配，拓扑/元数据/源快照未变，显式确认至36；此案例的新版自动注入验收通过。独立静态审阅无阻塞项，建议的等数量换选回归已补入；未修改全局配置或用户信任。

<!-- /spec -->

<!-- spec
id: EVIDENCE-LIVE-PLACEMENT-V1
status: active
depends_on: []
references:
  - DESIGN-LIVE-PLACEMENT-V1
  - VERIFY-BATCH-PRODUCER
  - VERIFY-CONCURRENT-EDIT
-->

2026-09-26 在既有 add_schematic_component 增加保守 live 分支和持久执行回执。58项核心相关测试、39项器件工具回归、20项hook及四进程context回归通过。IPC放置解码及断线不重发各1项通过。独立审阅发现并修复NNG默认重发隐患，并将参数拒绝测试改为完整合法请求的单项变异；复审无剩余阻塞。用户保存关闭原图后，经社区 MCP 创建并独立绑定新测试图：旧快照拒写、打开编辑器时的文件路径拒写、实时单次 Device:R/R1 放置及同源原始对象/IR回读通过；退出MCP后重复相同operation_id只返回历史回执，不新增器件。原三电阻图、新图的磁盘哈希以及ACK均未改变，新R1留在编辑器未保存状态。具体UUID、脚本与限制见 [放置验证记录](../validation/LIVE-PLACEMENT-RESULTS.md)。

这证明首个单项实时放置路径，不证明导线、批量绘图、真实人机交错与撤销、所有符号及窗口场景通过。该切片完成时没有台账理由、错误后的解封接口或完整插件工作流；未决执行回执会保守阻止后续写入，不能通过换ID或删库绕过。新接口在测试子进程验证，Codex长驻连接的新schema须重连后另验收。后续有限恢复能力单独记录于 EVIDENCE-WRITE-RECOVERY-V1，不回溯扩大本条原始证据。

<!-- /spec -->

<!-- spec
id: EVIDENCE-WRITE-RECOVERY-V1
status: active
depends_on: []
references:
  - DESIGN-WRITE-RECOVERY-V1
  - EVIDENCE-LIVE-PLACEMENT-V1
-->

2026-09-26 实现 get_schematic_write_status 与 reconcile_schematic_operation：读取历史回执与新鲜 live 状态；仅对有明确 dispatch_completed=true 的终结未决操作，在用户审阅、回执版本和快照一致时记录“接受当前状态”审计并解封，不重放、不修改原图、不推进ACK。pending、崩溃、传输结果不明及缺少完成证据的旧回执仍拒绝解封。接受现状不是追认原操作成功，也不是编辑器互斥锁或独立身份认证。

63项核心相关测试通过（2项原真实集成默认ignored），含5项新增恢复测试；20项hook和四进程context回归通过，构建成功。新二进制的真实MCP子进程确认工具注册并读取旧成功回执；因无可用IPC端点返回当前状态未知，缺少用户审阅的确认被拒绝，测试图保存哈希、回执、会话ACK和观测数量均不变。恢复成功及并发竞争仅在临时构造库验证，没有对真实项目执行正向解封。独立审阅提出并闭合旧回执资格和两项测试缺口，复审无剩余发现。详见[恢复验证记录](../validation/RECOVERY-RESULTS.md)。

本轮重启后的现有放置schema已可见，但新增恢复工具只在独立子进程验收，长驻MCP仍需重载。未验证真实编辑器中的正向恢复、一般断线/崩溃恢复或任意并发编辑；未实现实时接线、设计理由台账、datasheet工作流。项目hook仍绑定原三电阻图，未为测试切换绑定或修改全局设置。

<!-- /spec -->

<!-- spec
id: EVIDENCE-LATE-IPC-V1
status: active
depends_on: []
references:
  - DESIGN-LIVE-ENDPOINT-V1
  - EVIDENCE-LIVE-PLACEMENT-V1
-->

2026-09-27 修复Cicada实时适配器启动无端点后不再发现的问题，保持写入地址固定及显式目标校验。69项核心测试通过（2项原真实集成默认ignored）、构建通过、20项hook及四进程context回归通过。真实新MCP同一进程通过临时只读NNG中继模拟端点“无→有→无→有”，能在端点出现/恢复后读取真实打开的空白测试图，缺失时不发布观测；请求未打开的原三电阻图被拒绝。文件哈希、绑定身份、ACK、执行回执未变，成功读取正常推进观测序号。恢复工具只读/拒绝回归也通过，未执行真实正向解封。独立审阅指出离线旧回执被发现失败遮蔽的问题，已改为事务内先查旧回执、只为新操作发现并预留，补相应测试；另补Native传输固定地址和只读中继不可被Python优化移除的安全门，2项中继测试在普通及-O模式通过。细节见[验证记录](../validation/LATE-IPC-RESULTS.md)。

此证据不是实际关闭/重开编辑器或写入中断的现场测试，也不覆盖多窗口或上游所有工具。现有长驻MCP须一次重载才能采用新代码；后续正常晚开编辑器无需因此重启。项目hook仍绑定原图，单独打开测试图不会自动更换hook目标。

<!-- /spec -->

<!-- spec
id: EVIDENCE-LIVE-WIRE-V1
status: proposed
depends_on: []
references:
  - DESIGN-NUMERIC-REQUEST-IDENTITY-V1
  - DESIGN-LIVE-WIRE-V1
  - EVIDENCE-LIVE-PLACEMENT-V1
  - EVIDENCE-WRITE-RECOVERY-V1
-->

2026-09-27 复用add_wire新增显式live分支，未新增批量接口或修改KiCad。第一张独立测试图中两次放置通过，导线实际创建并回读连通，但严格回复header校验失败；安装版本源码确证CreateItems不填header，已允许完全缺省而拒绝显式不完整/冲突身份，并保留同源读后核对。旧回执仍为outcome_unknown且dispatch_completed=false，未解封或改写。

用户保存关闭首图后，另建不同路径、不同文档UUID的live-wire-compat-smoke，既有hook绑定未变。两次放置通过，旧快照拒写及打开编辑器时文件模式的明确锁冲突通过，导线回复无header被正确接受且原始对象差异验证通过。但预期拓扑校验发现本地引脚定位错把实时IPC坐标按库文件Y轴翻转：真实R1.1/R2.1连通，却预测为两个pin 2。已改为SSO_0且无镜像时实例位置加原生局部坐标；未扩大旋转/多单元/一般走线范围。

真实前后IR与只读采集的原生对象形成独立回归夹具，明确断言两个pin 1、精确返回导线及独立源网表；80项核心拓扑/保护/回执测试通过、2项真实环境测试默认ignored，65项接线和134项器件回归通过（器件另有1项渲染ignored），3项测试脚本保护测试通过。独立审阅无阻断问题。脚本要求显式一次性测试工作区并拒绝已有执行回执，错误拒写探针必须核对具体锁冲突及原图/实时快照不变，全部完整性检查完成后才可打印通过。

第二张图的历史操作保留needs_reconciliation、dispatch_completed=true，不将离线修正追记为实机成功。用户随后提供截图并明确确认“看起来正常，你可以继续了”；main回读同一快照，调用reconcile_schematic_operation记录接受当前状态审计并解除该回执阻塞，未重放上端导线或改写旧结果。修正后的新MCP子进程以新意图连接原本孤立的R1.2/R2.2，操作3042b31e-71e4-403f-b446-bf02e555fbab返回applied_verified、dispatch_completed=true、response_document_present=false；UUID、几何、精确原始对象差异及预期拓扑均通过。当前两电阻上端相连、下端相连，恰有两个网络，元数据不变。另一个MCP进程重复同一成功操作仅返回历史回执，回读快照不变，未重复画线。

收尾脚本初版误把binding.head观测序号计入身份、假定未ACK时没有会话行，以及直接比较Windows长路径前缀，相关断言已在独立只读验收脚本修正：比较design_id/文档UUID与samefile身份、确认ack_seq仍为null。live_wire_result_smoke.py通过，旧异常结果与用户审计保留，检查本身不修改原图或数据库。编辑器保持打开且未保存，没有自动保存、撤销或ACK；原三电阻图、用户保存后的首张测试图及首图绑定/回执/会话/观测和hook配置均未变。本证据覆盖受限单根实时导线与用户确认后的恢复，不涵盖一般折线、已有网络合并、任意并发或完整VERIFY-BATCH-PRODUCER；当时Codex长驻add_wire旧schema仍需重新加载，实际写入通过新项目MCP子进程验证。详见[接线测试记录](../validation/LIVE-WIRING-RESULTS.md)。

随后用户重启Codex，新live schema已可见，但发现原始JSON哈希区分127与127.0，导致同一旧请求被拒绝。按DESIGN-NUMERIC-REQUEST-IDENTITY-V1修正，新回执使用版本化规范数值哈希，旧回执只作有界兼容匹配。用户报告编辑器退出后，按要求重新打开同一测试图，实时读取确认为空图；此前两电阻是未保存状态，不从历史成功回执推断当前仍存在，不自动重建或解封任何操作。编辑器退出原因仍未确定，此修复不能称为修好了编辑器崩溃。

修复后86项核心拓扑/保护测试通过（2项ignored），65项接线、134项器件（1项ignored）、20项hook、3项脚本保护测试及四进程context回归通过，二进制构建成功。numeric_receipt_smoke.py在新MCP进程以127和127.0重放已知成功旧回执均通过，改成128被请求身份检查拒绝；当前空图快照、三个测试库全部表数据、受保护原图和hook配置不变，历史哈希/结果/恢复审计未迁移，无重新画线/保存/ACK。普通及Python -O运行均通过。独立审阅后将unit排除出数值归一化范围，复审无剩余发现；编辑器仍在运行且响应。当时Codex长驻进程仍是修改前的二进制，数值修复仅通过独立项目MCP进程验证，不能以子进程测试冒充该链路已更新。

用户再次重启Codex后，明确说明编辑器随Codex退出而退出，暂不要求处理其生命周期；此为用户观察，尚未独立验证具体进程管理机制。main重新打开同一测试图，首次读取因接口未就绪拒绝，随后相同长驻MCP读取成功（观测14，ACK仍null），无切源或重绑。通过Codex直接调用add_wire，以整数127重试已知成功旧操作，返回replayed_receipt=true、receipt_is_current_state=false；改成128明确拒绝。get_schematic_write_status实时回读仍为空图且快照不变；直接调用前后，三个测试库文件、当前原图及hook配置SHA-256均不变。该证据关闭数值修复的长驻连接重载验收项，不代表进行了新画图操作，不改写历史结果或确认交付。

<!-- /spec -->

<!-- spec
id: EVIDENCE-LIVE-CONNECTION-V1
status: proposed
depends_on: []
references:
  - DESIGN-LIVE-CONNECTION-V1
  - EVIDENCE-LIVE-WIRE-V1
  - EVIDENCE-WRITE-RECOVERY-V1
-->

2026-09-27 为社区add_schematic_connection增加显式实时直线/单拐弯分支，可通过两个引脚合并其完整已有无名称网络；原add_wire、文件默认及项目hook绑定不变。核心拓扑/保护/回执测试98项通过（2项ignored），接线66项、器件134项（1项ignored）、IPC回复解析3项、双线单次请求/断线不重发2项、hook20项、旧脚本保护3项、新接口固定地址保护2项（普通及Python -O）通过；四进程持久context回归通过。独立审阅发现并修复合法部分失败回复丢失完成证据，以及测试空图预检与MCP可能使用不同端点的问题。模拟测试覆盖已完成部分创建仅人工审阅后恢复，不把它和超时混同，不改旧单线回执政策。

独立live-connection-smoke中实际放置4个Device:R及两根横线均验证成功；随后一次L形CreateItems已令R1.1/R2.1/R3.1/R4.1连为同一网络，其余4个pin 2保持孤立，但旧严格对象差异验证返回needs_reconciliation。只读检查发现KiCad将旧横线与新增共线段自动合并，旧UUID沿用、冗余新线消失；并非精确新增两根对象。实际操作49a32d98-1df8-4148-8d88-7af80e366a6e保留dispatch_completed=true及blocked；无重试/解封/保存/撤销/ACK。当前快照a71e939548fe5c95d2a29a9d06f1e3b020377ad3a28b876b740287c22a2cab9e经直接MCP复读一致。原三电阻图、既有测试库/原图和hook配置均未改变。

根据实机差异增加窄共线合并核验，离线模型覆盖连续区间、保留组内UUID、属性/未知字段/无关对象不变及完整网络分区；UUID/Vector2内未知字段在该归一化路径拒绝，不能在解码时丢掉。回执区分creation_reply_uuids与实际仍存在的created_uuids。该修复本身不追记或解除实际失败回执；此时尚未进行共线兼容后的新正向实机写入，原执行脚本未抵达成功重放断言，不能宣称原整套实机验收通过。

随后用户提供四电阻截图并明确确认正常；main直接context观测13及状态检查确认同一快照，以真实回执版本调用reconcile_schematic_operation，记录用户审阅审计并解除单个阻塞，未重放上端连接或改写旧needs_reconciliation结果。另一次性followup在当前测试图下端执行两个直线连接与R2.2到R3.2的vertical_first连接，三者均applied_verified，元数据及每步完整分区通过。最终操作c78ffbe6-0494-437a-93bd-db025f890f4e正确通过共线兼容核验；KiCad这次保留新横线UUID、删除旧相邻横线，不同于首轮保留旧UUID。测试脚本原先错误假设只会剩1个新UUID，因而末尾断言中止；修正为原生完整跨度几何核对，并通过独立只读收尾脚本验收，没有重跑绘图或新增操作绕过。

重载验收补记：用户随后重启Codex并要求main重开已关闭的编辑器；首次显式live读取因无端点拒绝，打开同一路径后同一MCP恢复读取，无切源/重绑。保存后的图保留4器件、6根实际导线及2个四引脚网络，观测21、ACK null、快照7ee3eedbb9a1d56a7ed619daebf12117734478cd77a67edba2127b996021cc6d；与历史after_view相比仅snapshot_id/source_fingerprint不同，其余视图字段相同，原生六线几何验证通过，窗口无未保存标记。新版live连接schema已可直接调用；保留原始请求路径写法、以整数127重放最终成功ID，返回replayed_receipt=true且receipt_is_current_state=false；同ID改128在派发前拒绝。当前视图、回执、四库与sidecar集合、保存文件、配置和hook哈希均未变。此项关闭下述历史阶段的长驻重载待验收，不是新增绘图；hook仍绑定原三电阻图。另确认路径字符串不进行斜杠归一化：先用正斜杠重放被拒绝，改回原始反斜杠成功；记录此限制，本轮不改身份规则。

live_connection_result_smoke.py普通及Python -O均通过：当前4器件/6线段/2网络，上端4个pin 1和下端4个pin 2分别同网，快照ab69b64b34f18e70e2d2f730625772610d3f74aac8c323a10e08f421bb6bcb4d；新进程以相同成功ID及整数127重放仅返回历史回执，当前原生几何和视图未变，旧失败结果与人工审计保留。四个测试数据库、sidecar文件集合与内容、保存文件、项目配置和hook哈希不变，无保存/撤销/ACK。98项核心测试重跑通过（2项ignored），4项新增测试脚本前置保护在普通及-O模式通过。独立审阅发现并修复收尾时未重新枚举数据库旁文件、原生线段顺序导致误报两项测试问题；重跑通过，复审无新发现，审阅agent已关闭。main直接context观测20确认最终同一快照，ACK仍null，编辑器仍响应。该证据确认受限先竖后横及原生共线合并的正向实机路径，不追认旧先横后竖操作成功，不覆盖任意路径和并发。新live连接schema及修正尚未在Codex长驻连接重载；测试使用新项目MCP子进程。编辑器仍打开未保存。详见[单拐弯连接验证](../validation/LIVE-CONNECTION-RESULTS.md)。

<!-- /spec -->
