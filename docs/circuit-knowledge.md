# Knowledge agent：电路方案研究

## 职责与产物

研究“这次电路应如何设计”：功能关系、候选选型、采用条件、依据和需要继续核对的问题。每个任务维护一个 `knowledge_map.json`，在获授权的工作区目录增量保存；测试写独立测试目录。它不入器件共享库，不生成实际引脚网表，不操作原理图。

实际字段以 [schema](../tooling/circuit-knowledge/knowledge-map.schema.json) 为准，详见 [字段说明](../tooling/circuit-knowledge/README.md)。

| 字段 | 作用 |
| --- | --- |
| `requirements` | 用户要求/偏好，以及标明身份的建议和假设 |
| `blocks` | 功能问题、纳入状态、抽象接口与设计约束 |
| `relations` | 抽象接口的预期供电、反馈、控制等关系，不是导线 |
| `parts` | 需要明确选型的器件角色与候选，不强制完整 BOM |
| `research_needs` | 需要器件知识确认的具体问题与影响范围 |
| `sources` | 实际读过、预览、用户输入、经验或推断的定位 |
| `gaps` | 尚缺什么、影响哪个决定/保证及可继续部分 |

不要加入真实位号、引脚号、net ID、UUID、坐标或工具操作；也不能在文本里藏一份完整引脚网表。未知厂商/精确型号/封装使用 `null`，系列名不是精确选型。参考设计的建议不能升级为用户硬要求。备选方案要表达采用条件，不能同时执行互斥关系。

## 渐进搜索

先明确问题：陌生方案先找原厂参考设计/应用说明，已知方案或局部问题直接定向搜索。读有价值的正文后补功能、约束、候选和缺口，再按缺口深入。搜索预览或一个 URL 不等于读过正文。

当结果足以让 main 推进，或者继续搜索不再缩小关键缺口/明确预算耗尽，就交接。没有固定搜索轮数，也不要求此角色穷尽所有器件参数。身份、资料与方案选择缺口交 main 协调；不自行派 datasheet agent。

## 拆分哲学

按可独立推理的设计问题组织，保持“为什么需要—如何实现—在哪些条件下成立”的局部因果链。强耦合的约束放一起，能通过稳定接口独立变化的内容可拆开，共用事实用引用。

不按每个器件/章节机械拆，也不按组数或字数裁切。太细会反复拼上下文，太粗会带入大量无关知识。knowledge 的 blocks 与 datasheet 的 groups 不要求一一对应；通过问题、条件和来源对接，不规定固定电路目录。详见 [共享拆分原则](../.agents/skills/cicada-schematic/references/knowledge-grouping.md)。

## 校验与交接

安装 `jsonschema` 的环境中执行：

```text
python tooling/circuit-knowledge/validate.py <knowledge_map.json>
```

检查结构、ID 和引用，输出 `valid/errors/warnings/counts`，不证明资料真实性、电气正确性或研究完整度。条件警告须阅读判断，不能改纳入状态来消除警告。

回传实际路径、任务范围内 complete/partial/blocked、真实校验结果、主要决定/依据、实读与仅预览范围及剩余缺口。main 读文件后采用方案、查器件库；图景不是绘图指令。执行角色指导见 [knowledge-agent.md](../.agents/skills/cicada-schematic/references/knowledge-agent.md)。
