# 真实 STM32 知识包：入库、查库、拉取

2026-10-05。仅使用本目录 `store/` 隔离接收库，不将研究测试数据放入正式共享库；主项目配置与原理图未修改。

## 已执行流程

1. 项目A启动真实v20 Konnect MCP，指向全新接收库；`knowledge_search("STM32")` 返回0候选、无坏包诊断。
2. 将前轮真实研究包的device.json和10份groups/*.json复制到该库的bundles目录，共11个JSON。逐文件字节哈希与研究原件相同；目标原先不存在，无覆盖。
3. 同一个仍运行的MCP进程查询STM32、STM32F103、误拼STM32F103C8T7，均发现唯一精确身份STM32F103C8T6/LQFP48，且标记candidate_only。派生SQLite自动生成，没有publish、手写index或重启刷新步骤。
4. 关闭项目A的MCP；独立项目B启动新MCP进程并指向同一接收库。重新查询命中同一library_key，验证跨项目/新进程复用。
5. 项目B用knowledge_read分页拉取完整索引与全部10个组，指定精确variant_id=STM32F103C8T6。完整device/group对象与研究原件相等；每条适用性元信息与独立计算匹配。索引8页、各组7–30页，使用1024字符小页进行压力测试。
6. 拉取内容另存`pulled/device.json`和`pulled/groups/*.json`，再实际执行知识包校验：passed=true、errors=[]。这些是知识JSON，不是源PDF/MinerU包；原始资料并不会随知识查询自动下载。
7. 使用未登记的精确variant_id=STM32F103C8T7读取组被明确拒绝，误拼候选不升级为虚构型号知识。
8. 研究原件和接收库JSON查询前后哈希不变；主项目配置前后检查不变。测试MCP进程均经close结束；首次两进程退出码未保存，不另称均正常退出。

## 产物

- 机器证据：`result.json`
- 补充实测证据：`supplementary-evidence.json`；未登记variant明确返回`unknown exact variant_id; fuzzy candidates are not identity`，不是把任意错误计为正确拒绝。补充MCP进程退出码0，落盘校验退出码0、passed=true、errors=[]、10组。
- 已入隔离库：`store/bundles/st-stm32f103-ds5319-rev18/`
- 已拉取副本：`pulled/`
- 测试脚本：`../transfer_test.py`，故意拒绝覆盖既有目标，不是可重复覆盖运行的安装工具。

这验证的是现有系统的真实入库机制：有效知识JSON落入配置库目录，查询时确定性校验并自动索引；读取工具负责按需返回知识。没有新增入库状态机或发布工具，也没有将测试成功当成全部知识语义/电气正确性证明。

独立审查无阻断；接收目录在主agent创建前实际Test-Path为False，脚本随后加了store不存在的显式断言（首次执行已有独立前检，未覆盖重跑）。补充测试核实了variant错误原因及校验结果。SQLite存在与新进程查询成功只证明跨进程可读，不区分复用旧索引还是由JSON重建。本测试没有独立快照整个正式库或原理图，不把“未使用相关写入入口”夸大为其全部文件字节不变的审计。
