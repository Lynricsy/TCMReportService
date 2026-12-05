# TCMReportService · 中医 AI 问诊分析服务

根据面诊、舌诊、脉象等检查结论自动生成问诊题目；患者作答后，结合问、望（面/舌）、切（脉）四项结论，由大模型生成中医诊断报告：体质辨识、五脏风险、8 类疾病风险评估、四季调养方案等。

![系统总览](docs/images/architecture.svg)

## 文档

- [部署教程](docs/deploy.html)：从空服务器到 systemd 常驻服务，含自检、Nginx、更新与回滚、常见问题。
- [原理讲解](docs/principle.html)：输入规整、问诊题生成、并发出报告、模型路由、容错与已知局限。

两份文档是带图示的 HTML 页面，克隆仓库后用浏览器直接打开 `docs/` 下的文件即可阅读，图示会跟随系统的浅色或深色模式。

## 接口

服务入口为 `report_service.py`（FastAPI），所有接口同时支持 GET / POST，请求体为 JSON。未采集的检查项传字符串 `"None"`。

| 接口 | 入参 | 输出 |
|---|---|---|
| `/get_question` | `face` `tongue` `pulse` `age` `gender` | 3 道单选题（睡眠 / 胃口 / 排便）、3 道多选题、2 道性别相关问题（12 岁及以下不生成） |
| `/tongue_desc` | `tongue` | 舌象通俗解读 |
| `/get_constitution` | `answer` `face` `tongue` `pulse` | 中医体质辨识 |
| `/organ_analysis` | `answer` `face` `tongue` `pulse` | 肝、心(神)、脾胃、肺、肾五脏风险 |
| `/risk_analysis` | `answer` `face` `tongue` `pulse` | 精神压力、心血管、中风、骨质疏松、肺结节、乳腺结节、甲状腺结节、脂肪肝 8 类疾病风险 |
| `/get_solution` | `season` `answer` `face` `tongue` `pulse` | 四季调养、食疗、穴位按摩、艾灸、拔罐、刮痧、运动等方案 |

`answer` 为问诊结论文本，`season` 取 `春季` / `夏季` / `秋季` / `冬季`。

请求示例：

```bash
curl -X POST http://127.0.0.1:8000/get_question \
  -H "Content-Type: application/json" \
  -d '{"face":"面色苍白","tongue":"黄苔,薄苔,红舌","pulse":"脉象浮数","age":30,"gender":"女"}'
```

## 运行

```bash
pip install -r requirements.txt
cp .env.example .env   # 填写所用大模型服务的 Key 与 PostgreSQL 连接信息
python report_service.py   # 监听 0.0.0.0:8000
```

- 大模型服务商由 `report.py` 中的 `service_provider` 选择（`qwen` / `hot` / `tianyi`），默认 `qwen`，只需配置 `DASHSCOPE_API_KEY`。`hot` 和 `tianyi` 路由没有覆盖全部模型别名，切换前请先阅读原理讲解。
- 每次请求的入参和响应会写入 PostgreSQL 表 `request_logs`（首次运行自动建表）；数据库不可用时追加写入本地 `request_fallback.log`。这些记录包含患者问诊内容，已被 `.gitignore` 排除，请勿外传。
- 生产部署请按 [部署教程](docs/deploy.html) 操作；[部署文档.md](部署文档.md) 是早期 nohup 方式的旧流程，仅作参考。

## 文件说明

| 文件 | 说明 |
|---|---|
| `report_service.py` | FastAPI 服务入口 |
| `report.py` | 问诊题目生成与各类报告的提示词、并发调度 |
| `config.py` | 多家大模型调用封装、环境变量读取、五脏功能说明 |
| `request_logger.py` | 请求日志（PostgreSQL + 本地兜底文件） |
| `tcm_report.py` | 早期 Flask 版报告服务 |
| `diagnose.py` | 早期多轮问诊服务（Flask），依赖 Neo4j 穴位知识图谱、FAISS 知识库、BianQue 模型和未入库的 `utils.py`，仓库内无法直接运行 |
| `predict.py` / `predict2.py` / `calculate_acc.py` | 多模型证型预测评测脚本，依赖未入库的临床数据集 |
| `chat.py` / `test.py` / `ttest.py` | 接口与模型调试脚本 |
| `*.json` | 各接口的输出样例（由测试数据生成） |
| `docs/` | 部署教程、原理讲解页面及 SVG 图示 |
