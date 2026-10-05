# Knowledge 契约实现验证

2026-10-02。本轮实现通用只读引用校验器与项目 skill 的 knowledge 角色参考，不执行真实电路研究或写图，不入知识库。

- schema 保留 0.1-draft，字段未变；结构测试 14 项通过。
- 通用校验回归 24 项通过：集合/claim/端口 ID、对象/来源引用、用户依据、外部定位、备选目标、条件关系警告、坏 JSON/读取错误（含过深嵌套）、CLI 退出码及只读性。
- skill 格式检查通过；角色参考到 README、实际 schema、共享拆分指导的相对路径存在。
- 合成 example 与旧 AMS1117 原样 knowledge_map 都通过通用 CLI；后者 SHA256 保持 EB126107A27D640B77E1501205A8A012676BDBBB3C42C86F7E8792645E3C71DD。

校验器只验证结构与引用，不判断电气正确、同角色替代语义、条件真假、来源证据或阅读覆盖。历史 AMS1117 样本通过不代表新的 persona 已实际端到端验收。完整 main 编排、绘图决策台账仍待实现。

独立只读审阅未发现引用覆盖或角色边界问题，发现过深 JSON 未转为错误报告以及几项组合引用测试的断言不足；main 已捕获解码深度异常、补回归，并将引用测试改为逐字段核对 JSON Pointer。审阅子 agent 已关闭。

验证命令（依赖 jsonschema，本项目可按 README 配置进程级 PYTHONPATH）：

```text
python tooling/circuit-knowledge/test_schema.py
python tooling/circuit-knowledge/test_validate.py
python tooling/circuit-knowledge/validate.py tooling/circuit-knowledge/example.json
python tooling/circuit-knowledge/validate.py validation/knowledge-agent-ams1117-20261002/knowledge_map.json
```
