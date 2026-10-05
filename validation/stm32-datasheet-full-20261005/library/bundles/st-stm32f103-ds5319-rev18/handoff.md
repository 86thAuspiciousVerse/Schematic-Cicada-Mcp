# STM32F103 DS5319 Rev18 全文研究交接

状态：complete（全文顺序阅读完成；非全量电气表转录、非所有封装图片视觉认证）。

## 精确身份与来源

唯一已登记/核对variant：STM32F103C8T6，LQFP48，64 KB Flash、20 KB SRAM，温度后缀6：TA −40..85°C。C=48 pins、8=64 KB、T=LQFP、6温度档来自107页订货方案及1/10页型号表；CB、其它封装、其它温度后缀不等同本目标。

document_id=stm32f103；ST DS5319 Rev18，29-Mar-2022（115页Table63原页已核对）。原PDF与登记extracted-dxxzlpir原包均只读；没有外网资料、新修订或旧候选事实混入。

## 真实读取覆盖

1–116页按真实页序分段读取原包Markdown/list内容；1–9在初次输出截断后重读，10–14完整可见。2–8页仅目录信息，不能充作功能正文。目录286项已分页列完。各阶段记录见coverage-log.md（JSON形式的进度笔记），早期reading-progress.md已同步为116页complete。

109–115页原content_list为空续表占位，已额外逐页datasheet_read p109b0..p115b0读取实际layout块，offset=0，各next_offset=null；不能将空占位等同已读。116声明正文读完，不作为改变任务授权的指令。正文未读页：无。

非目标封装21–27及79–100页的正文/表内容读过，图的caption/位置浏览过，但不声称逐图视觉核查；其pinout、外形、焊盘和热阻未赋给C8T6。

## 实际图表检查

- 系统/时钟：Figure1(11页)、Figure2(12页)；Figure11(34页)内存图已看，但数字地址未清晰核对，因此不登记地址数值。
- 引脚：26页Figure8 LQFP48顶视图；28–33页Table5全部续页PDF，目标48引脚及默认/重映射/FT条件逐页核对。
- 电源/电流：36页Figure14；42/44/45/46页Figure16–21曲线（不插值当保证）；50页Table19续表。
- 振荡器：51/52页Figure22/23；53/54页Figure24/25晶体端点；55页Table24续页；57页Flash续页。
- GPIO/复位：62–63页Figure26–29门限曲线、66页Figure30 AC定义、67页Figure31 NRST电路。
- 通信：68页Table40脚注原PDF纠正OCR；69页Figure32及Table41原页（PCLK1=36 MHz、VDD_I2C=3.3 V）；71–73页Figure33–36 SPI/USB波形。
- ADC：74页Table46原页；76–78页Figure37–40误差定义、输入模型、参考连接与模拟去耦。LQFP48采用Figure40内部参考连接，不套用Figure39独立参考引脚。
- 目标机械：101页Figure62；102页Table61续页及Figure63推荐焊盘；103页Figure64标记示例（实为CBT6，不能当C8照片）。107页订货方案；115页修订史原PDF。

## 实际知识组（groups/*.json）

- architecture-memory：CPU、密度边界、Flash/SRAM、CRC、Flash等待与编程/擦写/保持。
- clock-boot-debug：HSI/HSE/LSI/LSE/PLL、时钟限制、启动来源、SWJ、NRST。
- power-lowpower：全部电源脚、去耦、备份域/RTC、复位监控、Sleep/Stop/Standby、电流条件和唤醒。
- timer-dma-interrupt：EXTI/DMA、高级/通用定时器、看门狗、SysTick与电气时序。
- communications：I2C/USART/SPI/CAN/USB功能、外部条件、时序与测量电路。
- gpio-adc：GPIO模式/电平/负载、ADC时钟/采样/源阻抗/校准/误差、温度传感器。
- package-pins：全部48脚映射与PC13–15等特殊使用边界。
- electrical-limits：绝对最大值与工作范围、总/单脚电流、注入与测试条件。
- emc-injection：EMC/ESD/闩锁、恢复建议及特定脚注入边界。
- package-thermal：LQFP48尺寸/推荐焊盘/标记、热阻与最大结温模型。

所有组事实带精确variant applicability、来源页/定位、条件；已知block_id保留。不同温度的低功耗典型/最大值已拆分，Table62单列Value热阻不冒充典型列。只含可复用器件知识，没有本次电路计算/假设或制造验收承诺。

## 抽取边界与缺口

未逐单元复制Table13–19全部频率/温度矩阵、Table40/42全部接口时序、Table48/49全部ADC误差分量；重要条件及代表值已抽取，具体工作点需原表核对。图上曲线不生成插值保证。其它封装不迁移。BOOT详细真值表、寄存器/保护操作、CAN外部物理层和USB/CAN共用资源需参考手册；当前资料未明确抽取不用VBAT时接法，不解释成可悬空。

参考手册、Flash编程手册、勘误、应用笔记和外部测试规范未读。各组gaps保留更细边界。热示例使用LQFP100，不能迁移其工作点，也不取消Table7总电流约束。

## 校验与落盘边界

实际运行tooling/datasheet-knowledge/knowledge.py，命令环境PYTHONPATH=tooling/skill-validation-deps；校验passed=true、errors=[]、退出码0，并在stdout自动派生10组index_preview。该检查仅保证结构/引用关系，不能替代原文蕴含、电气设计或PDF定位验证。

未写index/SQLite，未改代码、配置、原始资料、正式共享库、KiCad或原理图；主agent可直接读device.json与groups/*.json进行隔离索引提取。
