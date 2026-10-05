# AMS1117 原始资料阅读记录

- 来源通过 `datasheet_search({})` 发现：document_id `ams1117`，标题 `Advanced Monolithic Systems AMS1117`。随后目录以 `limit: 30` 分两页读取（offset 0、30），共 41 个目录命中，PDF 共 8 页。
- 初步阅读顺序（随正文核对调整）：第 1 页身份/特点/描述/订购与引脚；第 2–3 页额定值和电气特性；第 4–5 页应用提示及热/纹波说明；第 6 页典型曲线；第 7–8 页封装图与尺寸。相关图表将按需要读取 image，图像信息不清时再回看所属 PDF page。
- 已用 `datasheet_read(mode: text)` 读取第 1 页 GENERAL DESCRIPTION 的 `p1b19`、`p1b21`；据正文首次建立 `groups/regulator-overview.json`。随后按命中块读取 FEATURES `p1b3`–`p1b8`、GENERAL DESCRIPTION `p1b20`、PIN CONNECTIONS 标题 `p1b26`，并读取 ORDERING INFORMATION 表 `p1b23` 的 HTML 表格。
- 已用 `datasheet_read(mode: image)` 回看订购表 `p1b23`、8L SOIC 引脚图 `p1b24`、三引脚封装图 `p1b32` 与 TO-252 图 `p1b33`；再对 `p1b32` 读取 `mode: page, page: 1`，核实整页标题、表格、三引脚信号列表和图中视角。表格列明 TO-252、SOT-223、8L SOIC 下各 7 个订购名；工作结温范围每行均为 −40 至 125 °C。页脚给出制造商 `Advanced Monolithic Systems, Inc.`。据此新增 `device.json` 与 `groups/package-pinout.json`。图中 SOT-223 金属片没有电气标注，暂记缺口，不推断其连接。
- 已读取第 2 页 `p2b0` 绝对最大额定值表的文本和图像；第 2 页 `p2b2` 电气特性表文本和图像；第 3 页 `p3b1` 电气特性续表、完整脚注文本和图像。`p2b2` 中成对数值及 `p3b1` 脚注显示粗体值适用于完整工作温度范围。先据绝对最大额定值与热阻表新增 `groups/ratings-and-thermal-limits.json`；继续核对第 3 页续表与脚注后，再新增 `groups/electrical-characteristics.json`，记录型号、测试条件及数值。
- 一次图像读取误带 `max_chars`，接口返回“text pagination applies only to text mode”；移除该参数后 `p2b0`、`p2b2`、`p3b1` 图像均成功读取。未因该次调用错误跳过资料。
- 为查证 `p4b1`–`p4b17` 中搜索命中的正文，读取了 `p4b2`、`p4b4`–`p4b6`、`p4b8`–`p4b9`、`p4b12`、`p4b15`–`p4b17`；用 `mode: image` 实际回看 Protection Diodes 的 Figure 1、可调输出 Figure 2 和负载调节方程图 `p4b10`、`p4b13`、`p4b17`。据读到的稳定性/保护与可调输出/负载感测主题分别新增 `groups/capacitor-stability-protection.json`、`groups/adjustable-output-load-regulation.json`。第 3 页与第 4 页的负载调节测点用语略有差异，已保留为待核实缺口。
- 读取第 5 页 `p5b3`、`p5b5`–`p5b18` 正文及 `p5b7` 表格；实际回看 Figure 3 (`p5b2`)、Table 1 (`p5b7`)，并以 `mode: page, page: 5` 核对整页注释、公式、图和表。将固定输出 Kelvin 感测补入负载调节组，将热耗散公式、铜面积表与板级散热条件回补到热组；按首次读到的纹波电容条件新增 `groups/ripple-rejection-application.json`。
- 第 6 页 `p6b1`–`p6b6` 六张典型性能曲线均以 `mode: image` 实际回看。新建 `groups/typical-performance-curves.json`，记录曲线坐标与图面明示条件；未从无离散表值的曲线上估读保证数值。
- 第 7 页 `p7b1`–`p7b3` 与第 8 页 `p8b1`–`p8b3` 的封装图均以 `mode: image` 回看；再对 `p7b1`、`p8b2` 执行 `mode: page`，确认 TO-252、SOT-223 和 8 Lead SOIC 图题、外形方向与脚注。第 8 页整页图可见单星与双星两条 flash 尺寸限制；`p8b3` 的文本 notes 只返回单星注释，故按 page 图补记双星注释。根据图面新增 `groups/package-mechanical-dimensions.json`。第 1–8 页均未发现修订号或日期，`device.json` 保持 `revision: null`，已完成的覆盖页更新为 1–8。
- 为补全第 1 页 APPLICATIONS 清单，按搜索命中读取 `p1b11`–`p1b17`；相应应用示例及页面 RoHS 声明已回补到 `groups/regulator-overview.json`。FEATURES 的 `p1b6`、`p1b7` 两项调节率也记录为无测试条件的系列级摘要。
- 收尾核对：10 个 JSON 均通过候选 `knowledge.schema.json` 验证；交叉检查确认 21 个变体、9 个唯一 group_id、相关组引用有效，所有证据 source_id 与 1–8 页页码均能对应本次登记来源。
