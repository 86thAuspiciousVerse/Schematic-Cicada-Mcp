# 实时 Value / Footprint 修改验证（2026-09-27）

复用 Konnect `edit_schematic_component`，新增显式 `source=live` 子集；项目级部署和原文件默认行为保留，不修改 KiCad 或全局配置。

## 实现边界

- 明确 workspace/design_id、当前 snapshot、operation_id，以及 symbol_uuid + reference。
- 只允许 value/footprint 字符串；至少一个，支持清空。其他属性、字段布局、变量展开、null 或控制字符拒绝。
- 目标为受支持单页中的单单元、默认方向/无镜像普通器件；只检查目标符号的几何资格，不因旁边有电源符号误拒绝。
- 以原始 Any 修改 `8/9 → 3 → 5` 字符串构造完整预期对象；实际请求另去掉且只去掉顶层 definition，沿用现有库定义，见下方实机修正。保留其余未知兄弟字节，不回写只读部分投影。缺失字符串按字段顺序插入，避免 hyperlink 已存在时产生非标准顺序。
- 一次 UpdateItems，固定文档/地址、禁用重发；严格解析完整回复并回读。目标 UUID/属性、全部原始对象差异和完整 IR 均需一致，拓扑与引脚不变。
- 独立 `edit-fields-v1` 回执命名空间；不确定结果阻止继续。无自动保存/撤销/ACK/换源/重绑。
- 服务端是完整实例更新，预检后并发修改仍可能被覆盖；`applied_verified` 不证明存在编辑器互斥锁。Footprint 只是原理图字段，不是 PCB 更新或封装库有效性验证。

## 自动验证与审阅

核心相关测试 111 passed、2 ignored；器件工具 135 passed、1 ignored。
新增更新回复解析测试 1 passed，真实 NNG mock 发包/断线不重发测试 2 passed。
项目 hook 20 passed；四进程 context 持久同步回归通过。
一次性实机脚本门禁测试 4 项在普通及 Python -O 模式通过。既有接线66项回归通过。

首轮独立审阅指出全图电源符号误拒绝、空字符串插入顺序两项问题，已修正。
补充真实 `live::project` 处理修改后原始对象、Value-only/Footprint-only/清空/同时修改，回复丢失但回读正确仍未知，以及原始 protobuf 多种 wire type 和长度前缀边界的测试。

## 实机计划与保护

使用现有独立 `validation/live-connection-smoke` 四电阻测试图，不动原三电阻图和其 hook 绑定。
原图 UUID `e6750783-cc3b-474a-965f-ef317fd4c251`，design_id `4692e8db-064a-423f-89c1-c83f56c148cd`。
R1 UUID `18700b4e-f522-4a03-8f6a-81b9a5db39fc`。
脚本 `live_fields_smoke.py` 默认只读；执行必须明确 `--execute --ipc-address ipc://C:/Tmp/kicad/api.sock`，起始为精确已知快照与10条旧回执。使用过后不可重跑执行。

依次修改 R1.value=10k、footprint=Resistor_SMD:R_0603_1608Metric；核对元数据变而拓扑不变，然后验证旧快照拒绝、无变化请求拒绝和跨进程历史重放。全程保存文件及配置哈希不变，旧库/旧回执/ACK受保护。
初次只读预检已通过；正向实机结果另记，不以模拟测试替代。

## 首次实机：属性已更新，但库身份额外改变，已停步

最终脚本静态复审通过后只执行一次。操作 `257e4f62-f509-4b04-b77b-8e1bfffdba7e` 修改 R1.value=10k。
有效回复无header，返回对象与完整请求字节一致；随后live原始对象差异校验失败，返回 `needs_reconciliation`、`dispatch_completed=true`，该操作保持blocked。脚本立即停止，没有发送Footprint修改，也没有到达stale/no-op/重放实机断言。

main显式回读确认当前 R1.value=10k，但lib_id从 `Device:R` 变为 `:R_1`；其余三个器件和全部引脚网络保持不变。当前快照 `5f1add590958daf0c77e38bc0a29835a0b80032524aebf7bc7b3a024da5b4e8e`。受保护保存文件、旧数据库、旧回执、绑定、ACK及配置均通过finally检查。未解封、重试、保存、撤销或重跑脚本；保存的测试图仍是之前四电阻版本，编辑器当前含未保存异常状态。

## Definition-less 更新修正，尚待新的正向实机验证

通过GitHub MCP读取安装版本固定提交 `11152c1ff14d30d7dd6ea690e339c7ea9f0e8f5b`：

- [handleCreateUpdateItemsInternal](https://github.com/KiCad/kicad-source-mirror/blob/11152c1ff14d30d7dd6ea690e339c7ea9f0e8f5b/eeschema/api/api_handler_sch.cpp#L1031) 对无definition的更新显式复制existing LibId、库别名、原生引脚及LibSymbol；有definition则不走该保留分支。
- [SCH_SYMBOL::Deserialize](https://github.com/KiCad/kicad-source-mirror/blob/11152c1ff14d30d7dd6ea690e339c7ea9f0e8f5b/eeschema/sch_symbol.cpp#L908) 在收到definition时新建LIB_SYMBOL；缺定义时跳过定义/引脚重建。其他属性仍整体反序列化，不能只发UUID和Value。

修正只在发送投影中移除顶层tag6，要求唯一、合法length-delimited定义。所有其他原始字节保留；严格回复/回读预期仍为完整原定义加请求字段，绝不接受库标识变化。新增字节级去定义测试与发送payload无definition断言。此离线修正不能追认已失败操作成功，不能自动解除旧阻塞；继续实机测试需用户处理并确认当前未保存状态。

最终113项核心测试通过（2项ignored），包括明确的“正确回复但回读lib_id/definition改变”回归及截断/溢出、嵌套tag6保留测试。修正构建通过，独立静态复审无阻断，审阅agent均已关闭。新二进制只读预检通过，仍为上面的异常快照，不解封/修图；磁盘文件SHA-256仍为 `E1839EBC050A9D0A2017F4C205C8E698007608FD01A36FA4939970AACF03BFE0`，编辑器PID39468仍响应且未保存。
SpecAlign记录设计与证据为proposed，结构有效、无未决发现，不自动采纳其他方案。当时仍等待用户决定如何处置未保存测试状态，该阶段不能报告实机功能全部完成；后续结果见下节。

## 2026-09-28 用户审阅恢复图后的正向实机复测

用户授权丢弃独立测试图上次未保存的异常状态；关闭时选择“放弃变更”，磁盘文件 SHA-256 保持 `E1839EBC050A9D0A2017F4C205C8E698007608FD01A36FA4939970AACF03BFE0`。重新打开同一路径，实时读取 R1–R4 均为 `Device:R`、值 `R`、无封装；上下各一个四引脚网络，原生仍为六段导线。用户提供当前截图并明确表示图一致即可接受和继续测试；main 核对截图与实时视图后，以保存图的快照 `e5cff0e44c0cf234f37457e37ab8a334be47d09e3439b52b8022e0d53fe33d70` 接受当前状态。旧操作 `257e4f62-f509-4b04-b77b-8e1bfffdba7e` 只追加审阅审计并解除其阻塞，原结果仍为 `needs_reconciliation`，未重试、保存、撤销或冒充成功。

复测脚本增加恢复态的一次性门禁：精确快照、磁盘哈希、11条已有回执、旧审计必须与当前快照匹配，发起每次操作前重查回执数，保护旧审计/回执/配置/保存文件；六项纯门禁测试通过。使用新项目 MCP 进程只执行一次 `--execute --after-recovery`。新操作 `f51d6111-69ba-4d94-abff-5f65b4318c27` 将 R1.value 从 `R` 改为 `10k`，`b1bde8de-fbbf-4266-8c18-c70268c49e17` 将 R1.footprint 设为 `Resistor_SMD:R_0603_1608Metric`；两者均 `applied_verified`。每步回读 R1 的 `lib_id` 仍为 `Device:R`，其他器件属性及全部引脚网络不变，拓扑版本保持 `e1ee148bcce2f547b959d0e258e51dfcaf4dd350e73649a4801cfecc214cf656`。过期快照、无变化请求均在派发前拒绝；新成功操作的跨进程同 ID 重放只返回历史回执，非当前图事实。脚本输出 `passed`，main 另行直接 MCP 复读同一终态快照 `b9204c8b4a07aeaa77407215038a66e264282a297d207ecc4868460c336bd466`，原生六段导线未变，保存文件哈希仍未变。

复测后单独核对当前编辑器进程 44144 的可执行文件为 `C:\Program Files\KiCad\10.99\bin\eeschema.exe`，文件版本 `10.99.0.53382`、产品版本 `10.99.0`，同目录 `kicad-cli version` 输出 `10.99.0`。脚本本身未检查具体构建号；这些进程与文件信息只能把证据限定为本机当次运行的 KiCad 10.99.0 编辑器，不能单凭此证明它与所查源码提交逐位对应。

此证据证明本机当次运行的 KiCad 编辑器上、受限普通电阻的实时 Value/Footprint 路径正向通过；不证明电源/多单元/旋转对象、封装库实际存在、并发人工编辑原子性或跨其他 KiCad 版本兼容。编辑器当前含本次**未保存**的 R1 属性修改，关闭时若放弃会回到磁盘旧值；长驻 Codex MCP 的 schema 重载尚未作为本次测试的一部分验证。
