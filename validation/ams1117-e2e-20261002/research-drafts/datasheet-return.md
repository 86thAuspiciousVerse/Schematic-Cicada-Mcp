以下为完整候选正文，未写文件、未入库、未运行落盘校验。

- `task_status`：`partial`；本次相关阅读已完成，仍缺 SOT-223 tab 电气连接的直接证据、输入电容规格及输出电容 ESR 窗口。
- 已确认：Advanced Monolithic Systems 的 `AMS1117-3.3` 对应 SOT-223；`AMS1117CD-3.3` 对应 TO-252。
- 覆盖：全部目录已浏览；详细核对第 1–5 页相关正文、表格、脚注和应用图，第 6 页最小工作电流曲线的可调型范围，第 7 页 SOT-223 尺寸图。未抽取全部温度曲线，未详细读取第 8 页 SOIC 尺寸。
- `validation`：`not_run`；由 main 落盘后执行实际校验和查库。
- 拟保存目录：`C:/CodeX/Schematic-Cicada-With-Mcp/validation/ams1117-e2e-20261002/knowledge-library/bundles/advanced-monolithic-systems-ams1117-3-3`
- 不含手写 index。以下共五个文件。

文件：`device.json`

```json
{
  "schema_version": "0.2-draft",
  "device_id": "advanced-monolithic-systems-ams1117-3-3",
  "manufacturer": "Advanced Monolithic Systems, Inc.",
  "family": "AMS1117",
  "aliases": [
    "ams1117",
    "AMS1117-3.3",
    "AMS1117 3.3V fixed regulator"
  ],
  "variants": [
    {
      "variant_id": "AMS1117-3.3",
      "part_number": "AMS1117-3.3",
      "packages": ["SOT-223"],
      "evidence": [
        {
          "source_id": "ams1117-original",
          "pages": [1],
          "locator": "Manufacturer heading and ORDERING INFORMATION, 3.3V row, SOT-223 column; checked against original page and table images",
          "block_ids": ["p1b0", "p1b23"]
        }
      ]
    }
  ],
  "sources": [
    {
      "source_id": "ams1117-original",
      "document_id": "ams1117",
      "title": "Advanced Monolithic Systems AMS1117 — 1A LOW DROPOUT VOLTAGE REGULATOR",
      "revision": null,
      "variant_ids": ["AMS1117-3.3"]
    }
  ],
  "coverage": {
    "scope": "局部器件知识：AMS1117-3.3、SOT-223，面向main假设的5V输入、3.3V输出、100mA负载；覆盖订购身份、引脚视角、固定接法推导、输出稳定性、压差、最小负载适用性和热设计。不是完整系列知识。",
    "reviewed_pages": [1, 2, 3, 4, 5, 6, 7],
    "gaps": [
      "原文未发现明确修订号或发布日期，revision保留null。",
      "订购表确认AMS1117-3.3本身就是SOT-223列的料号；AMS1117CD-3.3对应TO-252，AMS1117CS-3.3对应8L SOIC。未确认额外包装、卷带或采购后缀，不添加猜测后缀。",
      "SOT-223引脚图未直接标注tab电气功能；TAB IS OUTPUT文字位于TO-252图，不能据此建立已确认的SOT-223 tab映射。",
      "原文没有独立固定型典型应用图；固定型基本接法由已确认引脚功能、固定型说明和稳定性要求综合推导。",
      "输入电容容量、类型、ESR和耐压未确认；输出电容ESR数值窗口、容差、耐压及陶瓷或铝电解替代条件未确认。",
      "100mA为main假设，实际最低负载、输入容差、环境温度、铜面积及邻近热源未提供。",
      "第6页仅针对最小工作电流曲线的可调型范围核对，未抽取全部性能或温度曲线；第7页仅阅读SOT-223尺寸图；第8页SOIC尺寸未详细阅读。"
    ]
  }
}
```

文件：`groups/identity-pins.json`

```json
{
  "schema_version": "0.2-draft",
  "device_id": "advanced-monolithic-systems-ams1117-3-3",
  "group_id": "identity-pins",
  "title": "订购身份与SOT-223引脚",
  "summary": "订购表确认AMS1117-3.3为SOT-223料号；顶视图中tab朝上、三引脚朝下，左至右为1 GND、2 VOUT、3 VIN。tab电气功能仍缺直接证据。",
  "related_groups": ["fixed-application-stability", "thermal-design"],
  "gaps": [
    "未确认SOT-223 tab电气功能及其是否具有独立数字引脚号；不生成猜测tab映射。",
    "未确认订购表以外的卷带、包装或其他采购后缀。"
  ],
  "facts": [
    {
      "id": "ordering-identity",
      "statement": "本来源的订购表在SOT-223列明确列出AMS1117-3.3；同一3.3V行的TO-252型号为AMS1117CD-3.3，8L SOIC型号为AMS1117CS-3.3。因此AMS1117-3.3既可作为正文的固定3.3V版本名称，也是在本表中已确认的SOT-223订购料号。",
      "conditions": "仅限Advanced Monolithic Systems本来源中的订购表；其他封装型号仅用于辨别，不登记为本包variant。不从KiCad符号名推断封装。",
      "classification": "descriptive",
      "evidence": [
        {
          "source_id": "ams1117-original",
          "pages": [1],
          "locator": "ORDERING INFORMATION, 3.3V row; original page and table images checked",
          "block_ids": ["p1b23"]
        }
      ],
      "applicability": {
        "scope": "variants",
        "variant_ids": ["AMS1117-3.3"]
      }
    },
    {
      "id": "ordering-junction-range",
      "statement": "订购表为AMS1117-3.3列出工作结温范围-40°C至125°C；这不是环境温度范围。",
      "conditions": "AMS1117-3.3，SOT-223；结温范围。",
      "parameter": "operating_junction_temperature",
      "quantity": {
        "unit": "°C",
        "min": -40,
        "max": 125
      },
      "classification": "recommended_operation",
      "evidence": [
        {
          "source_id": "ams1117-original",
          "pages": [1],
          "locator": "ORDERING INFORMATION, operating junction temperature column",
          "block_ids": ["p1b23"]
        }
      ],
      "applicability": {
        "scope": "variants",
        "variant_ids": ["AMS1117-3.3"]
      }
    },
    {
      "id": "tab-evidence-boundary",
      "statement": "第1页SOT-223顶视图显示tab但没有标注其电气功能；同页TAB IS OUTPUT标注位于TO-252前视图。第5页热说明确认tab用于散热，但没有直接给出SOT-223 tab与某引脚的电气连接。",
      "conditions": "本条记录证据边界，不建立SOT-223 tab连接事实。",
      "classification": "descriptive",
      "evidence": [
        {
          "source_id": "ams1117-original",
          "pages": [1],
          "locator": "PIN CONNECTIONS, SOT-223 Top View and adjacent TO-252 FRONT VIEW; original page image checked",
          "block_ids": ["p1b32", "p1b33"]
        },
        {
          "source_id": "ams1117-original",
          "pages": [5],
          "locator": "Thermal Considerations, junction-to-tab discussion",
          "block_ids": ["p5b6"]
        }
      ],
      "applicability": {
        "scope": "unspecified",
        "note": "SOT-223 tab电气映射尚未获得直接来源确认；不得将相邻TO-252图的标注移植为已确认映射。"
      }
    }
  ],
  "pin_mappings": [
    {
      "package": "SOT-223",
      "view": "Top View；按原图tab朝上、三根引脚朝下，左至右为1、2、3；不是底视图。",
      "applicability": {
        "scope": "variants",
        "variant_ids": ["AMS1117-3.3"],
        "note": "订购表确认SOT-223对应；3 PIN FIXED/ADJUSTABLE VERSION说明中固定型的1脚为Ground。"
      },
      "pins": [
        {
          "number": "1",
          "name": "GND",
          "function": "固定型地端；原文共用标签为Ground/Adjust，本variant采用Ground功能。"
        },
        {
          "number": "2",
          "name": "VOUT",
          "function": "稳压输出端。"
        },
        {
          "number": "3",
          "name": "VIN",
          "function": "输入电源端。"
        }
      ],
      "evidence": [
        {
          "source_id": "ams1117-original",
          "pages": [1],
          "locator": "ORDERING INFORMATION and PIN CONNECTIONS, 3 PIN FIXED/ADJUSTABLE VERSION, SOT-223 Top View; original page and crop checked",
          "block_ids": ["p1b23", "p1b27", "p1b32"]
        }
      ]
    }
  ]
}
```

文件：`groups/fixed-application-stability.json`

```json
{
  "schema_version": "0.2-draft",
  "device_id": "advanced-monolithic-systems-ams1117-3-3",
  "group_id": "fixed-application-stability",
  "title": "固定接法与电容稳定性",
  "summary": "固定型基本接法可由引脚和正文推导；输出电容属于频率补偿，原文给出22µF固体钽作为全工作条件稳定方案。输入电容规格和输出ESR窗口未给出。",
  "related_groups": ["identity-pins", "regulation-load", "thermal-design"],
  "gaps": [
    "本文Figures 1至3均为可调型示意，没有独立固定型典型应用图；固定接法为有来源的综合推导。",
    "输入电容容量、材料类型、ESR、耐压及是否存在特定条件下的强制要求未确认。",
    "输出电容ESR最小值和最大值、容差、耐压及温度或偏压下有效容量要求未确认。",
    "未获得陶瓷、铝电解等类型可直接替代22µF固体钽且保持稳定的依据。",
    "原文允许未旁路ADJ时使用较小电容，但未给出本固定型的可保证最小容量。"
  ],
  "requirements": [
    {
      "id": "output-cap-required",
      "statement": "AMS1117系列需要输出电容作为器件频率补偿的一部分。",
      "conditions": "原文对AMS1117系列的稳定性说明，覆盖本来源中登记的固定型AMS1117-3.3。",
      "classification": "recommended_operation",
      "strength": "mandatory",
      "evidence": [
        {
          "source_id": "ams1117-original",
          "pages": [4],
          "locator": "APPLICATION HINTS, Stability, first paragraph",
          "block_ids": ["p4b4"]
        }
      ],
      "applicability": {
        "scope": "document",
        "source_id": "ams1117-original",
        "note": "正文明确写AMS1117 series；本包仅登记AMS1117-3.3。"
      }
    },
    {
      "id": "solid-tantalum-22uf",
      "statement": "原文明确指出，在输出端加入22µF固体钽电容可确保所有工作条件下的稳定性；这是原文提供的稳定方案，不是已确认的最低容量。",
      "conditions": "在器件适用工作条件内；原文未同时给出数值ESR窗口、容量容差或具体电容料号。",
      "parameter": "output_capacitance_source_solution",
      "quantity": {
        "unit": "µF",
        "value": 22
      },
      "classification": "recommended_operation",
      "strength": "recommended",
      "evidence": [
        {
          "source_id": "ams1117-original",
          "pages": [4],
          "locator": "Stability, 22µF solid tantalum statement",
          "block_ids": ["p4b4"]
        }
      ],
      "applicability": {
        "scope": "document",
        "source_id": "ams1117-original",
        "note": "系列共通稳定性说明；不可据此宣称任意类型22µF电容等效。"
      }
    }
  ],
  "facts": [
    {
      "id": "capacitance-qualification",
      "statement": "原文说明：旁路ADJ以改善纹波抑制时会提高输出电容要求，22µF钽电容覆盖这些旁路情形；没有ADJ旁路时可使用更小电容，也可用更大输出电容改善稳定性和瞬态响应。",
      "conditions": "保留原文ADJ条件；本固定型1脚为GND，不能将可调型ADJ旁路电路直接套用。此段没有量化较小电容下限。",
      "classification": "descriptive",
      "evidence": [
        {
          "source_id": "ams1117-original",
          "pages": [4],
          "locator": "Stability, subsequent paragraphs",
          "block_ids": ["p4b5", "p4b6"]
        }
      ],
      "applicability": {
        "scope": "document",
        "source_id": "ams1117-original",
        "note": "系列说明，适用时必须同时核对条目内的ADJ条件；不为本固定型补造ADJ引脚。"
      }
    }
  ],
  "application_notes": [
    {
      "id": "fixed-basic-connection-derived",
      "statement": "综合推导的固定型基本连接：3脚VIN接输入电源，2脚VOUT接负载正端，1脚GND接负载回流参考地；输出电容接在2脚VOUT与GND之间。采用有极性的钽电容时正端接VOUT、负端接GND。固定型不需要照搬Figures 1至3的外接ADJ分压网络。",
      "conditions": "推导依据为固定型引脚定义、固定型内部Kelvin反馈说明及输出补偿要求；不是原文独立固定型典型应用图。main可把输入设为5V、目标输出设为3.3V，但这些连接不确认tab或输入电容参数。",
      "classification": "typical_application",
      "evidence": [
        {
          "source_id": "ams1117-original",
          "pages": [1],
          "locator": "PIN CONNECTIONS, fixed three-pin definition and SOT-223 Top View",
          "block_ids": ["p1b27", "p1b32"]
        },
        {
          "source_id": "ams1117-original",
          "pages": [4],
          "locator": "Stability and Figure 1 output capacitor endpoints and positive polarity; image checked",
          "block_ids": ["p4b4", "p4b10"]
        },
        {
          "source_id": "ams1117-original",
          "pages": [5],
          "locator": "Fixed voltage devices, internal Kelvin connection and ground pin sensing",
          "block_ids": ["p5b3"]
        }
      ],
      "applicability": {
        "scope": "variants",
        "variant_ids": ["AMS1117-3.3"],
        "note": "固定型接法的来源综合推导；不冒充原文固定型图。"
      }
    },
    {
      "id": "input-cap-evidence",
      "statement": "Figure 2可调型基本电路画出VIN到GND的输入电容，但图中没有容量或类型标注；它仅能证明该图的端点关系，不能确定AMS1117-3.3输入电容规格。",
      "conditions": "Figure 2明确标为Basic Adjustable Regulator；不将此图自动推广为固定型的输入电容要求。",
      "classification": "typical_application",
      "evidence": [
        {
          "source_id": "ams1117-original",
          "pages": [4],
          "locator": "Figure 2. Basic Adjustable Regulator, input capacitor; crop and page checked",
          "block_ids": ["p4b13"]
        }
      ],
      "applicability": {
        "scope": "unspecified",
        "note": "图对应可调型；本固定型输入电容容量、类型和强制适用条件尚未确认。"
      }
    },
    {
      "id": "conditional-protection-diode",
      "statement": "原文说明通常不需要输入输出间保护二极管；当使用1000µF至5000µF等大输出电容且输入被瞬间短路到地时可能损坏，并在输入使用crowbar电路时推荐输出到输入的保护二极管。Figure 1中二极管阳极接VOUT、阴极接VIN。",
      "conditions": "仅针对原文的大输出电容、输入瞬时短路或crowbar情形；不是普通22µF输出方案的无条件必需元件。",
      "classification": "typical_application",
      "evidence": [
        {
          "source_id": "ams1117-original",
          "pages": [4],
          "locator": "Protection Diodes and Figure 1, diode polarity; image checked",
          "block_ids": ["p4b9", "p4b10"]
        }
      ],
      "applicability": {
        "scope": "document",
        "source_id": "ams1117-original",
        "note": "系列保护说明；保留触发条件。"
      }
    }
  ]
}
```

文件：`groups/regulation-load.json`

```json
{
  "schema_version": "0.2-draft",
  "device_id": "advanced-monolithic-systems-ams1117-3-3",
  "group_id": "regulation-load",
  "title": "压差、固定输出与负载范围",
  "summary": "固定3.3V版本的压差表给出0.8A时典型1.1V、最大1.3V；固定型负载调整率从0mA测试。可调型的5mA/10mA最小负载行不能直接作为固定型要求。",
  "related_groups": ["fixed-application-stability", "thermal-design"],
  "gaps": [
    "没有100mA专用的压差保证值；不把0.8A典型值写成100mA参数。",
    "最小负载电流行标AMS1117可调型；Note 5措辞较泛，不能据此建立固定型无条件10mA要求。",
    "固定型0mA负载调整率测试范围不等于所有输入、温度和瞬态条件下的独立零负载保证。",
    "未确认实际输入电压最低值、输出精度预算和实际最低负载。"
  ],
  "facts": [
    {
      "id": "dropout-typ",
      "statement": "压差典型值为1.1V。",
      "conditions": "电气表固定电压版本行包含AMS1117-3.3；IOUT=0.8A，输出或参考电压变化判据为1%；默认TJ=25°C。Note 4说明压差规定至0.8A，更高电流压差更高。",
      "parameter": "dropout_voltage",
      "quantity": {
        "unit": "V",
        "typ": 1.1
      },
      "classification": "electrical_characteristic",
      "evidence": [
        {
          "source_id": "ams1117-original",
          "pages": [3],
          "locator": "Dropout Voltage row and Note 4; original table image checked",
          "block_ids": ["p3b1"]
        }
      ],
      "applicability": {
        "scope": "variants",
        "variant_ids": ["AMS1117-3.3"]
      }
    },
    {
      "id": "dropout-max",
      "statement": "压差最大值为1.3V，表中该最大值以粗体标识。",
      "conditions": "IOUT=0.8A，输出或参考电压变化判据为1%；粗体参数适用完整工作温度范围；Note 4规定至0.8A。不是100mA专用量测值。",
      "parameter": "dropout_voltage",
      "quantity": {
        "unit": "V",
        "max": 1.3
      },
      "classification": "electrical_characteristic",
      "evidence": [
        {
          "source_id": "ams1117-original",
          "pages": [3],
          "locator": "Dropout Voltage row, boldface convention and Note 4",
          "block_ids": ["p3b1"]
        }
      ],
      "applicability": {
        "scope": "variants",
        "variant_ids": ["AMS1117-3.3"]
      }
    },
    {
      "id": "output-voltage-25c",
      "statement": "输出电压在默认25°C测试条件下为最小3.251V、典型3.300V、最大3.349V。",
      "conditions": "VIN=4.8V；表头默认IOUT=0mA、TJ=25°C，除非另有说明；Note 2的功耗条件适用。",
      "parameter": "output_voltage",
      "quantity": {
        "unit": "V",
        "min": 3.251,
        "typ": 3.3,
        "max": 3.349
      },
      "classification": "electrical_characteristic",
      "evidence": [
        {
          "source_id": "ams1117-original",
          "pages": [2, 3],
          "locator": "Output Voltage, AMS1117-3.3 row, non-bold values; Note 2",
          "block_ids": ["p2b2", "p3b1"]
        }
      ],
      "applicability": {
        "scope": "variants",
        "variant_ids": ["AMS1117-3.3"]
      }
    },
    {
      "id": "output-voltage-temperature-range",
      "statement": "完整工作温度范围的粗体输出电压值为最小3.201V、典型3.300V、最大3.399V。",
      "conditions": "VIN=4.8V；默认IOUT=0mA；粗体约定为完整工作温度范围；Note 2适用。不能直接称为5V、100mA条件下全部误差的保证范围。",
      "parameter": "output_voltage",
      "quantity": {
        "unit": "V",
        "min": 3.201,
        "typ": 3.3,
        "max": 3.399
      },
      "classification": "electrical_characteristic",
      "evidence": [
        {
          "source_id": "ams1117-original",
          "pages": [2, 3],
          "locator": "Output Voltage, AMS1117-3.3 bold values and boldface convention",
          "block_ids": ["p2b2", "p3b1"]
        }
      ],
      "applicability": {
        "scope": "variants",
        "variant_ids": ["AMS1117-3.3"]
      }
    },
    {
      "id": "fixed-load-regulation-25c",
      "statement": "固定型AMS1117-3.3的负载调整率在25°C时典型3mV、最大15mV，测试负载范围从0至0.8A。",
      "conditions": "VIN=4.75V；默认TJ=25°C；Notes 2和3适用，低占空比脉冲保持结温恒定，在距封装约1/8英寸的输出引脚处测量。",
      "parameter": "load_regulation",
      "quantity": {
        "unit": "mV",
        "typ": 3,
        "max": 15
      },
      "classification": "electrical_characteristic",
      "evidence": [
        {
          "source_id": "ams1117-original",
          "pages": [3],
          "locator": "Load Regulation, AMS1117-3.3 row and Notes 2, 3",
          "block_ids": ["p3b1"]
        }
      ],
      "applicability": {
        "scope": "variants",
        "variant_ids": ["AMS1117-3.3"]
      }
    },
    {
      "id": "fixed-load-regulation-temperature-range",
      "statement": "固定型AMS1117-3.3完整工作温度范围的粗体负载调整率为典型7mV、最大25mV。",
      "conditions": "VIN=4.75V，0≤IOUT≤0.8A；Notes 2和3适用，包含功耗及恒定结温脉冲测试限制。",
      "parameter": "load_regulation",
      "quantity": {
        "unit": "mV",
        "typ": 7,
        "max": 25
      },
      "classification": "electrical_characteristic",
      "evidence": [
        {
          "source_id": "ams1117-original",
          "pages": [3],
          "locator": "Load Regulation, AMS1117-3.3 bold values and Notes 2, 3",
          "block_ids": ["p3b1"]
        }
      ],
      "applicability": {
        "scope": "variants",
        "variant_ids": ["AMS1117-3.3"]
      }
    },
    {
      "id": "minimum-load-scope-boundary",
      "statement": "Minimum Load Current行的Device列为AMS1117，给出典型5mA、最大10mA，条件为VIN-VOUT=1.5V；第6页相应曲线明确标为Adjustable Device。Note 5定义最小负载并写明在1.5V至12V压差下，输出电流大于10mA时保证稳压。",
      "conditions": "记录可调型原文与脚注；不将5mA或10mA登记为AMS1117-3.3固定型的最小负载参数。",
      "classification": "descriptive",
      "evidence": [
        {
          "source_id": "ams1117-original",
          "pages": [3],
          "locator": "Minimum Load Current row and Note 5",
          "block_ids": ["p3b1"]
        },
        {
          "source_id": "ams1117-original",
          "pages": [6],
          "locator": "Minimum Operating Current (Adjustable Device), original page image checked",
          "block_ids": ["p6b1"]
        }
      ],
      "applicability": {
        "scope": "unspecified",
        "note": "数值行与曲线指向可调型；Note 5对固定型的扩展范围未明确，不作为固定型10mA要求。"
      }
    },
    {
      "id": "quiescent-current",
      "statement": "固定型静态电流典型5mA、最大11mA。",
      "conditions": "固定电压版本行明确包含AMS1117-3.3；VIN-VOUT=1.5V；默认IOUT=0mA、TJ=25°C。最大值未以粗体标识，不扩展成全温或5V、100mA下的独立保证。",
      "parameter": "quiescent_current",
      "quantity": {
        "unit": "mA",
        "typ": 5,
        "max": 11
      },
      "classification": "electrical_characteristic",
      "evidence": [
        {
          "source_id": "ams1117-original",
          "pages": [3],
          "locator": "Quiescent Current row and table header; original image checked",
          "block_ids": ["p3b1"]
        }
      ],
      "applicability": {
        "scope": "variants",
        "variant_ids": ["AMS1117-3.3"]
      }
    }
  ],
  "application_notes": [
    {
      "id": "five-volt-headroom-derived",
      "statement": "按main标称假设计算，5.0V-3.3V=1.7V，比原表1.3V最大压差数值多0.4V。原文总述还说明压差随较低负载下降，因此标称100mA方案具有压差余量。",
      "conditions": "这是工程筛选推导，不是原文100mA实测参数；实际设计还需核对输入最低值、输出偏差、线路压降、温度和稳定性。",
      "classification": "typical_application",
      "evidence": [
        {
          "source_id": "ams1117-original",
          "pages": [1],
          "locator": "GENERAL DESCRIPTION, dropout decreases at lower load currents",
          "block_ids": ["p1b19"]
        },
        {
          "source_id": "ams1117-original",
          "pages": [3],
          "locator": "Dropout Voltage row and Note 4",
          "block_ids": ["p3b1"]
        }
      ],
      "applicability": {
        "scope": "variants",
        "variant_ids": ["AMS1117-3.3"]
      }
    }
  ]
}
```

文件：`groups/thermal-design.json`

```json
{
  "schema_version": "0.2-draft",
  "device_id": "advanced-monolithic-systems-ams1117-3-3",
  "group_id": "thermal-design",
  "title": "SOT-223热条件与100mA计算",
  "summary": "连续正常负载结温不应超过125°C；热阻依赖铜面积、板材和邻近热源。5V至3.3V、100mA按原文简化公式为0.17W，需结合实际环境验证。",
  "related_groups": ["identity-pins", "regulation-load"],
  "gaps": [
    "实际最高环境温度、PCB尺寸、铜厚、铜面积、层叠、气流与邻近热源未提供，不能确认最终结温。",
    "SOT-223 tab电气网络尚未直接确认，不能据热说明把tab焊盘接地。",
    "100mA热计算使用main假设；原文简化公式未包含静态电流的输入功耗。",
    "静态电流表的5mA和11mA条件不是5V、100mA，不能直接建立该工作点的总功耗保证上限。"
  ],
  "requirements": [
    {
      "id": "continuous-junction-limit",
      "statement": "连续正常负载下最高结温不应超过125°C；内部热保护不能替代正常工作热设计。",
      "conditions": "连续正常工作；即使器件有内部功率与热限制也必须满足。",
      "parameter": "continuous_junction_temperature_limit",
      "quantity": {
        "unit": "°C",
        "max": 125
      },
      "classification": "recommended_operation",
      "strength": "mandatory",
      "evidence": [
        {
          "source_id": "ams1117-original",
          "pages": [5],
          "locator": "Thermal Considerations, continuous load limit and junction temperature formula",
          "block_ids": ["p5b5", "p5b14"]
        }
      ],
      "applicability": {
        "scope": "document",
        "source_id": "ams1117-original",
        "note": "系列共通连续工作限制。"
      }
    }
  ],
  "facts": [
    {
      "id": "sot223-thermal-resistance-mounting",
      "statement": "绝对最大额定表附带的SOT-223结到环境热阻列值为90°C/W；脚注说明随安装方式和铜面积可从46°C/W变化到大于90°C/W，因此90°C/W不是任意PCB的保证最大值。",
      "conditions": "封装焊到铜区，并有背面地平面或内部电源平面等安装条件；值依赖实际安装。",
      "classification": "descriptive",
      "evidence": [
        {
          "source_id": "ams1117-original",
          "pages": [2],
          "locator": "ABSOLUTE MAXIMUM RATINGS, SOT-223 thermal resistance and footnote",
          "block_ids": ["p2b0"]
        }
      ],
      "applicability": {
        "scope": "variants",
        "variant_ids": ["AMS1117-3.3"]
      }
    },
    {
      "id": "thermal-board-guidance",
      "statement": "Thermal Considerations说明结到tab热阻为15°C/W、tab到环境可低至30°C/W，总结到环境可低至45°C/W；这些低值需要PCB铜层扩散热量。Table 1使用1/16英寸FR-4、1oz铜，tab接顶层铜，只可作为粗略热阻估计指导。",
      "conditions": "SOT-223热设计讨论；需考虑邻近器件热相互作用，实际热阻需实验确认。45°C/W为正文可能达到的值，46°C/W为第2页脚注端值，两者分别保留。",
      "classification": "descriptive",
      "evidence": [
        {
          "source_id": "ams1117-original",
          "pages": [5],
          "locator": "Thermal Considerations, board construction and Table 1 footnote",
          "block_ids": ["p5b6", "p5b7", "p5b8", "p5b9", "p5b10"]
        }
      ],
      "applicability": {
        "scope": "variants",
        "variant_ids": ["AMS1117-3.3"]
      }
    },
    {
      "id": "table1-example-80",
      "statement": "Table 1中顶层铜100mm²、背面铜2500mm²、板面积2500mm²的示例结到环境热阻为80°C/W。",
      "conditions": "1/16英寸FR-4、1oz铜；tab连接顶层铜；为粗略指导，不是任意布局的保证值。",
      "parameter": "junction_to_ambient_resistance_example",
      "quantity": {
        "unit": "°C/W",
        "value": 80
      },
      "classification": "descriptive",
      "evidence": [
        {
          "source_id": "ams1117-original",
          "pages": [5],
          "locator": "Table 1, 100/2500/2500 mm² row and board-condition paragraph; page checked",
          "block_ids": ["p5b7", "p5b9"]
        }
      ],
      "applicability": {
        "scope": "variants",
        "variant_ids": ["AMS1117-3.3"]
      }
    },
    {
      "id": "table1-example-65",
      "statement": "Table 1中顶层铜1000mm²、背面铜0、板面积1000mm²的示例结到环境热阻为65°C/W。",
      "conditions": "1/16英寸FR-4、1oz铜；tab连接顶层铜；为粗略指导，不是任意布局的保证值。",
      "parameter": "junction_to_ambient_resistance_example",
      "quantity": {
        "unit": "°C/W",
        "value": 65
      },
      "classification": "descriptive",
      "evidence": [
        {
          "source_id": "ams1117-original",
          "pages": [5],
          "locator": "Table 1, 1000/0/1000 mm² row and board-condition paragraph",
          "block_ids": ["p5b7", "p5b9"]
        }
      ],
      "applicability": {
        "scope": "variants",
        "variant_ids": ["AMS1117-3.3"]
      }
    },
    {
      "id": "regulation-power-test-limit",
      "statement": "Note 2说明SOT-223的线性和负载调整率保证适用至1.2W功耗，并说明该功耗不能在全部输入输出范围内获得；1.2W不是脱离环境及安装条件的连续散热能力保证。",
      "conditions": "电气特性Notes 2和3；调整率测试为低占空比脉冲、恒定结温，实际连续工作仍需检查125°C结温限制。",
      "parameter": "regulation_specification_power_limit",
      "quantity": {
        "unit": "W",
        "max": 1.2
      },
      "classification": "electrical_characteristic",
      "evidence": [
        {
          "source_id": "ams1117-original",
          "pages": [3],
          "locator": "Electrical Characteristics, Notes 2 and 3",
          "block_ids": ["p3b1"]
        }
      ],
      "applicability": {
        "scope": "variants",
        "variant_ids": ["AMS1117-3.3"]
      }
    },
    {
      "id": "thermal-shutdown",
      "statement": "应用说明指出温度检测点结温超过165°C时热保护关闭稳压器。",
      "conditions": "保护行为说明，不是推荐运行结温，也不是完整温度容差或恢复阈值保证。",
      "parameter": "thermal_shutdown_description",
      "quantity": {
        "unit": "°C",
        "value": 165
      },
      "classification": "descriptive",
      "evidence": [
        {
          "source_id": "ams1117-original",
          "pages": [4],
          "locator": "APPLICATION HINTS, thermal protection paragraph",
          "block_ids": ["p4b1"]
        }
      ],
      "applicability": {
        "scope": "document",
        "source_id": "ams1117-original"
      }
    }
  ],
  "application_notes": [
    {
      "id": "source-thermal-formulas",
      "statement": "原文热估算公式为PD=(VIN-VOUT)×IOUT，以及TJ=TA(MAX)+PD×θJA。原文该PD公式没有加入静态电流功耗项。",
      "conditions": "作为原文简化热估算；θJA必须对应实际板级安装条件。",
      "classification": "typical_application",
      "evidence": [
        {
          "source_id": "ams1117-original",
          "pages": [5],
          "locator": "Thermal Considerations, power and junction-temperature formulas; original page checked",
          "block_ids": ["p5b12", "p5b14"]
        }
      ],
      "applicability": {
        "scope": "document",
        "source_id": "ams1117-original"
      }
    },
    {
      "id": "100ma-thermal-derived",
      "statement": "按main假设及原文简化公式计算：PD=(5.0-3.3)×0.100=0.17W；若实际θJA为90°C/W，估计温升15.3°C；若对应Table 1的80°C/W安装，温升13.6°C；若对应65°C/W安装，温升11.05°C。条件式为TA(MAX)+0.17×θJA≤125°C。",
      "conditions": "全部数值为工程计算而非datasheet实测参数；输入5.0V、输出3.3V、负载100mA是main假设。未计静态电流，且90°C/W不是任意PCB的保证最大值，不能据此宣布实际热设计通过。",
      "classification": "typical_application",
      "evidence": [
        {
          "source_id": "ams1117-original",
          "pages": [2],
          "locator": "SOT-223 thermal resistance and mounting footnote",
          "block_ids": ["p2b0"]
        },
        {
          "source_id": "ams1117-original",
          "pages": [5],
          "locator": "Table 1, power formula, junction-temperature formula and continuous temperature limit",
          "block_ids": ["p5b7", "p5b12", "p5b14", "p5b5"]
        }
      ],
      "applicability": {
        "scope": "variants",
        "variant_ids": ["AMS1117-3.3"]
      }
    },
    {
      "id": "quiescent-power-derived",
      "statement": "更完整的板级功耗估算应考虑输入供电给静态电流的功耗，可用PD≈(VIN-VOUT)×IOUT+VIN×IQ。若仅作敏感性示例，代入5mA或11mA得到0.195W或0.225W；这些不是本工作点的典型值或保证上限。",
      "conditions": "该扩展公式与数值为工程推导；引用的IQ表参数仅在VIN-VOUT=1.5V及默认测试条件下成立，而main工作点标称压差为1.7V、负载为100mA。",
      "classification": "typical_application",
      "evidence": [
        {
          "source_id": "ams1117-original",
          "pages": [3],
          "locator": "Quiescent Current row and default test conditions",
          "block_ids": ["p3b1"]
        },
        {
          "source_id": "ams1117-original",
          "pages": [5],
          "locator": "Original simplified power dissipation formula",
          "block_ids": ["p5b12"]
        }
      ],
      "applicability": {
        "scope": "variants",
        "variant_ids": ["AMS1117-3.3"]
      }
    }
  ]
}
```
