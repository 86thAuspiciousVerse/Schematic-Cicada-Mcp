# 多代理协作与数据处理：核心能力来源

> 更新：2026-09-18 新增（`docs/agent-pipeline/`）
> 面向读者：需要了解"这套系统凭什么能画原理图"的技术读者（导师/合作方/新成员）
> 配套材料：`examples/stm32-minimal-system/` 下是**真实运行产出**的中间产物（未改写）

本文回答一个问题：**系统的核心能力从哪里来。** 答案不是"某个模型很强"，而是四件事的组合：

1. **职责分离**——把"想清楚画什么"和"动手画"拆成不同角色；
2. **工具面收敛**——每个角色只拿到完成它那件事所需的最少工具，越权在调用时被拒绝；
3. **可续会话**——角色是"长驻工作者"，返修靠续话而不是重派，因此记得自己为什么这么画；
4. **落盘 + 可审计**——每一步的中间产物都是结构化文件，可追溯"这个引脚/这个参数是哪来的"。

---

## 1. 协作拓扑

```
              ┌──────────────────────────────────────────────┐
   用户 ⇄ ────►│ main（对话与编排）                            │
              └───────┬───────────────────────┬──────────────┘
                      │ 派发（一次）           │ 派发（每份手册一个，可并行）
                      ▼                       ▼
        ┌───────────────────────┐   ┌───────────────────────────┐
        │ knowledge agent       │   │ datasheet agent ×N        │
        │ 需求 → 设计规格        │   │ 一份手册 → 三件套          │
        │ 产出 design_intent    │   │ index / detail / shape    │
        └───────────┬───────────┘   └─────────────┬─────────────┘
                    │                             │ 审计后入共享库（编排者代发）
                    └──────────────┬──────────────┘
                                   ▼
                     ┌──────────────────────────────┐
                     │ producer（唯一落笔权）         │
                     │ 读规格 + 工作区资料 → 画图/改图 │
                     │ 8 个写工具 → 图纸变更 + 台账    │
                     └──────────────┬───────────────┘
                                    ▼
                     画布实时呈现 → 人确认/微调 → 导出标准 KiCad 文件
```

角色之间**不直接对话**：它们的接口是**工作区里的文件**（设计规格、数据手册三件套、图纸、变更台账）——这是"阶段间共享内存"的设计，也让每一步都可单独审查。

---

## 2. 四个角色

### 2.1 main —— 对话与编排

- **输入**：用户意图（自然语言，可能有未决点）；
- **产出**：澄清结论、对设计规格的确认、编排动作（派发/收齐/抽查）、对用户的汇报；
- **不做**：不直接落笔（图纸只由 producer 改）；不替用户拍板重大选型（可以给默认值建议但会列出假设）；
- **能力来源**：它是唯一同时面对"人"和"其他角色"的位置，因此它的价值在**编排与收敛**——决定先做什么、缺什么、什么时候抽查、什么时候让谁返修。

### 2.2 knowledge agent —— 把需求变成设计规格

- **输入**：题目 + 澄清结论 + 未决问题；
- **产出**：`.cicada/design_intent.json`（**知识图景**）——结构化设计规格：
  - `requirement_decomposition`（显式要求 / 推断要求 / 未决问题）
  - `functional_blocks[]`（功能块，每块的 `parameters[]` 都是四元组 `{name, value, binding_strength, source_kind}`）
  - `selected_parts`（需要**具体型号**的器件；通用无源件**不进**这里，它们的取值写在功能块参数里）
  - `datasheet_requests[]`（需要查手册的器件：精确型号 + 封装 + 为什么要查）
  - `evidence[]`（每条主张都带来源：网页/厂商资料/应用笔记，**不允许**"凭记忆"当证据）
- **角色模板要点**（摘自其 persona，landscape contract v0.4）：
  > 结构化参数，四元组缺一不可，裸字符串值会被拒；
  > 通用无源件不进 `selected_parts`（去耦电容、上下拉电阻、晶振负载电容、LED 限流电阻都属于功能块参数）；
  > 交付一份 `schema_version: "0.4"` 的完整图景；
- **生命周期**：渐进式——可以"续话继续深挖/修订"，**不重派**（重派会丢掉它已经建立的判断）。

### 2.3 datasheet agent —— 一份手册变成一个器件的可用资料

- **输入**：**精确型号** + 封装 + 文档（由手册抽取管线产出的正文）；
- **产出**：`<workspace>/datasheet/<part_number>/` 下的**三件套**：
  - `index.json`——器件知识的**索引与功能分组**：`schema_version`、`part_number`、`audited`、`groups[]`（每组含 `group_id/title/category/brief/description`、`location{line_start,line_end,search_signature}`、该组承接的 `pins[]`、`source_claims[]`）；
  - `detail/<group_id>.json`——**按需展开的细节**（某功能组的引脚功能、别名、注意事项、来源标注）；
  - `shape.json`——**形状块**：`{name, refPrefix, description, pins:[{number, name, electrical, side}]}`，即"这颗芯片有哪些脚、叫什么、什么电气类型、画在符号的哪一侧"；
- **角色模板要点**（摘自其 persona）：
  > 只负责**恰好一个型号**、只写这三种产物；
  > **从不触碰共享资料库**——发布由编排者代做；
- **不可做**：不能画图、不能联网当"二次研究"（它的职责是把**给定文档**变成结构化事实）。

### 2.4 producer —— 唯一有落笔权的人

- **输入**：确认过的设计规格 + 工作区里的资料（数据手册三件套）+ **它自己的构建史**；
- **产出**：图纸变更（经 8 个写工具落到原理图文件）+ 变更台账；
- **能做**（8 个写工具 + 2 个只读资料工具）：
  `place_symbol`、`connect_pins`、`place_label`、`place_power_symbol`、`place_no_connect`、`disconnect`、`set_property`、`remove_component`；`datasheet_workspace_list`、`datasheet_workspace_read_group`；
- **不能做**（工具面在其行上被显式收敛）：
  查库/发布（`datasheet_library_*`）、跑手册抽取（`mineru_extract`）、派发其它代理（`spawn_*`）、**直接写文件**（没有 `write/edit`）——它的所有改动都必须经过绘图工具，因此每一笔都可被语义检查；
- **角色模板要点**（摘自其 persona）：
  > 只用这八个写工具把确认过的意图翻译成图纸变更；资料只读；
- **唯一性**：同一工作区任何时刻只有**一个** producer；返修一律"续话"，不重派——这样它保留"为什么这么摆/这么连"的上下文。

---

## 3. 为什么必须是多代理

| 理由 | 说明 |
|---|---|
| **专业分工** | 调研、抽取、落笔需要的"注意力"完全不同；混在一个上下文里会互相污染（调研的噪声挤掉落笔所需的引脚细节） |
| **权限收敛（安全）** | 会联网、能改共享库的角色，不应该同时握着"改图纸"的手；反之落笔者不需要联网。收敛后，**越权在调用时被拒绝**，而不是靠提示词自律 |
| **可并行 + 可返修** | 资料抽取天然可并行（见 §5）；落笔天然要串行且要记住历史（见 §2.4） |

---

## 4. 数据手册库：上传与拉取

**库的两种范围**

- **共享库（全局）**：跨项目复用的器件知识库，只增不改，删除只进回收站；
- **工作区副本**：每个项目只把**自己需要**的器件拉进工作区，落成 `datasheet/<part>/`，producer 只读工作区。

**拉取（编排者的两个动作）**

1. `datasheet_library_check`：按型号查库，回报**三件套各有无**——命中即复用，**不重跑手册抽取**；
2. `datasheet_library_copy`：把命中的 `index/detail/shape` 一起复制进工作区；库里**缺形状块**时明确返回"资料可复用，但形状块仍需补"。

**上传（谁写、谁发布）**

- datasheet agent **只写工作区**；
- **由编排者发布**（`datasheet_library_publish`）→ 发布前过审计：
  锚点必须落在文档的真实行范围内、每条事实必须能在摘录里找到、描述字段有最小长度、形状块必须以**型号**命名——
  审计不通过就不入库，因此共享库里的每一条都能回溯到手册原文。

---

## 5. 并行为什么可行（以及边界）

**可行**

- **一份手册一个 agent**：任务粒度天然独立；
- **按型号隔离目录**：`datasheet/<part_number>/`，互不覆盖；
- **无共享可写状态**：agent 之间不通信、不抢锁，唯一的共享写入是"发布入库"，由编排者串行执行（审计也是串行的）；
- **失败可局部化**：某一份手册失败，不影响其它器件，编排者可以只重派那一个。

**边界（有意保留的约束）**

- **禁止"孙代理"**：子代理不能再派子代理（深度上限 1，调用时硬拒）——避免"代理树"失控、成本不可预期；
- **并行度由编排者掌握**：并发多少份由 main 决定，而不是由子代理自行扩张；
- **落笔严格串行**：producer 唯一，且是"续话返修"模型；
- **写入共享库串行**：避免并发发布互相覆盖。

---

## 6. 人机协作机制

系统把"人和 AI 同时改同一张图"这件事，拆成四个明确机制：

| 机制 | 行为 | 为什么这么设计 |
|---|---|---|
| **会话级互斥锁** | 三态：空闲 / **AI 编辑中**（画布只读，手势被拒）/ **人编辑中**（AI 的写工具被拒并提示"编辑器正在编辑"）；状态实时广播到画布（遮罩、按钮禁用） | 让"AI 回合进行中的人为误操作"不可能发生——否则 AI 的推理会被突然多出来的元件带偏；反过来也不允许 AI 覆盖人正在做的编辑 |
| **撤销边界** | 人类操作进撤销栈；**AI 的写入不进**，且一次 AI 写入 = 此前的历史固化 | 人只能撤销自己的操作；想改 AI 的画就再用对话让它改。避免"撤销把 AI 的整段工作一起吃掉"这种不可预期的状态 |
| **人类编辑可感知** | 画布上的增删改被记录，并在下一轮对话里作为"检测到手工修改"提示给 AI | AI 不会基于过期认知继续画；它会先复核再动手 |
| **选中即上下文** | 画布选中的元件可一键"加入对话" | 让人用"指"代替"描述"（"这个元件选型合适吗"），把注意力精确落到对象上 |

四条机制合起来的效果：**人机同权、互不覆盖、各自可撤销、且 AI 始终知道图被谁改过。**

---

## 附录 A：中间产物示例（STM32 最小系统，真实运行产出）

完整文件在 `examples/stm32-minimal-system/`（原样拷贝，未改写）。

### A1 knowledge 产出：`design_intent.json`

- `schema_version: "0.4"`、`request_id`、`user_request_summary`；
- `requirement_decomposition`：显式 / 推断 / 未决；
- `functional_blocks`：**9 个功能块**（电源链、MCU 核心、复位、时钟、调试口、去耦、指示…），每块参数为四元组。样例（截断）：

```json
{
  "id": "FB-01",
  "type": "power_regulator_chain",
  "purpose": "Regulate USB 5V down to a clean +3V3 rail using a fixed 3.3V low-dropout linear regulator (AMS1117-3.3) to power the entire MCU system.",
  ...
}
```

- `selected_parts.parts`：需要具体型号的器件（通用无源件不在其中）；
- `datasheet_requests`：**2 条**，样例：

```json
{
  "part_ref": "part_stm32f103",
  "part_number": "STM32F103C8T6",
  "package": "LQFP48",
  "reason": "Pin-level facts (power pin count, NRST/BOOT0/OSC_IN/OSC_OUT/VDD/VDDA locations and electrical characteristics) ..."
}
```

- `evidence`：**6 条**，每条形如 `{id, source_kind, source_ref, claim, confidence}`，例如 AMS1117 典型应用的输入电容取值，来源是一个公开应用笔记页面——**参数有出处**是这一层的硬要求。

### A2 datasheet 产出：三件套

**`index.json`（索引与功能分组）**

- `schema_version: "3"`、`part_number: "STM32F103C8T6"`、`audited` 标记、`modified_at`；
- `groups`：**10 个功能组**——`overview`（器件概述）、`power`（电源）、`clock`（外部主时钟 HSE）、`rtc_backup`、`reset_boot`、`debug_swd_jtag`、`usb_can`、`analog_adc` …；
- 每个组的字段：`group_id / title / category / brief / description / location / pins / source_claims`。`description` 是给编排者与绘图代理读的"这一组讲什么、承接了哪些事实"，`location` 指回手册行范围（例如"来自文档 §2 Description（full.md 318-326）"），`source_claims` 是这一组引用的证据编号。

**`detail/<group_id>.json`（按需展开的细节，以 `clock` 组为例，全文）**

```json
{
 "part_number": "STM32F103C8T6",
 "group_id": "clock",
 "title": "外部主时钟 (HSE 晶振)",
 "pins": [
  {"physical_number": "5", "canonical_name": "OSC_IN", "electrical": "input", "aliases": ["PD0"], "source_claim_ids": ["cl1"]},
  {"physical_number": "6", "canonical_name": "OSC_OUT", "electrical": "output", "aliases": ["PD1"], "source_claim_ids": ["cl1"]}
 ],
 "notes": [
  "OSC_IN/OSC_OUT 复位后为振荡器脚；PD0/PD1 功能可软件重映射到这两脚（footnote 7，line 664）。",
  "HSE 晶振 4–16 MHz（典型 8 MHz）；负载电容 CL1/CL2 5–25 pF 尽量贴近引脚（line 946/956）。",
  "复位后系统时钟默认选内部 8 MHz RC（HSI）；USB 使用需 HSE+PLL 提供 48 MHz（见 usb_can 组）。"
 ],
 "source_claim_ids": ["cl1", ...]
}
```

注意三个特征：**引脚用物理脚号 + 规范名 + 别名**（同名/复用脚不会混淆）、**每条注意事项都带行号**、**可追溯到证据编号**。

**`shape.json`（形状块 = 生成符号的输入）**

```json
{"name": "STM32F103C8T6", "refPrefix": "U", "description": "...",
 "pins": [{"number": "1", "name": "VBAT", "electrical": "power_in", "side": "left"}, ... 共 48 脚]}
```

它只描述"有哪些脚、叫什么、什么电气类型、画在哪一侧"；**几何由确定性生成器产出**（同一个形状块每次生成的符号完全一致），因此模型不需要"画得像"，只需要把事实填对。

---

## 附录 B：角色工具面一览

| 角色 | 能做 | 明确不能做 |
|---|---|---|
| **main** | 对话、澄清、编排（派发/收齐/抽查）、发布资料入库、导出 | 不直接改图纸 |
| **knowledge** | 联网检索与阅读、写 `design_intent.json` | 不画图；不进共享库；不抽手册正文 |
| **datasheet** | 读文档、写本型号三件套（`index/detail/shape`） | 不画图；**不碰共享库**（由编排者发布）；不派代理 |
| **producer** | 8 个写工具改图纸 + 只读工作区资料 | 不查库/不发布；不跑抽取；不派代理；**无文件写权限** |
| 所有子代理 | 在各自职责内工作 | **不能派"孙代理"**（深度上限 1，调用时硬拒） |
