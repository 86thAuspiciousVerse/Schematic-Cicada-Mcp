# Datasheet 知识候选格式调整验证

日期：2026-10-01。用户批准调整适用范围表达，并暂不再派发 datasheet agent 做抽取模拟。本轮没有阅读或重新提取原 PDF，也未打开/修改 KiCad。

## 实现范围

- 新候选格式：`tooling/datasheet-knowledge/knowledge.schema.json`，格式标识 `0.2-draft`。旧实验目录及 `0.1-test` schema 不修改、不自动迁移。
- 只读工具：`tooling/datasheet-knowledge/knowledge.py`。读取器件身份和组文件，验证结构/引用，只有有效包才返回确定性 index 预览。CLI 仅标准输出，不写知识、原文或数据库。
- 三种条目适用性：document 绑定来源覆盖、variants 引用精确型号、unspecified 保留非空白说明。指定型号与型号身份证据须来自覆盖它的来源；引脚映射还检查型号登记的封装。
- 移除组手工范围上限及条目隐式继承。index 汇总指定型号、共通来源、未明确标记与说明，复制组摘要与定位，不生成知识或把候选组判为整组适用。
- 更新现有 skill 的角色参考和 spec 中的分组、适用性、交接/知识库提案及验收边界；未增加独立 skill、publish、审批或历史版本管理。

生产知识库、SQLite 索引、模糊查询/拉取 MCP 仍未实现。本轮的精确范围匹配函数不是完整知识库搜索工具；它只能判断已声明元信息，不能证明电气适用性或原文支持结论。

## 确定性验证

当前命令环境使用项目本地 `tooling/skill-validation-deps` 作为 PYTHONPATH，没有修改全局配置。

```text
python -X utf8 tooling/datasheet-knowledge/test_knowledge.py
python -X utf8 validation/datasheet-extraction-ams1117-20261001/test_checks.py
python -X utf8 C:/Users/深蓝/.codex/skills/.system/skill-creator/scripts/quick_validate.py .agents/skills/cicada-schematic
```

新格式 20 项测试通过；旧实验检查器 5 项回归通过；skill 检查返回 Skill is valid。

覆盖：单来源共通不跨另一来源的型号；指定型号精确匹配；未知范围不伪装明确适用；混合组条目独立；不存在范围继承；未知 ID/自然语言 ID/来源错误拒绝；来源覆盖与型号身份/条目一致；空白说明拒绝；器件/组文件角色、重复 ID 和断链拒绝；requirements 必填 strength；引脚封装与来源范围及重复引脚拒绝；摘要原样复制、组改名稳定 ID、内容更新后的 index 重建；无效包不得派生 index；旧格式不得静默迁移；CLI 只读并以非零报告无效 JSON。

对旧真实 AMS1117 产物运行新 CLI：返回失败状态，明确旧格式与当前字段不匹配，没有 index_preview。这是有意拒绝自动迁移，不是对旧电气知识重新验收。与旧 `review/STRUCTURE.json` 的 10 个 JSON SHA-256 比较，原始抽取产物变更数为 0。旧产物已有的 7 处跨文件错误仍保留。

结构测试仅使用明确标记的合成对象，不把合成内容当作 datasheet 知识。当前校验没有加载来源 PDF 或 MinerU 原包，故不验证实际页数、block 地址及引用内容；这些仍由阅读层和内容评审完成。

## 独立审阅

独立只读 code-reviewer 审查新 schema、实现、测试及格式指导，不承担 datasheet agent，不写文件或执行抽取。初审发现来源覆盖交叉校验与空白说明两项问题；main 补充实现、改正对应合成夹具并新增反例后，20 项通过。复审返回无新发现，审阅 agent 已关闭。审阅者未复核 spec 文档；spec 依赖判断与复核登记由 main 完成。

## Spec Align

调整前快照：`480b08452864717dd126710fa04bb8a6de3f15deb739ad9477cc17655951cb4a`。

调整后快照：`d3444d86bbf6e6951d2e80a8b7cdb21c92cce297a9d27a0295c20f67204f7e61`。

变更的 6 个条目中，分组/适用性/交接三个 active 条目在阅读当前依赖后登记批量复核；知识库提案和两个验收提案仍是 proposed，没有被自动采纳或宣称完成。批量复核回执 batch_id `4d91d7eaaa794ac79004ada541e9f22c`，返回 structure valid、0 findings、0 unresolved。

仍未执行新格式的真实 agent 抽取、大 datasheet 验证或跨项目知识库复用验收。按用户选择，本轮不以又一次 LLM 模拟作为完成前提。
