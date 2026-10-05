# AMS1117 datasheet agent 单次抽取实验

本目录是测试，不是知识库。schema 为 0.1-test 候选，按真实抽取与评审再调整；不得声称已经定稿或正式入库。

## 任务与输出

指定 GPT-6 Luna、max 思考强度，在无父会话全文的独立上下文中，按照项目阅读/增量分组指导处理登记资料 `ams1117`。不提供预设组名或数量，不预先写知识 index。

输出限制为本目录 `output/device.json`、`output/groups/*.json`、`output/READING-LOG.md`。使用 apply_patch；不得修改 schema、项目配置、共享库、原始资料或其他项目文件。用户在本次实验中特别授权子 agent 生成这些测试文件。

知识 JSON 遵守同目录 `knowledge.schema.json`。这是完整器件资料抽取尝试，不是指定某一种固定应用的设计；仅记录原文实际支持的具体型号/封装和变体。`packages` 为空表示未知，并在 gaps 说明。图中视角记录在 pin_mappings.view。正文条目的 applies_to 省略时继承所属组；指定时必须是组范围的子集。来源 pages 是 1-based PDF 页，不是印刷页号。

数值必须保留原文条件，区分绝对最大值、推荐工作条件与电气特性；不能自行算出的值伪装成原文参数。非数值事实不强行填 quantity。requirements 记录 strength；拿不准则作为缺口，不提升示例为必须。源文档没有明确 revision 时填写 null，不猜测。

## 阅读与过程证据

先完整阅读 `.agents/skills/cicada-schematic/references/datasheet-reading.md`；通过 MCP `datasheet_search` 与 `datasheet_read` 发现目录、获取正文，相关图表用 image/page 实际回看。工具不可用时报告，不以旧抽取产物代替本次阅读。允许在确认当前接口不能覆盖正文时，按指导回退到登记原始资料，必须在日志区分 MCP 与回退访问。

READING-LOG 简记实际调用/块/页和创建或回补组的顺序，不记录内部推理、不声称未发生的增量步骤。首次见到主题即可写组草稿，后续补充；记录实际图像回看与未解决缺口。不要先读全部再捏造“边读边写”的过程。

## 主 agent 评审

主 agent 独立执行 schema、跨文件身份/引用及来源页验证，对照原文检查关键知识、引脚/图表、变体适用性与缺口。由主 agent 确定性派生 index 预览，子 agent 不手写 index。不修改初次抽取文件来隐藏问题；必要修订另存目录或在报告指出。没有生产入库或查询实现。
