# STM32 HSE 参数选定（原理图级）

日期：2026-10-05。目标：`stm32-minimum.kicad_sch`；design_id：`d6ece6d0-e101-429b-94ca-4bb4c8c7f232`。

旧研究产物 `research/stm32-knowledge/groups/hse.json` 和 `research/knowledge_map.json` 给出选值方法，但明确没有确定晶体料号、负载电容和串联电阻。本次是这些缺项的局部资料补充，不将旧测试初值冒充已有研究结论，也不生成或入库新的完整 datasheet 知识包。

## 原理图取值

| 对象 | 取值 | 约束 |
| --- | --- | --- |
| Y1 | Abracon ABLS-8.000MHZ-B2-T | 8 MHz 基频、CL=18 pF、串联谐振电阻 R1≤80 Ω、C0≤7 pF；B 为 -20…+70°C，2 为 ±20 ppm 初始频差，标准稳定度 ±50 ppm |
| C11、C12 | 各 16 pF | C0G/NP0、±5%、50 V、0603；图面 Value 写作 `16p C0G`，附加规格记录在本依据中 |
| R3 | 0 Ω | 0603 短接电阻，保留 REXT 调整位置；不是已经测出的最优阻值 |

Y1 的厂商推荐两焊盘约 5.6×2.1 mm、中心距 9.5 mm；本机通用 `Crystal_SMD_HC49-SD` 是 4.5×2 mm、中心距 8.5 mm，不能直接声称等同。本轮不自动填入晶体 Footprint。原理图级料号选择不等于 PCB 封装验收。

## 计算与使用边界

- ST DS5319 的粗略合计寄生电容 Cs≈10 pF 是估计，不是任意 PCB 的已知常量。
- 对称负载：CL=(C11×C12)/(C11+C12)+Cs。采用 16 pF、16 pF、Cs=10 pF 得 18 pF。
- 按 AN2867 的 gmcrit=4×ESR×(2πf)²×(C0+CL)²，用串联谐振电阻 80 Ω、f=8 MHz、C0=7 pF、CL=18 pF 代入，gmcrit≈0.505 mA/V。STM32F103x8/xB 的 HSE 启动跨导最小值 25 mA/V 对应计算增益裕量约 49.5；即使保守地改用下述负载等效电阻 154.3 Ω，裕量仍约 25.6，大于指南要求的 5。25 mA/V 是特性评估值，非生产逐件测试；计算不能代替实板测试。
- ABLS 允许驱动功率典型 100 µW、最大 1000 µW；典型值不是强制的最大限值。AN2867 在实际驱动低于晶体最大值时建议不加 REXT（0 Ω）。本次保留 0 Ω 作为原理图级选择，不能据此声称驱动功率已经合格。
- 仅用于筛查的条件估算：假定 OSC_IN 正弦 Vpp≤3.6 V、Cs=10 pF、输入侧寄生为其一半、无测量探头，则 Ctot=16+10/2=21 pF，Iq≈1.344 mA RMS。按 AN2867 §3.5.1 使用负载等效电阻 Rm×(1+C0/CL)²，以 Rm=80 Ω、C0=7 pF、CL=18 pF 代入约为 154.3 Ω，DL≈278.6 µW。不能直接用 R1=80 Ω计算并声称最终驱动为 144 µW。此处 Vpp、寄生及其两侧分配未实测，不能将估算当作保证上界；数据手册的 HSE 驱动电流项目也不能直接冒充晶体 RMS 电流。
- 成板应核对实际寄生、启动裕量、温度/电压条件下的启动、频偏及晶体驱动功率；必要时重算 C11/C12 和 R3。调整 R3 时再次核算含 REXT 的增益条件。未执行 PCB layout、温升、供电纹波或上电验收。
- 本轮不改网络、器件位置和其它已有具体取值；本参数说明与实时设计依据注解保持一致。ERC 检查连接规则，不验证晶体负载、频偏或驱动功率。

独立只读复核已完成，修正了驱动计算的负载等效电阻遗漏，并确认晶体封装不能直接套用。原理图取值明确，板级验收未完成。

## 本轮工具验证

四次 `cicada_set_fields` 均为 `applied_verified`，无不确定回执或阻塞。实时回读仅有 Y1、C11、C12、R3 的元信息变化：新增/删除器件、引脚及网络差异均为空，`topology_changed=false`。原生实时预览已核对，文字可读，无本轮新增重叠。HSE 设计依据已更新并接受这些新值，全部六条注解均为依赖匹配；这是内容一致性，不是电气结论验真。

最终实时 snapshot：`ea7249824123ad0fb25c768603d9d7e50444655e06ef8f797869828713452d01`。主 agent 已接收最终视图和空选区并 ACK。本轮未保存原理图，未将上一轮保存文件的 ERC 结果冒充本轮结果；等待用户保存后复查。

### 用户保存后的复查

用户确认保存后，核对同一路径中的 ABLS 型号、两处 `16p C0G` 和 `0R` 已落盘，未检出 provisional/TBD。保存文件 SHA256：`DDE82CB81BC854700EB34A514A048B21C329919B74BF5859D37AD445E9F4964C`。对该文件运行 `run_erc`，最低返回严重度为 info，结果 **0 errors、0 warnings、0 total violations**，输出为 `erc-concrete-parameters.json`。运行前后保存文件哈希相同。

实时回读无新增拓扑或元信息差异，选择为空、六条设计依据均匹配；仅 ACK 了主 agent 实际接收的交付 sequence 60。保存后 ERC 通过仍不替代上述晶体与板级电气测试，也不消除晶体封装留空的交付边界。

## 原始依据

- [Abracon ABLS 数据手册（Drawing 450669, Rev AD）](https://abracon.com/Resonators/ABLS.pdf)：电气参数表、频段 ESR 和订货选项。
- [ST STM32F103x8/xB DS5319 Rev20](https://www.st.com/resource/en/datasheet/stm32f103c8.pdf)：HSE 表、负载电容建议及寄生估计。
- [ST AN2867 Rev24](https://www.st.com/resource/en/application_note/an2867-oscillator-design-guide-for-stm8afals-stm32-mcus-and-mpus-stmicroelectronics.pdf)：负载、增益裕量、驱动功率及 REXT 选择方法。
