# Cicada 项目级同步 hook

仅本项目 `.codex/hooks.json` 注册 `UserPromptSubmit`。不安装全局 hook，不改用户信任配置，不常驻轮询，不自动启动对话。运行时只读取原理图；MCP 会在绑定工作区写候选派生数据，不推进已确认基线。

## 当前目标与开关

`.codex/cicada-sync.json` 的 `enabled` 控制本功能。设为 `false` 后下一次调用直接无输出退出；不关闭其他 hooks/MCP。项目 MCP 的 `enabled=false` 也会使桥接停用。真正卸载入口可在用户审核后移除本项目 hooks.json 中这个 handler，别删除其他功能的 hooks。

目标策略现为 `active_bound_editor`，source 仍为 `live`。桥接只在 Windows 上检测到**恰好一个** `eeschema.exe`、其启动参数明确给出本项目内唯一 `.kicad_sch` 时，沿文件父目录向上只读查找已有 `.konnect/cicada/sync.sqlite3` 绑定，并由 MCP 实时回读再次核对文档路径和 UUID。它不扫描目录猜图、不创建/修改绑定、不选择最近一次图。切换唯一编辑器时，下轮自动采用对应已有 design_id/workspace；不同设计在同一 session 中使用各自的基线。新图必须先显式绑定。多编辑器、没有文件参数、无绑定或不匹配时拒绝自动同步并提示确认目标；KiCad IPC 不提供可靠前台窗口标记，因此不能把多个窗口中“最后操作的那个”当作已识别。当前同一设计/session 不支持换源模式重建，简单把 live 改为 file 不能迁移基线。

本版自动 hook **仅支持 live**：配置为 file 会在启动 MCP 前拒绝并提示未知，不运行导出。文件模式需要另做 Windows 后代进程生命周期管理后再开放；现有 MCP 的显式 file 读取工具未删除或修改。桥接遵守项目 MCP 的 enabled_tools 白名单及 disabled_tools 黑名单，context 工具被排除时静默停用，不提示 agent 绕过策略。

桥接使用项目虚拟环境和项目 MCP 配置中指向的 `tooling/konnect-build-v<数字>/debug/konnect.exe`；只允许此受限项目内构建路径，搬动整个工程后需更新 hooks.json 和 MCP 的绝对路径。MCP 命令、配置路径及 cwd 都会校验，不自动执行任意替代 shell 命令。

## 数据流与 main 的责任

1. 宿主提交事件，包含 cwd、session_id；桥接不读取 transcript，不记录或转发用户 prompt。事件本身不携带活动 KiCad 文件身份。
2. 确认 cwd 在本项目内、功能启用和唯一编辑器目标，读取已有绑定后启动短生命周期 MCP 子进程。复用现有配置，通过 SQLite 共享候选/基线，不接管 Codex 现有 stdio。
3. 只调用 get_schematic_context，发出固定格式短摘要，包含回读参数、采集序号、拓扑/属性变化、选择和注解变化/复核/休眠/选区关联数量。回读指令放在摘要前；总内容按 UTF-8 计不超过 1100 字节，长选区先去掉 UUID 清单，再去掉重复身份/指纹，仍超限则返回固定状态未知提示。图纸文字、注解正文、完整 view、错误原文和 delivery token 不进入注入内容。
4. main 在涉及原理图时，按提示参数重新调用 get_schematic_context，理解 view/selection/annotations 后，才确认**这次回读**的 delivery_id。hook 本身永远不确认。无关开发/聊天不必被迫执行电路工作流。

5. `selection` 是当前实时选区，不写入拓扑 view、持久基线或台账。schema 2 摘要附计数、指纹、最多4个直接器件 ID 和4个涉及网络 ID，不逐段注入导线 UUID；兼容旧 schema 的8对象摘要。选中一段导线可投射到完整电气网络，但仅供解释，不扩大编辑授权。MCP 默认同样省略原始对象明细，精确操作前用 `include_selection_objects=true` 回读。空选区清除当前指代，unknown/unavailable 不等于空；回读指纹/快照不同则说明变化并确认指代。没有台账时区分功能推断与真实历史理由。

没有收到 hook 不代表没有变化。相关任务仍须显式读 MCP；不要基于旧截图或上一轮 view 写图。项目 skill 已提供 main 编排和主动回读指导，但它不是强制拦截器。

## 故障与边界

Windows 编辑器发现最多等待 2 秒，MCP 总等待预算 6 秒，清理自有子进程额外最多 2 秒，宿主超时 12 秒。宿主级超时/无法启动脚本不保证能产生同步提示，但不得被当成同步成功。脚本可处理的异常退出码为 0，并提供固定“状态未知”提示；不阻断正常请求、不认定编辑器已关闭、不自动切文件模式、不自动重绑。

采集的是状态差异而非完整操作历史，不能断言操作者。导线及本地/全局标签按同源 KiCad 网表成员映射引脚网络，不靠形状或网络名称猜测；无引脚网络/歧义成员不强行映射。选中未支持的字段、引脚或图形可能使整个选区返回 unknown；不复用旧选区。MCP 完整拓扑 view 尚未分页，设计依据已有独立轻量投射索引和按需正文。hook 不提供自动文件模式切换、编辑器锁或完整插件打包。每次成功采集保留候选交付，暂未做历史清理；关闭同步不会删除记录，包括不可从原图重建的注解内容。

## 宿主验收

遵循 [官方 hooks 文档](https://learn.chatgpt.com/docs/hooks)：项目配置层和 hook 定义需要用户审核/信任。不要更改信任存储或使用绕过信任的参数。CLI 可在本项目运行后通过 `/hooks` 查看/审核；桌面端具体审核入口与这一会话的加载结果仍需实测，CLI 的成功不证明桌面端已触发。

原始拓扑 hook 已在用户审核后实际收到 R3 下端断线摘要并回读确认，见 validation/HOOK-RESULTS.md。原生 selection 已验证 R1+R2/六段线混选、清空及仅线形改变。语义压缩版已通过实际单线段的新 MCP 子进程和手动桥接测试；随后重连的真实桌面事件序号35和main回读36一致，显式确认至36，见 validation/SEMANTIC-SELECTION-RESULTS.md。以后每次重编译，运行中的 Codex MCP 仍可能是旧进程，而 hook 的新子进程已加载新版，故重连前不能假装两者能力一致。若宿主再次提示审核，请用户自行审核，不改信任存储。

单元测试：`.venv-kicad/Scripts/python.exe -B -m unittest discover -s validation -p test_project_hook.py -v`

真实只读桥接测试：`.venv-kicad/Scripts/python.exe -B validation/project_hook_smoke.py`，要求现有绑定及 CODEX_THREAD_ID；只添加候选，检查已确认基线和保存原图未改变。
