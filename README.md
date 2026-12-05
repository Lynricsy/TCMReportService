# TCMReportService · 中医 AI 问诊分析服务

根据面诊、舌诊、脉象等检查结论自动生成问诊题目；患者作答后，结合问、望（面/舌）、切（脉）四项结论，由大模型生成中医诊断报告：体质辨识、五脏风险、8 类疾病风险评估、四季调养方案等。

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/readme/architecture-dark.png">
  <img src="docs/images/readme/architecture.png" width="960" alt="系统总览：调用方经 FastAPI 接口进入 report.py 组装提示词，并发调用 config.py 路由到的大模型，并由 request_logger 记录请求">
</picture>

服务没有训练自己的医学模型，做的是三件事：把四诊结论整理成一段规范的病历文本；用一组按中医框架编写的提示词，让通用大模型逐项作答；再把回答解析成前端可以直接渲染的 JSON。

## 文档

- [部署教程](docs/deploy.html)：从空服务器到 systemd 常驻服务，含自检、Nginx、更新与回滚、常见问题。
- [原理讲解](docs/principle.html)：下方图解的完整版，另含各接口返回结构与已知局限。

两份文档是带图示的 HTML 页面，克隆仓库后用浏览器直接打开 `docs/` 下的文件即可阅读。下面的图解是同一套图示的高清 PNG，跟随 GitHub 的浅色或深色主题切换。

## 原理图解

### 两阶段工作流

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/readme/workflow-dark.png">
  <img src="docs/images/readme/workflow.png" width="960" alt="两阶段工作流：先根据面诊、舌诊、脉象生成问诊题，患者作答后再把四项结论交给报告接口">
</picture>

望诊、切诊结论由设备或医生先给出；`/get_question` 据此生成 8 道问诊题，专问检查结果里看不出的睡眠、胃口、情绪等。患者作答后，前端把“题目 + 所选答案”拼成问诊结论 `answer`，连同面、舌、脉三项交给各报告接口。

### 输入规整

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/readme/assemble-input-dark.png">
  <img src="docs/images/readme/assemble-input.png" width="960" alt="输入规整：assemble_input 把四个字段规整成四行病历文本，脉象按左右手和寸关尺展开">
</picture>

`assemble_input` 把设备的机器格式翻译成病历：下划线换成逗号，脉象用 `*` 分左右手、三段依次对应寸关尺，值为 `"None"` 的字段整行省略。这段文本是所有提示词共用的开头。

### 问诊题生成

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/readme/question-generation-dark.png">
  <img src="docs/images/readme/question-generation.png" width="960" alt="问诊题生成：单选题、多选题、性别相关题三路并发，合并为一个 JSON">
</picture>

三类题目由三个函数用线程池同时生成。提示词要求：不重复检查结果已有的内容、每题只留一个表示“正常”的选项、选项不带序号；“12 岁及以下不问性别相关题”由代码保证。

### 报告生成

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/readme/report-fanout-dark.png">
  <img src="docs/images/readme/report-fanout.png" width="960" alt="报告生成：get_solution 并发 11 路、risk_analysis 8 路、organ_analysis 5 路模型调用">
</picture>

一份报告拆成多个小任务，每个任务只回答一个问题，提示词结构都是“病历文本 + 任务说明 + 输出格式”。小任务并发请求，总耗时约等于最慢的一路；风险类结果统一为高风险、中度风险、轻度风险、无风险四级。

### 模型路由

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/readme/model-routing-dark.png">
  <img src="docs/images/readme/model-routing.png" width="960" alt="模型路由：七个模型别名在默认 service_provider = qwen 下映射到 qwen-max-latest 与 qwen-turbo-latest">
</picture>

`report.py` 只写模型别名，`config.py` 的 `LLM_ROUTES` 为 `qwen`（默认）、`hot`、`tianyi` 三个服务商各列出全部别名对应的调用函数，换服务商不用改业务代码。别名沿用早期按厂商的命名，默认路由下 `doubao`、`ds`、`dsr` 实际都走 `qwen-max-latest`。

### 容错与留痕

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/readme/robustness-dark.png">
  <img src="docs/images/readme/robustness.png" width="960" alt="容错与留痕：模型回复先取代码块再解析，失败则退回原文；请求写入 PostgreSQL，失败时写本地文件">
</picture>

`parse_markdown_json` 取出代码块（没有就用全文），从第一个 `{` 或 `[` 解析，失败时还原转义引号再试，都不行就退回模型原文，接口照常返回。每次请求的入参和响应写入 PostgreSQL，数据库不可用时写入 `request_fallback.log`，这些记录含患者问诊原文。

## 部署速览

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/readme/deploy-topology-dark.png">
  <img src="docs/images/readme/deploy-topology.png" width="960" alt="部署全景：systemd 托管 uvicorn 服务，可选 Nginx 与 PostgreSQL，出站调用阿里云百炼">
</picture>

最小部署只需一台 Linux 服务器和一个阿里云百炼 API Key；Nginx、PostgreSQL 均为可选。新版本先在 9000 端口试跑，自检通过再重启正式服务：

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/readme/release-flow-dark.png">
  <img src="docs/images/readme/release-flow.png" width="960" alt="更新与回滚：拉取代码、9000 端口试跑、接口自检、重启正式服务、观察日志，出问题检出上一个提交">
</picture>

完整命令见 [部署教程](docs/deploy.html)。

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

- 大模型服务商由 `report.py` 中的 `service_provider` 选择（`qwen` / `hot` / `tianyi`），默认 `qwen`，只需配置 `DASHSCOPE_API_KEY`；`hot` 下 qwen 系别名仍走百炼，需同时保留该 Key。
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
| `docs/` | 部署教程、原理讲解页面；`docs/images/*.svg` 为图示源文件，`docs/images/readme/` 为 README 用的 2 倍分辨率 PNG（浅色、深色各一套） |
