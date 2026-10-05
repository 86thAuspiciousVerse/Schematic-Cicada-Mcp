# MinerU 精准解析与资料登记

当前包含一个通用 **URL-only 辅助脚本**，不是转换 MCP 工具，也没有自动登记、自动生成器件知识的功能。原始阅读工具只消费已经下载并登记的资料包。

## 环境与凭据

Python 3.11+，安装 `requests`：

```text
python -m pip install requests
```

需要用户自己的 **MinerU 精准解析（精确解析）API token**，通过 `MINERU_API_TOKEN` 环境变量，或每次 submit/poll 的 `--token-file` 指定仅含 token 的本地文件。不要把真实值写入代码、文档、命令参数或截图。脚本不会自动读取本项目旧 token 文件，也不把 bearer header 写入结果或发送给 ZIP 下载地址。

建议 token 文件与任务包放在忽略的 `local-data/` 中；自定义文件位置必须额外检查 Git 忽略。`--token-file` 指的是文件路径，不是 token 字符串。项目不提供共享凭据。

## 提交、查询、下载

假定环境变量已在本机安全配置：

```powershell
python tooling/mineru/convert.py submit --url "https://example.com/datasheet.pdf" --out local-data/mineru/my-device
python tooling/mineru/convert.py poll --out local-data/mineru/my-device
# state 为 done 后
python tooling/mineru/convert.py fetch --out local-data/mineru/my-device
```

[`convert.py`](../tooling/mineru/convert.py) 使用 `/api/v4/extract/task` 单文件 URL 接口。默认 `--model vlm --language en`，开启表格/公式；可选 `pipeline`。脚本不接收本地文件输入，不使用轻量解析结果作为等价替代。服务要能访问 URL，需确认资料允许第三方处理；并非本机能打开该 URL 就保证服务可访问。

submit 要求新目录，避免重复提交/消费额度；poll 只查一次，未完成稍后再查。网络失败时不要直接换目录重提，先检查本地任务与服务端结果。没有循环轮询或自动重提，也不自动修复未确认的提交。

fetch 保留 ZIP 并创建新的 `extracted-*` 内容目录，`zip-inventory.json` 记录实际目录名。脚本设置下载 1 GiB、解压总量 4 GiB、最多 20,000 条目的本地上限，并验证 CRC、路径穿越和符号链接；这些不是服务 API 额度。服务限制以其当前规定为准。

旧 [`validation/mineru_precise_probe.py`](../validation/mineru_precise_probe.py) 现在只转发到通用入口，不再使用写死型号/URL 的旧实验命令。新入口通过离线测试，不代表已重新提交所有模型的真实云任务。

## 保留来源 PDF

当前 fetch 下载**解析包**，不另行下载原 PDF。要使用 `datasheet_read(mode:"page")`，还需在项目内保留此次解析的原始 PDF。如果包内有原 PDF，可以核对身份/页数/修订后使用；否则从同一来源单独保存，不能替换为近似型号或另一修订的文档。URL 提交不等于源 PDF 已在本地。

包目录需要恰好一个 `*_content_list_v2.json` 和 `layout.json`，并保留引用的图片等资产；只有 `full.md` 不足以供现有访问层读取。reader 检查 V2 与 layout 的页数一致。

## 登记 `.codex/datasheets.json`

这是文件配置，不是 MCP register 工具。用户或获授权的 main 可以编辑；agent 的登记指导在 [source-preparation.md](../.agents/skills/cicada-schematic/references/source-preparation.md)。保留原有条目，在 `documents` 数组添加来源：

```json
{
  "documents": [
    {
      "id": "my-device-datasheet-rev1",
      "title": "Manufacturer / device family / document revision",
      "package_dir": "local-data/mineru/my-device/extracted-actual-name",
      "source_pdf": "local-data/mineru/my-device/source.pdf"
    }
  ],
  "pdf_renderer": "pdftoppm"
}
```

这是格式示例，不能直接用其中占位目录宣称成功：

- 配置字段叫 **`id`**，调用工具时叫 `document_id`。ID 非空且唯一，建议区分来源/修订；不是器件的精确 variant ID。
- `title` 要来自真实资料身份。两条资料即使覆盖同一 IC，也可以有不同文档 ID。
- `package_dir` 是实际解压内容目录，按 `zip-inventory.json` 填写，不是 ZIP、任务上层目录或某个 Markdown 文件。
- `source_pdf` 是实际 PDF 文件。`package_dir` / `source_pdf` 均必须相对**项目根目录**，不能写绝对路径、`..` 或解析到项目外的链接。
- 不覆盖已有 `documents` / 渲染器配置；本机配置已忽略，迁移机器后需要重新配置。
- PDF 页面模式需要 Poppler `pdftoppm`，或者在 `pdf_renderer` 指定已安装的兼容渲染器；正文/图片模式不使用该渲染步骤。

## 登记后验证

1. `datasheet_search({})` 确认来源列出；配置每次调用重新读取，不必重启 MCP。
2. `datasheet_search({document_id:"实际ID", limit:30})` 分页读目录；可加 query 定位正文。
3. 使用返回的实际 block ID 读代表性正文与图表；同一 block 的 `mode:image` 看裁剪图。
4. 对有 locations 的 relevant 块用 `mode:page` 检查原页，必要时指定属于该块的续页。

列表成功只证明条目已登记，不证明整个包可读、PDF 来源一致或解析完整。登记也不是知识入库：下一步是 agent 阅读并生成结构化包，见 [Datasheet 流程](datasheet-knowledge.md)。

## 发布检查

`local-data/`、本机 token 文件、签名下载记录、原始下载包和本机配置不提交。忽略规则不会撤销已被跟踪的秘密，首次提交前仍需检查暂存内容与嵌套仓库。说明文档和程序只引用凭据变量/文件路径，不包含实际值。不要为了文档示例重新消耗 API 额度。
