# Datasheet agent 与器件知识库

## 原始阅读与结构化知识是两层

| 工具 | 读取什么 |
| --- | --- |
| `datasheet_search` / `datasheet_read` | 当前项目登记的原始解析包、图表与 PDF 页面 |
| `knowledge_search` / `knowledge_read` | 已生成的可复用器件知识 JSON 与派生目录 |

`document_id` 每次调用显式指定原始资料，不存在必须先切换的全局“当前 datasheet”。不同 agent 可读不同文档；block ID 必须与其所属 document ID 搭配。知识库则用查询返回的 `library_key` 与精确 `variant_id`，不是原始资料 ID。

## 处理流程

1. main 先模糊查库、核对厂商/精确型号/封装，按需读组；知识适用且足够时复用，不再派资料研究。
2. 缺失/不适用时明确 first build、supplement 或 local answer 模式，并提供实际已登记来源。缺来源先 [准备与登记](mineru-and-sources.md)。
3. 首次建包先了解原文目录，再按原文顺序分段通读整份已登记资料，维护页/章节进度。当前电路关注点不是阅读上限，没读完就返回 partial。补缺和局部问答可限定范围。
4. 实际读取正文、单位、条件、脚注及 relevant 图表。图片用 `mode:image`，裁剪/跨页有疑问用 `mode:page` 核对原 PDF；不能只读 OCR 和标题。
5. 边读边保存器件身份与一组一个 JSON，遇到新主题新建组，后续内容回补已有组，结束后整理重复/粒度、实际校验并交接。

当前 search 的空查询是标题/图表目录，read 不会自动展开整章。覆盖正文若无法定位，可以按权限分段读已登记的原始 Markdown、V2 列表或 PDF；不能猜连续 block ID 或一次加载巨大全文来冒充通读。详见 [英文阅读指导](../.agents/skills/cicada-schematic/references/datasheet-reading.md)。

## 知识包与 index

```text
bundles/<器件包目录>/
  device.json
  groups/
    <组文件>.json
```

`device.json` 登记厂商、系列/别名、精确型号与封装、来源修订/覆盖和缺口。组包含 facts、requirements、application_notes、pin_mappings 等内容。实际格式为 [knowledge.schema.json](../community/Konnect/crates/konnect-core/src/tools/datasheet/knowledge.schema.json) 的 `0.2-draft`。

不是先猜 index 再填 detail：agent 从实读内容生长知识组，维护标题和摘要，runtime 自动提取目录与适用范围汇总。SQLite `.index.sqlite3` 是可重建派生数据，JSON 才是主体；不要求 publish、审批状态机或历史知识版本管理。

每条知识都必须声明 applicability：同来源共通、指定精确 variants，或范围尚不明确；条件和证据必须保留。source 覆盖范围、条目与身份跨文件校验，防止“系列近似”被当作全体适用。结构匹配仍不证明原文或电气结论正确。

## 查库、入库与来源复用

模糊查询系列/基础型号发现候选，入库使用精确身份。`knowledge_read` 无 group ID 返回完整目录，有 group ID 读 detail；通过 `next_cursor` 分页拼回完整 JSON，再逐条检查条件。

查 `knowledge_search({})` 获取实际 `library_root`。有效包放到其 `bundles/` 中，下次 search/read 自动扫描、校验并刷新索引，无需 publish 或重启。测试用独立库根，不自动搬入正式库。错误 JSON 不用旧缓存伪装成功。

默认库位于当前运行环境的本机应用数据目录，可跨项目复用；`.codex/knowledge.json` 可以配置 `{"root":"项目相对路径或绝对路径"}` 或 `{"enabled":false}`。不能通过工具入参任意改根。桌面/终端宿主可能使用不同路径，以真实返回为准；没有跨设备同步。

共享结构化知识不代表原 PDF/解析包跟着共享。当前项目需要回看原文时，还要配置自己的资料登记。

## 校验与交接

```text
python tooling/datasheet-knowledge/knowledge.py <bundle目录>
```

脚本依赖 `jsonschema`，只读校验并输出 index 预览，失败返回非零。它不检查每页地址存在、不验证读完或电气正确。回传实际目录、group ID/摘要、覆盖范围、图表核对、真实校验和缺口；main 读真实文件后关闭任务，不靠聊天摘要保存产物。

操作指导：[datasheet-agent.md](../.agents/skills/cicada-schematic/references/datasheet-agent.md)、[知识格式](../.agents/skills/cicada-schematic/references/knowledge-format.md)。
