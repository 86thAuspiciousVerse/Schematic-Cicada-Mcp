```json
{
  "schema_version": "0.1-draft",
  "task_id": "ams1117-3v3-independent-research",
  "request_summary": "研究外部5V输入、采用AMS1117-3.3向外部负载提供3.3V的简单固定输出线性稳压电路，形成供main推进的功能块知识图景；负载电流、厂商、封装和输入来源未指定。",
  "requirements": [
    {
      "id": "req-input",
      "statement": "电路接受外部5V电源输入。",
      "basis": "user_required",
      "conditions": "5V为本次给定输入目标；实际容差、波动和输入来源尚未确定。",
      "source_ids": ["src-user"]
    },
    {
      "id": "req-output",
      "statement": "向外部负载提供3.3V电源。",
      "basis": "user_required",
      "conditions": "负载电流、动态特性和允许的电压误差尚未确定。",
      "source_ids": ["src-user"]
    },
    {
      "id": "req-regulator",
      "statement": "使用AMS1117-3.3固定输出稳压器。",
      "basis": "user_required",
      "conditions": "型号名称由main明确给定；厂商、封装和完整采购身份尚未确定。",
      "source_ids": ["src-user"]
    },
    {
      "id": "req-scope",
      "statement": "形成简单固定输出稳压电路的功能块知识图景。",
      "basis": "user_required",
      "conditions": "本次只读研究、不画图、不写文件、不入库、不调用KiCad、不派生其他agent。",
      "source_ids": ["src-user"]
    }
  ],
  "blocks": [
    {
      "id": "blk-input",
      "name": "外部5V输入接口",
      "purpose": "接收外部电源并定义稳压电路的输入边界。",
      "state": "included",
      "requirement_ids": ["req-input"],
      "part_ids": [],
      "ports": [
        {"id": "supply", "name": "外部5V供电", "role": "电源输入"}
      ],
      "design_rules": [
        {
          "id": "rule-input-envelope",
          "statement": "确认到达稳压块的最低电压、纹波、瞬态及供电能力，计入输入传输路径压降。",
          "basis": "recommendation",
          "conditions": "输入来源和连接方式确定后；目前不能将标称5V等同于恒定5V。",
          "source_ids": ["src-boundary"]
        },
        {
          "id": "rule-input-protection",
          "statement": "按实际接口暴露条件决定是否增加反接、浪涌或限流保护。",
          "basis": "recommendation",
          "conditions": "存在相应风险时才纳入；保护引入的压降须重新计入输入裕量。",
          "source_ids": ["src-boundary"]
        }
      ]
    },
    {
      "id": "blk-input-support",
      "name": "输入本地旁路与储能",
      "purpose": "缓解外部供电路径阻抗及电流变化对稳压块输入的影响。",
      "state": "included",
      "requirement_ids": ["req-input", "req-scope"],
      "part_ids": [],
      "ports": [
        {"id": "supply", "name": "输入侧电源支持", "role": "并联旁路与储能"}
      ],
      "design_rules": [
        {
          "id": "rule-input-cap",
          "statement": "建议预留输入本地旁路；容量、介质和耐压由所选器件资料及输入来源确定，不预设唯一数值。",
          "basis": "recommendation",
          "conditions": "当前为研究建议；远端电源、连接路径和输入瞬态尚未确定。",
          "source_ids": ["src-boundary"]
        }
      ]
    },
    {
      "id": "blk-regulator",
      "name": "固定3.3V线性稳压",
      "purpose": "以AMS1117-3.3将输入电源稳压为3.3V，并承担转换损耗。",
      "state": "included",
      "requirement_ids": ["req-input", "req-output", "req-regulator"],
      "part_ids": ["part-regulator"],
      "ports": [
        {"id": "input", "name": "输入供电", "role": "电源输入"},
        {"id": "output", "name": "稳压输出", "role": "电源输出"},
        {"id": "reference", "name": "稳压参考", "role": "共同参考"}
      ],
      "design_rules": [
        {
          "id": "rule-fixed",
          "statement": "固定输出方案采用器件内部设定，不纳入外部输出设定分压块。",
          "basis": "recommendation",
          "conditions": "所选器件确认为AMS1117-3.3固定输出版本。",
          "source_ids": ["src-ams"]
        },
        {
          "id": "rule-headroom",
          "statement": "标称5V具有输入输出压差，但实际稳压能力仍须核对最差输入与压差要求。",
          "basis": "recommendation",
          "conditions": "按最终厂商版本、负载和温度核对；本次参考文档的3.3V规格条件包含输入不低于4.75V。",
          "source_ids": ["src-ams", "src-calculation"]
        },
        {
          "id": "rule-thermal",
          "statement": "按输入输出压差乘负载电流初估主要损耗，再核对静态损耗、环境温度及散热能力；不能以限流或热保护代替连续工作设计。",
          "basis": "recommendation",
          "conditions": "标称5V至3.3V时主要损耗约为1.7乘负载电流，单位为W；负载、封装和散热条件尚未确定。",
          "source_ids": ["src-ams", "src-calculation"]
        },
        {
          "id": "rule-no-preload-assumption",
          "statement": "不把可调版本的最小负载条目直接套给固定3.3V版本，也不据此默认增加泄放电阻。",
          "basis": "recommendation",
          "conditions": "最终版本的空载保证仍需核对；参考文档固定3.3V规格列有零负载条件。",
          "source_ids": ["src-ams"]
        }
      ]
    },
    {
      "id": "blk-output-support",
      "name": "输出稳定性与瞬态支持",
      "purpose": "提供稳压环路所需的输出电容支持及负载变化时的本地储能。",
      "state": "included",
      "requirement_ids": ["req-output", "req-regulator"],
      "part_ids": [],
      "ports": [
        {"id": "supply", "name": "输出侧电源支持", "role": "并联补偿与储能"}
      ],
      "design_rules": [
        {
          "id": "rule-output-cap",
          "statement": "输出电容属于稳定性设计；参考文档推荐22µF固体钽电容，可作为选型起点。",
          "basis": "recommendation",
          "conditions": "该建议来自本次实读AMS版本；不是用户要求，也不证明其他厂商同名器件适用。",
          "source_ids": ["src-ams"]
        },
        {
          "id": "rule-cap-equivalence",
          "statement": "改变容量或介质时核对有效容量、ESR、温度及负载范围，不仅按标称容量判断等效。",
          "basis": "recommendation",
          "conditions": "尤其是计划使用陶瓷或其他介质替代参考钽电容时；本次未取得明确的可替换范围。",
          "source_ids": ["src-boundary"]
        },
        {
          "id": "rule-reverse",
          "statement": "输出反向供电及输入快速掉电时的保护需求保留待定，不能默认外部保护二极管必需或永远不需要。",
          "basis": "recommendation",
          "conditions": "参考文档区分普通使用与大输出储能、输入骤然短路等情况；外部负载是否另有电源尚未知。",
          "source_ids": ["src-ams", "src-boundary"]
        }
      ]
    },
    {
      "id": "blk-load",
      "name": "3.3V输出交付与外部负载",
      "purpose": "定义电路向外部负载交付电源的边界及负载需求。",
      "state": "included",
      "requirement_ids": ["req-output"],
      "part_ids": [],
      "ports": [
        {"id": "power", "name": "3.3V用电接口", "role": "电源接收"},
        {"id": "reference", "name": "负载参考与回流", "role": "共同参考"}
      ],
      "design_rules": [
        {
          "id": "rule-load-envelope",
          "statement": "取得持续、峰值、启动和空载电流，以及允许压差、纹波和瞬态偏移。",
          "basis": "recommendation",
          "conditions": "这些需求决定输出支持和热设计；目前不能承诺可交付电流。",
          "source_ids": ["src-boundary"]
        },
        {
          "id": "rule-load-path",
          "statement": "区分稳压块本地输出和负载实际收到的电压，计入输出传输及回流路径压降。",
          "basis": "recommendation",
          "conditions": "外部负载通过具有非零阻抗的路径连接时。",
          "source_ids": ["src-boundary"]
        }
      ]
    },
    {
      "id": "blk-reference",
      "name": "共同参考与电流回流",
      "purpose": "为输入、稳压、旁路和负载建立共同电压参考及完整回流关系。",
      "state": "included",
      "requirement_ids": ["req-input", "req-output"],
      "part_ids": [],
      "ports": [
        {"id": "common", "name": "共同参考与回流", "role": "电源公共参考"}
      ],
      "design_rules": [
        {
          "id": "rule-common-reference",
          "statement": "输入和输出支持均相对于共同参考工作；共同参考需同时服务输入返回、稳压参考和负载回流。",
          "basis": "recommendation",
          "conditions": "本次采用普通非隔离固定输出线性稳压结构；未指定其他参考或隔离需求。",
          "source_ids": ["src-boundary"]
        }
      ]
    }
  ],
  "relations": [
    {
      "id": "rel-input-regulator",
      "from": {"block_id": "blk-input", "port_id": "supply"},
      "to": {"block_id": "blk-regulator", "port_id": "input"},
      "kind": "供电",
      "direction": "from_to",
      "statement": "外部5V输入向固定稳压块供电。",
      "basis": "user_required",
      "conditions": "输入实际工作范围及供电能力尚待确认。",
      "source_ids": ["src-user"]
    },
    {
      "id": "rel-input-support",
      "from": {"block_id": "blk-input-support", "port_id": "supply"},
      "to": {"block_id": "blk-regulator", "port_id": "input"},
      "kind": "输入旁路支持",
      "direction": "bidirectional",
      "statement": "输入支持块并联服务稳压块输入，不作为串联转换级。",
      "basis": "recommendation",
      "conditions": "按当前纳入的本地旁路建议；具体器件参数待定。",
      "source_ids": ["src-boundary"]
    },
    {
      "id": "rel-output-support",
      "from": {"block_id": "blk-output-support", "port_id": "supply"},
      "to": {"block_id": "blk-regulator", "port_id": "output"},
      "kind": "输出稳定性支持",
      "direction": "bidirectional",
      "statement": "输出支持块并联服务稳压输出。",
      "basis": "recommendation",
      "conditions": "电容条件须与最终器件版本相符。",
      "source_ids": ["src-ams"]
    },
    {
      "id": "rel-output-load",
      "from": {"block_id": "blk-regulator", "port_id": "output"},
      "to": {"block_id": "blk-load", "port_id": "power"},
      "kind": "供电",
      "direction": "from_to",
      "statement": "固定稳压输出向外部负载提供3.3V电源。",
      "basis": "user_required",
      "conditions": "可交付电流及负载端电压保证待输入、负载与热设计确认。",
      "source_ids": ["src-user"]
    },
    {
      "id": "rel-regulator-reference",
      "from": {"block_id": "blk-reference", "port_id": "common"},
      "to": {"block_id": "blk-regulator", "port_id": "reference"},
      "kind": "共同参考",
      "direction": "unspecified",
      "statement": "稳压块使用电路共同参考。",
      "basis": "recommendation",
      "conditions": "当前普通非隔离固定输出方案。",
      "source_ids": ["src-boundary"]
    },
    {
      "id": "rel-load-return",
      "from": {"block_id": "blk-load", "port_id": "reference"},
      "to": {"block_id": "blk-reference", "port_id": "common"},
      "kind": "负载回流",
      "direction": "from_to",
      "statement": "外部负载通过共同参考完成供电回流。",
      "basis": "recommendation",
      "conditions": "当前普通非隔离固定输出方案；输入及旁路的参考关系由共同参考块设计规则定义。",
      "source_ids": ["src-boundary"]
    }
  ],
  "parts": [
    {
      "id": "part-regulator",
      "role": "AMS1117-3.3固定3.3V线性稳压器",
      "manufacturer": null,
      "part_number": "AMS1117-3.3",
      "package": null,
      "state": "user_specified",
      "rationale": "型号名称来自main明确要求；保留厂商和封装未定。本次AMS署名文档提供电路依据，但不代表main已选择该厂商或确认完整订货号。",
      "source_ids": ["src-user", "src-ams"]
    }
  ],
  "research_needs": [
    {
      "id": "need-identity",
      "part_id": "part-regulator",
      "block_ids": ["blk-regulator", "blk-output-support"],
      "questions": [
        "main查库时是否有与实际采购厂商、AMS1117-3.3固定输出版本及目标封装一致的条目？",
        "实际厂商、完整订货身份和封装是什么，匹配的datasheet版本是否明确？",
        "库条目是否覆盖固定输出应用、稳定性、输入裕量和热约束，哪些内容需要补读？"
      ],
      "reason": "同名器件及不同资料版本不能自动等同；先核对身份和覆盖，再安排针对性datasheet阅读。"
    },
    {
      "id": "need-regulation",
      "part_id": "part-regulator",
      "block_ids": ["blk-input", "blk-regulator", "blk-load"],
      "questions": [
        "最终版本在目标电流和温度下的输入工作范围、压差保证和输出误差条件是什么？",
        "固定3.3V版本是否保证空载稳压，是否存在适用于该版本的最小负载要求？",
        "最终版本连续电流能力和限流条件分别是什么？"
      ],
      "reason": "建立实际输入及负载范围内的稳压保证，避免套用可调版本或其他厂商条件。"
    },
    {
      "id": "need-capacitors",
      "part_id": "part-regulator",
      "block_ids": ["blk-input-support", "blk-output-support"],
      "questions": [
        "最终版本要求的输出有效容量、介质、ESR及其负载和温度适用范围是什么？",
        "采用22µF固体钽建议时，应如何确定容差、耐压及相关使用条件？",
        "若希望采用陶瓷电容，原厂是否明确支持，是否需要额外阻尼？",
        "最终版本对输入本地旁路有何要求，所选输入来源需要多少储能支持？"
      ],
      "reason": "普通电容暂通过块约束表达；稳定性依据和实际源负载条件明确后才能完成参数选择。"
    },
    {
      "id": "need-thermal",
      "part_id": "part-regulator",
      "block_ids": ["blk-regulator", "blk-load"],
      "questions": [
        "在实际封装、环境和散热条件下，允许的连续损耗和结温范围是什么？",
        "计入静态电流及最差输入后，目标持续负载能否保持稳压而不进入热保护？"
      ],
      "reason": "标称电流不等于本电路可持续供电能力；目前缺少负载和散热边界。"
    },
    {
      "id": "need-system-boundaries",
      "part_id": null,
      "block_ids": ["blk-input", "blk-load", "blk-reference", "blk-output-support"],
      "questions": [
        "向用户确认输入来源、容差、纹波、供电能力、连接路径及插拔条件。",
        "向用户确认负载持续、峰值、启动及空载电流，以及电压误差和瞬态容限。",
        "确认外部负载是否另有电源、是否可能反向供电，以及输入掉电时输出储能的放电路径。",
        "输入与输出是否需要明确的连接器选型及接口保护？"
      ],
      "reason": "这些属于系统边界，查库和datasheet不能代替用户或main对实际使用条件的确认。"
    },
    {
      "id": "need-protection",
      "part_id": "part-regulator",
      "block_ids": ["blk-input", "blk-regulator", "blk-output-support", "blk-load"],
      "questions": [
        "最终版本对输出高于输入、输入快速短路及外部反向供电有哪些限制？",
        "实际使用条件是否需要输出至输入的保护路径或其他保护措施？"
      ],
      "reason": "应依据具体故障及供电时序决定保护结构，不能仅由普通参考应用推定。"
    }
  ],
  "sources": [
    {
      "id": "src-user",
      "kind": "user_input",
      "title": "本次模拟由main给定的任务与边界",
      "locator": "本对话用户消息：实际用户测试题及只读研究限制",
      "note": "明确给定外部5V、3.3V输出和AMS1117-3.3；负载电流、厂商、封装与输入来源未指定。"
    },
    {
      "id": "src-ams",
      "kind": "document",
      "title": "Advanced Monolithic Systems AMS1117：800mA LOW DROPOUT VOLTAGE REGULATOR，七页副本",
      "locator": "https://www.datasheets.com/advanced-monolithic-systems/ams1117-3.3/datasheet.pdf",
      "note": "实际读取该PDF返回的原厂署名正文：第1页固定输出描述和应用；第2至3页固定3.3V适用条件；第4页Stability、Protection Diodes；第5页Thermal Considerations。第三方托管原厂文档副本，未认证为最新版本；未作全文抽取，也未将未读取的图像或原厂站点链接标为实读。"
    },
    {
      "id": "src-calculation",
      "kind": "inference",
      "title": "标称输入输出压差与主要损耗推导",
      "locator": null,
      "note": "由用户给定电压计算5−3.3=1.7V，并结合src-ams热章节的主要损耗关系得到约1.7×负载电流W；未据此推定最差压差裕量或持续输出能力。"
    },
    {
      "id": "src-boundary",
      "kind": "engineering_practice",
      "title": "供电边界、旁路和外部负载的工程约束",
      "locator": null,
      "note": "工程建议：旁路块为并联支持；供电与回流路径阻抗影响负载端电压；电容替换需核对有效容量及ESR；保护应按实际风险决定。这些不代表用户要求，也不作为某一厂商器件的参数保证。"
    }
  ],
  "gaps": [
    {
      "id": "gap-identity",
      "question": "实际厂商、封装、订货身份和适用资料版本尚未确认。",
      "blocking": true,
      "requirement_ids": ["req-regulator"],
      "block_ids": ["blk-regulator", "blk-output-support"],
      "part_ids": ["part-regulator"]
    },
    {
      "id": "gap-load",
      "question": "缺少负载电流及动态需求，阻塞连续供电能力、热设计和输出瞬态保证。",
      "blocking": true,
      "requirement_ids": ["req-output"],
      "block_ids": ["blk-regulator", "blk-output-support", "blk-load"],
      "part_ids": ["part-regulator"]
    },
    {
      "id": "gap-input",
      "question": "缺少输入来源及最差电压条件，阻塞实际输入裕量和输入支持参数确认。",
      "blocking": true,
      "requirement_ids": ["req-input", "req-output"],
      "block_ids": ["blk-input", "blk-input-support", "blk-regulator"],
      "part_ids": ["part-regulator"]
    },
    {
      "id": "gap-stability",
      "question": "输出电容最终容量、介质和稳定性适用范围尚未确认，尤其不能默认陶瓷等效替换。",
      "blocking": true,
      "requirement_ids": ["req-output", "req-regulator"],
      "block_ids": ["blk-output-support"],
      "part_ids": ["part-regulator"]
    },
    {
      "id": "gap-faults",
      "question": "外部反向供电、掉电及插拔场景未知，阻塞相应场景下的保护决策。",
      "blocking": true,
      "requirement_ids": ["req-input", "req-output"],
      "block_ids": ["blk-input", "blk-output-support", "blk-load"],
      "part_ids": ["part-regulator"]
    },
    {
      "id": "gap-connectors",
      "question": "输入和输出接口实现形式未指定，尚不能确定是否需要连接器选型。",
      "blocking": false,
      "requirement_ids": ["req-input", "req-output"],
      "block_ids": ["blk-input", "blk-load"],
      "part_ids": []
    }
  ]
}
```

实际路径：完整读取指定 README、schema 和项目技能入口；定向搜索 AMS 原厂资料，原厂 PDF 的 HTTPS/HTTP 获取均超时；分销商路径仅返回阅读器外壳；随后实读 [AMS 原厂署名七页文档副本](https://www.datasheets.com/advanced-monolithic-systems/ams1117-3.3/datasheet.pdf)的相关正文。其他搜索预览未作为设计依据，截图请求未提供可核对图像。

停止理由：功能块、关系、建议依据及交给 main 的具体问题已足够推进。继续确认参数需要采购身份和源负载条件，穷搜其他同名版本不能填补这些缺口。

未解决项已列入 `research_needs` 和 `gaps`。未写文件、入库、调用 KiCad、派生 agent，也未运行 schema 校验。
