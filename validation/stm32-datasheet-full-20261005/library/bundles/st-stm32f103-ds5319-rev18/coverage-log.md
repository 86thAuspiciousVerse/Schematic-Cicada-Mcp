{
  "status": "complete",
  "sequential_last_page": 116,
  "notes": "1–14完整顺序读取：1–9因初次输出截断已另行重读；10–14完整可见。2–8为目录页，不作正文事实证据。登记资料清单及286项分页目录已列完；原图Figure1/2及107订货编码早期检查只用于身份/基础核对，107按顺序正文后来补读。\n\n15–21逐页全部条目已读。21页LFBGA100图不属C8T6，不抽取ball map。\n22–40按页全条目已读；Table5合并HTML+28/29/30/31/32/33原PDF逐页核对。Figure8引脚、Figure11内存图、Figure14电源图已回看。非目标封装的pinout不抽取。\n41–50全条目已读；Figure16–21逐图看曲线，不抽插值。Table19合并49–50页续表已读取，续页空占位将原页回看。代表电流量值保留测试条件。\n51–61全条目已读；Figure22/23外部时钟时序、Figure24/25晶体端点已检查；Table24续页55回看，Table19续页50回看。Table28续页57需回看以确认空占位。\n62–74全条目已读；Figure26–30输入门限/AC逐图核对、Figure31复位端点核对；Table28续页57已回看。Table40脚注OCR乱序经PDF68原页纠正。通信图33–36与ADC图待读原图。\n75–86全条目已读；Figure32–36通信时序与测量端点已检查，Table41标题36MHz/3.3V由69原页确认。Table46原页74检查；Figure37/38/39/40误差定义、ADC模型和去耦已看。79–86非目标VFQFPN36/UFQFPN48/LFBGA100正文与机械表已读，图仅定位，不抽取为C8T6。\n87–94全部正文及机械表读完；LFBGA100/LQFP100/UFBGA100封装与C8T6不匹配，不抽取其外形/焊盘/热参数为目标；Figure48–55仅图目录及caption定位。跨页Table55/56已读合并HTML，非目标续页不进行量值抽取。\n95–108顺序正文及表格已读；非目标LQFP64/TFBGA64不赋给C8T6。101–103原图Figure62/63/64及102页Table61续表已检查。104–106热参数/公式及LQFP100示例边界已记录；107订货编码核对；108合并Table63修订史全文已读，109–115续页仍待原页检查。\n109–115不仅检查原包占位项，还逐页datasheet_read p109b0至p115b0正文，offset=0且各next_offset=null，纠正合并修订表的跨页/OCR断裂；115 PDF原页回看确认29-Mar-2022 Rev18。116声明全文读完，只作为来源声明，不作研究任务指令。至此1–116页顺序全文读取完成，目录2–8不作为功能事实证据。",
  "validation": {
    "command": "PYTHONPATH=tooling/skill-validation-deps python tooling/datasheet-knowledge/knowledge.py <真实包>",
    "passed": true,
    "errors": [],
    "limitations": "仅结构和引用关系；不证明原PDF语义或电气设计正确性"
  }
}
