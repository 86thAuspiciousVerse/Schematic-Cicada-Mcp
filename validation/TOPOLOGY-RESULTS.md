# 第一轮 IR 只读切片验证 — 2026-09-26

## 实际完成

在现有 `community/Konnect` 内增加 `sch_analysis` 的两个工具：
`get_schematic_topology`、`compare_schematic_topology`。不修改官方 KiCad；
不新建独立 MCP/harness；项目级配置路径不变；没有安装全局 skill/hook。

实现及契约说明：[CICADA_IR_V1.md](../community/Konnect/docs/CICADA_IR_V1.md)。

## 本机结果

- KiCad：Windows 10.99.0-4187-g11152c1ff1；固定协议依据为
  `11152c1ff14d30d7dd6ea690e339c7ea9f0e8f5b`。
- 新增拓扑测试：最终 25 项全部通过（包含显式启用的 2 项真实集成测试）。
- 工具路由/注册/schema 测试：17 项通过。
- 原有 `sch_analysis` 测试：49 项通过；未运行整个上游测试集。
- `cargo build -p konnect --locked -j 1`：通过。
- 新文件格式检查及 `git diff --check`：通过。
- `cargo xtask fix-doc-counts` 同步上游文档计数：21 toolsets、228 registered、235 total。

真实 file 测试只复制上游 `no_connect_carry_kicad10.kicad_sch` 到临时目录，
导出 KiCad netlist 后得到 4 个器件、8 个引脚、7 个网络，包含显式 NC 与实际连接。
读取前后源文件内容一致。

真实 live 测试只读当前专用 `ipc-smoke.kicad_sch`：磁盘有 2 个符号，
未保存画布有 3 个器件、6 个引脚、6 个网络。实际输出 topology revision 为
`2a06b2a2c3f4181c1e7e2a2f83eee23badc7d682995a46692ba5c8d611573d94`。
磁盘 SHA-256 仍为 `510c460a21b07898d2ffd6a29cedef359290168d49202af4d856a658c76d529c`。
没有保存、改值、移动、选择或撤销用户当前画布。

[topology_mcp_smoke.py](topology_mcp_smoke.py) 通过新二进制的实际 stdio MCP：
initialize → load sch_analysis → tools/list → file/live topology → 相同快照比较。
同时验证过期 snapshot 明确报错、打开图纸的 file 模式被拒绝；两种读法均不改变保存文件。
脚本可重复运行：

```powershell
& .venv-kicad/Scripts/python.exe -B validation/topology_mcp_smoke.py --live validation/ipc-smoke.kicad_sch
```

## 独立审查后的修正

- 文件模式在导出之前拒绝 pin-map / associated-footprints / symbol override，
  防止 pad 编号置换被误认为原理图 pin 编号。这是保守限制；尚未做实际映射图正样本测试。
- 区分电气类型 `no_connect` 与显式标记后缀 `+no_connect`。
- 仅白名单忽略非电气绘图对象；BusEntry 拒绝，未知对象报告 incomplete。
- 兼容 KiCad 导出空 Value 时的 `~`，IR 仍保留源空值。
- 现场确认该 nightly 的 GetItemsResponse 成功但 header 为空：允许缺省 header，
  保留外层精确目标/层级/页面检查；存在而冲突的 header 仍拒绝。

同源 file/live 语义一致性目前是构造输入的规范化测试，不能代称完整真实保存/重开等价验证。
live 显式 NC 关联目前只有 mock 测试；未关联标记返回 unknown/incomplete。
拓扑改变、改位号/值、纯几何变化及不完整读取等差异覆盖目前主要为单元测试。

## 调试进程及下一步

Windows 上旧 MCP 进程占用原二进制，不能删除覆盖；将原文件重命名保留为
`community/Konnect/target/debug/konnect-before-ir-20260926.exe`，没有终止旧进程。
新版现位于项目配置原路径 `target/debug/konnect.exe`。独立 smoke 已使用新版，
但当前 Codex 已连接的进程仍是旧版，需重连本项目 MCP 后才能看到新工具。

后续首项：重连后在专用测试图上采基线，让人手动改值、接线/断线、撤销，
再读取并比较，验证描述准确且未保存改动可见。之后补持久设计绑定/会话基线、
必要实时写图和并发保护；台账、datasheet 库、原生选择解释及 hooks 仍未实现。
此切片不代表完整 IR 验收通过，也不提供原子快照或安全写入令牌。
