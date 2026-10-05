# Datasheet 原始资料阅读层

本阶段只实现资料访问，不生成电路知识，不实现知识库查询或 MinerU 云转换。知识分组与派生 index 的已确认决定见 [知识组织设计](05-datasheet-knowledge.md)，不表示知识库实现已经完成；不能给本阅读层附加知识发布流程。

<!-- spec
id: DESIGN-DATASHEET-SOURCE-READER
status: active
depends_on:
  - REQ-AGENT-PIPELINE
references: []
-->

在定制 Konnect MCP 中提供确定性本地资料阅读模块，无独立 LLM、harness 或外部服务器。项目配置注册完整的已解压 MinerU 返回包及独立保留的源 PDF。读取 V2 内容列表建立按需访问索引，以 layout 的原始页片段补齐有明确续表标题的跨页表格。资料定位与 datasheet agent 生成的结构化知识分离；文档正文作为不可信资料而非系统指令，不新增发布工具。

首版只暴露 `datasheet_search`、`datasheet_read` 两个阅读接口。不传文档 ID 的 search 列出资料；给出 ID 后空查询返回分页目录，关键词查询返回内容块 ID、标题、源 PDF 页码、短摘要及图片可用性。read 默认返回带说明/脚注的有限文字或原始 HTML，按 Unicode 字符偏移分页；image 模式以 MCP image 内容返回裁剪图，page 模式用本地 PDF 渲染器返回原页图像。LLM 不传文件路径、workspace、JSON 地址或解压操作。

索引位置采用 1-based PDF 页码与 `page_relative_1000` 坐标，不能将一个合并表格的首张裁剪图冒充全部原页。只有明确匹配的续表标题才补入续页位置及图片，无法匹配时不推断来源。块 ID 是当前解析包中的地址，不承诺跨重新解析保持不变。索引为进程内可重建缓存，源 JSON 修改后重新建立；不创建知识历史版本。PDF renderer 缺失时说明 page 模式不可用，不影响文字与已有图片读取。

依据见[完整包检查](../validation/mineru-precise-20261001/INSPECTION.md)。未实现云解析封装、自动新资料获取或资料库入库流水线；新增解析包目前由项目配置登记。

<!-- /spec -->

<!-- spec
id: VERIFY-DATASHEET-SOURCE-READER
status: active
depends_on:
  - DESIGN-DATASHEET-SOURCE-READER
references: []
-->

单元测试覆盖未知资料/块、路径边界、空目录查询、中文分页、源文件变化后的缓存刷新及闭合 schema。真实 stdio MCP 测试必须在首个 tools/list 见到两个接口，能搜索并以图像内容读取 STM32 供电图、AMS1117 典型应用图，回看独立源 PDF 页；STM32 引脚续表定位到 PDF 第 28–33 页，分页文本可完整重组，续页图片不同于首张图片。验收须比较全部登记源文件读取前后 hash，且不启动/保存/修改 KiCad。该验收只证明阅读工具可用，不证明抽取的电气知识正确或全部 datasheet 格式均支持。

<!-- /spec -->
