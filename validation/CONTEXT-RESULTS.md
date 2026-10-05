# 持久化派生视图／协作基线 — 2026-09-26

## 本轮实现

在已有 Konnect 的 `sch_analysis` 内增加三个工具：

- `bind_schematic_context`：验证目标，保存工作区位置、随机 design_id、原理图 UUID 与规范化路径。
- `get_schematic_context`：读取当前图，持久保存完整 view 和交付 token，比较该会话上次已确认的版本；读取不自动确认。
- `acknowledge_schematic_context`：显式确认一个设计／会话的交付 token，事务性推进已收到的基线。

实现位于 `community/Konnect/crates/konnect-core/src/tools/sch_topology/` 的
`store.rs`、`sync.rs`、`store_tests.rs`，复用原有 capture 与 diff 语义。
复用 bundled SQLite，无新服务、全局配置或独立 harness。数据保存到调用时显式给出的
workspace 内 `.konnect/cicada/sync.sqlite3`，不写 KiCad 源文件。

调用顺序是绑定 → 使用返回的 design_id 和稳定 session_id 读取 → main 收到并使用结果后确认。
首次上下文 `status=initial_baseline`、`diff=null`，不会说“用户新增整张图”。
session_id 当前由调用方显式提供；尚未自动取得或绑定 Codex hook 的会话身份。

## 验证结果与证据层级

- 本轮新增 16 项持久层测试通过；连同旧拓扑单测共 **39 passed、2 ignored**。
  两个旧真实集成测试默认 ignored，此处不冒充已运行；本轮真实读取另由下面的 MCP smoke 覆盖。
- handler 44 项、router/schema 17 项回归通过。
- 独立审查发现持久 revision 单独损坏可能绕过校验，已补两个 revision 与重算值严格相等检查。
  两项损坏测试断言错误后 head/ack 不变；另增不同候选、确定性交错的旧采集拒绝测试。
  复审未发现本轮剩余必须修项。
- 真实 stdio 验证 `context_mcp_smoke.py` 使用 **4 个新 MCP 进程**：
  - 第一进程绑定临时副本并确认初始基线；退出进程。
  - 第二进程恢复同一 design_id/基线；通过既有 MCP 将副本 R2 从 10k 改为 22k；
    派生结果仅 metadata_changed，拓扑未变；读取后不确认并退出。
  - 第三进程仍看到原未确认差异；另一个会话没有继承该基线，跨会话 token 拒绝。
  - 第三、第四进程同时确认同一 token：一次推进，一次幂等。
  - 迟到 token 被拒绝；live 模式读取此关闭副本失败后，file 基线仍保留。
  - 原夹具哈希保持不变，修改只发生在临时副本中；临时目录随测试结束清理。
- `topology_mcp_smoke.py --live validation/ipc-smoke.kicad_sch` 仍通过：
  首次工具目录 113 项，按项目过滤配置应为 97 项；没有显式 load_toolset。
  file 夹具 4 器件／8 引脚／7 网络；用户当前 live 图 3 器件／6 引脚／3 网络，
  R3.1 未连接，读取前后保存文件内容一致。
- 编译及格式／差异检查通过。未运行整个上游测试集。

改值、拓扑连接与撤销、纯几何变化在持久层测试中使用构造快照；真实 MCP 改值测试
使用关闭的临时副本。没有冒称已在用户画布完成改值、拖动、撤销全套人工验收。
用户先前的实际断线已由 Codex 直接读取／比较验证，但那一轮使用的是进程内快照。

## 当前边界

- 首版一个 workspace 只绑定一张根页。图或元数据整体移动／复制、UUID 替换明确拒绝；
  还没有显式重绑迁移或多图管理。绑定目标须位于 workspace 内。
- 同一 session 不自动切换 live/file；切换所需的显式重建协议仍待实现。
- token 确认代表收到那份观察，不表示此刻编辑器没有继续变化，不是写图授权或互斥锁。
- SQLite 保护多个 MCP 进程的派生数据，不锁 KiCad。IPC 双采样仍不是原子编辑器快照。
- 数据库版本或完整性出错拒绝覆盖；首次建库在 schema 提交前中断可能留下版本 0 文件，
  当前保守拒绝自动恢复。尚无恢复 UI、自动清理／配额或迁移协议。
- 没有 hooks 自动注入、台账、datasheet 库、选择解释或安全实时写图。
- 测试不在本开发工作区创建正式设计绑定；用户后续应显式选择 workspace/图纸后接入。

## 重现及加载

```powershell
$env:PROTOC='C:/CodeX/Schematic-Cicada-With-Mcp/tooling/protoc-36.2/bin/protoc.exe'
cargo test --manifest-path community/Konnect/Cargo.toml -p konnect-core --lib sch_topology --locked -j 1
cargo build --manifest-path community/Konnect/Cargo.toml -p konnect --locked -j 1
.venv-kicad/Scripts/python.exe -B validation/context_mcp_smoke.py
.venv-kicad/Scripts/python.exe -B validation/topology_mcp_smoke.py --live validation/ipc-smoke.kicad_sch
```

旧可执行文件保留为 `target/debug/konnect-before-sync-store-20260926.exe`。
新版保持项目原配置的 `target/debug/konnect.exe` 路径，旧 MCP 进程没有强行终止。
**真实 smoke 为独立客户端，不等于当前 Codex 会话已获得三个新入口**；
需重连本项目 MCP／重启 Codex 后验收新工具发现与直接调用。
