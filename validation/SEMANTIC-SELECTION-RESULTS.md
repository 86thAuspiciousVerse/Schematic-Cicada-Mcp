# 语义选区映射验证（2026-09-26）

在既有 Konnect 适配中新增，不改 KiCad 编辑器或全局 hooks。IR 仍从当前实际文档/网表派生，不从 agent 操作推演。

## 实际画布

用户只选中 R1/R2 上方网络的一段线。新版 MCP 子进程返回：

- 直接选中器件：0；原始对象：1；涉及网络：1；未映射：0。
- 网络完整引脚集合：R1.1、R2.1。
- 默认省略线段 UUID 等原始明细；显式 `include_selection_objects=true` 返回一个原生对象，快照和选区指纹匹配。
- 保存原图哈希不变，已确认基线始终27；测试不保存图、不改选区、不执行 ACK。
- 手动桥接测试用时0.203秒，输出同一网络与指纹，不再逐段注入 UUID。

原生网表只读探测还确认：当前上下两个 R1/R2 网络各包含3段导线，可直接按原生引脚/对象成员对应 IR，不需另写几何连通性算法。

## 回归

Rust 拓扑/持久化/选区测试：49 passed、2项旧集成默认 ignored。Hook 测试：20 passed。既有四进程 context smoke 通过。构建通过。独立静态审阅无阻塞项，建议补充的等数量换选测试已实现。

新增测试覆盖100段线折叠为一个网络、标签/导线去重、同网换选另一段的指纹区别、原生返回顺序稳定性、无映射/歧义/图形线、外页与不一致引脚成员拒绝。默认语义响应不返回原始对象，显式参数仍可取明细。

复现（请先由用户选中一段目标导线）：

```text
.venv-kicad/Scripts/python.exe -B validation/selection_mcp_smoke.py --expect --expect-net-count 1
.venv-kicad/Scripts/python.exe -B validation/project_hook_smoke.py
.venv-kicad/Scripts/python.exe -B -m unittest discover -s validation -p test_project_hook.py -v
cargo test --manifest-path community/Konnect/Cargo.toml -p konnect-core sch_topology --locked
```

## 未覆盖与安全边界

追加桌面验收：用户重启 Codex 并保持同一段线选中后，真实 hook 序号35注入 schema 2 摘要，main 通过当前 MCP 工具序号36回读，选区指纹/快照一致，R1.1/R2.1 网络一致。拓扑、元数据及源快照均未变；main 理解后显式 ACK 至36。新版“自动注入—回读—确认”在此案例通过，不是手动脚本替代。

网络扩展只用于解释，不表示用户选择或授权修改整网。完整 view 尚未分页；本次解决线段选区重复信息，不承诺所有上下文长度问题已解决。纯无引脚网络、总线/层级、多窗口及独立电源对象等仍受既有覆盖边界限制。标签真实画布测试尚未完成，目前为模拟覆盖。选择重复采样不是原子快照，也不提供人机互斥锁。
