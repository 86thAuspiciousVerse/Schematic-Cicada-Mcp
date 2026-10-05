# Datasheet 知识库首片验证

2026-10-01。实现位于现有 Konnect Rust MCP，没有另起 Python 服务或 LLM harness。

## 已实现

- JSON 为知识主体：`bundles/<目录>/device.json`、`groups/*.json`；SQLite 只保存可重建的派生目录。
- `knowledge_search` 模糊发现器件身份候选；`knowledge_read` 按需读完整目录或一个知识组，精确 variant_id 的范围匹配不等于电气证明。
- 默认跨项目共享平台本机数据目录；项目 `.codex/knowledge.json` 可覆盖根或停用，不从 tool 参数接收任意库路径。
- 每次查询扫描/校验当前 JSON，在刷新事务内捕获候选与诊断。损坏、删除、读取中变化的包不以旧缓存兜底。
- Unicode 分页 cursor 绑定当前正文哈希；知识改动拒绝旧游标。格式与引用校验不判断源 PDF 地址有效性或原文是否支持结论。
- `.json` 扩展名大小写规则在 Python/Rust、各平台统一。SQLite 损坏时保留文件，使用从当前 JSON 新派生的内存索引并返回 index_warning；其他数据库/权限错误不伪装为成功。

## 验证结果

| 检查 | 结果 |
| --- | --- |
| Rust datasheet 模块（含新增知识库测试） | 19 passed |
| Python 格式/引用校验回归 | 21 passed |
| stdio 协议回归 | 20 passed |
| 工具目录与注册数量回归 | 6 passed |
| v10 独立 stdio 合成库测试 | passed；两项目、两进程共享读取，分页、编辑刷新、坏缓存、包损坏/删除拒绝 |
| 既有 datasheet 原文阅读 smoke | passed；205 个源文件未改动 |
| 既有 AMS1117 实验独立检查器回归 | 5 passed；旧抽取产物哈希变化 0 |
| skill 校验 | passed |
| 全库 Rust 单测 | 1661 passed、2 failed、20 ignored；不是全绿 |

两个全库失败位于现有 realtime 工具约束：

1. `router::tests::no_toolset_exceeds_max_size`：sch_components 有 34 个工具，超过上游软上限 20。
2. `router::tests::fixed_records_are_closed_and_only_reviewed_maps_are_extensible`：`cicada_find_receipt/properties/arguments` 不在已审阅开放对象白名单。

本片未调整这些既有写图行为。第一次在 VS 环境跑全库还因中文用户目录乱码出现大批环境性失败；恢复原环境后只剩上述两项。不得将环境失败说成业务缺陷或将本报告说成全库通过。

两轮独立只读评审发现并修复并发索引结果混用、扩展名不一致与损坏缓存阻断。另增根 B-tree 页损坏用例，验证 CREATE/open 之后的表刷新损坏也能使用新内存索引。并发用例覆盖“A提交、B刷新、A构造响应”的确定性交错；尚非长时间并发/大库压力验收。所有评审 agent 已关闭。

## 发布与边界

新构建 `tooling/konnect-build-v10/debug/konnect.exe` SHA256：
`4774a3ca1e51bdf854650020d56faafbe418750dcf3e64d6ec7148a621668add`。
与最终 target/debug 构建一致。项目 `.codex/config.toml` 指向 v10；v9 保留且哈希未变，不修改全局 MCP、hook 或通用 Codex 配置。当前长连接仍需重启/重连后再验证新工具入口。

合成测试只使用临时项目/临时库，并结束所有测试进程；未修改实际共享库，未将旧 AMS1117 实验产物入库，未启动或修改 KiCad。schema 统一移到 Konnect 源码内供独立构建内嵌，Python 校验器读取同一文件；历史实验报告不重写。

完整 main/knowledge/datasheet persona 和编排、真实资料的抽取质量、项目引用与决策台账仍未完成。本次没有重新派发 datasheet 抽取模拟，也没有发布/版本管理工作流。跨项目知识复用不自动复制或登记源 PDF/MinerU 包；需回看原文时仍须登记资料。

可重复执行的合成测试见 `validation/knowledge_library_smoke.py`，运行传入已构建 binary；机器结果见同目录 `RESULT.json`。

## Codex 重连确认

2026-10-01 用户重启后，在实际项目 MCP 连接验证：

- 安装信息返回 `tooling/konnect-build-v10/debug/konnect.exe`，本地 SHA256 与上文一致。
- `knowledge_search({query:"ams1117"})` 成功，total=0、diagnostics=[]、index_warning=null；正式库未导入测试知识。
- `knowledge_read` 对不存在的测试 key 返回明确的 missing/invalid 错误，没有伪造详情。

本次实际 library_root 为打包 Codex 宿主的 `LocalCache/Local/Cicada/datasheet-knowledge`，不是普通终端的默认目录。跨宿主共用应显式配置同一库根，不能猜路径。查询可以初始化空目录与派生缓存，但没有创建知识主体。正式库的有效 detail 读取和真实复用管线未在本次空库上验证；有效包读写行为由此前隔离合成测试覆盖。
