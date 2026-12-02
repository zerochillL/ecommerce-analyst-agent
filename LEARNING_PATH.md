# 学习提纲与 Stage 1 保姆级教程

> 目标：不是“看懂每一行”，而是能自己跑、能讲清数据流、能改一个小东西。
> 建议每天 2 小时，Stage 1 约 2.5–3 小时。

---

## 一、学习提纲（7–9 天）

| 阶段 | 主题 | 你要能回答的问题 | 时间 |
|---|---|---|---|
| 0 | 定位与边界 | 这个项目哪些是 OpenHarness 的，哪些是我写的？ | 0.5 天 |
| 1 | 跑通端到端 | 一个问题从输入到 SQL、图表、答案，经过哪些文件？ | 1 天 |
| 2 | Harness 与工具调用 | Agent Loop 怎么转？工具 schema 从哪来？权限在哪检查？ | 2 天 |
| 3 | 业务语义与 Skill | 为什么要有 `sales` 视图？Skill 和 Tool 的区别？ | 1 天 |
| 4 | 评测 | execution accuracy 怎么算？为什么不能比 SQL 字符串？ | 1–2 天 |
| 5 | MCP 与 UI | MCP 和 function calling 的区别？Streamlit 怎么接 Agent？ | 1 天 |
| 6 | 扩展与上线 | 怎么加一个新工具/新问题？怎么部署？ | 1–2 天 |

### 每个阶段的产出

- Stage 0：一页“项目边界”笔记（哪些是上游、哪些是原创）。
- Stage 1：能独立跑 CLI、Streamlit、3 题评测，并能画出一张数据流图。
- Stage 2：能讲清 `BaseTool` → `ToolRegistry` → `QueryEngine` 的调用链。
- Stage 3：能改一个指标口径，并解释对结果的影响。
- Stage 4：能新增 1 道评测题，并解释它为什么通过/失败。
- Stage 5：能启动 MCP server，能改 Streamlit 的一个交互。
- Stage 6：能加一个新工具，更新 README，重新发版。

---

## 二、Stage 1：跑通端到端（2.5–3 小时）

### 本阶段目标

1. 用 CLI 问出一个 GMV 数字。
2. 用 `smoke_runtime.py` 看到工具调用过程。
3. 用 Streamlit 问 3 个问题，看到 SQL 和图表。
4. 跑 3 题评测，读懂 `eval/report.md`。
5. 画出数据流图，写 5 行笔记。

### 开始前：打开 PowerShell

按 `Win + X` → 选“终端”或“Windows PowerShell”。

所有命令都在项目根目录执行：

```powershell
Set-Location "D:\Users\Lh\Documents\deepseek-harness\default-workspace\ecommerce-agent"
```

设置 OpenHarness 的项目配置目录（每个新窗口都要设一次）：

```powershell
$env:OPENHARNESS_CONFIG_DIR = "$PWD\.openharness"
```

检查 Python 和数据库：

```powershell
.\.venv\Scripts\python.exe --version
Test-Path data\retail.duckdb
```

应该看到 `Python 3.12.16` 和 `True`。如果是 `False`，先跑：

```powershell
.\.venv\Scripts\python.exe scripts\build_db.py
```

---

### 步骤 1：读 README（15 分钟）

打开仓库首页或本地 `README.md`，只读这四段：

1. 开头的架构图：User → Streamlit → OpenHarness → Tools → DuckDB。
2. Quickstart：知道启动需要哪几步。
3. Evaluation：知道 50 题、86% 是怎么来的，以及 baseline 78% 的对比。
4. Design decisions：知道为什么用 `sales` 视图、为什么做 AST 校验。

读完后，在笔记里写三个问题，例如：

- `sales` 视图和 `transactions` 表有什么区别？
- `duckdb_query` 的 SQL 是谁写的？
- 评测为什么要执行 SQL，而不是比字符串？

> 这三个问题就是 Stage 2–4 的入口，不用现在回答。

---

### 步骤 2：看目录（10 分钟）

```powershell
Get-ChildItem
Get-ChildItem .openharness\plugins\ecommerce-tools\tools
```

你只需要先认识 7 个路径：

| 路径 | 作用 |
|---|---|
| `README.md` | 项目说明 |
| `src/agent_runner.py` | 把 OpenHarness 跑起来，收集事件 |
| `.openharness/plugins/.../duckdb_query.py` | 查库工具 |
| `.openharness/skills/ecommerce-analyst/SKILL.md` | 业务口径 |
| `eval/questions.jsonl` | 50 道题 |
| `eval/run_eval.py` | 评测脚本 |
| `ui/streamlit_app.py` | 网页 demo |

---

### 步骤 3：用 CLI 问一个 GMV（15 分钟）

先把 `.env` 读进当前 PowerShell（不会显示 key）：

```powershell
Get-Content .env | ForEach-Object {
  if ($_ -match '^\s*([^#=]+)=(.*)$') {
    Set-Item "env:$($matches[1].Trim())" $matches[2].Trim()
  }
}
```

然后运行：

```powershell
.\.venv\Scripts\openh.exe -p "2011 年总 GMV 是多少？" -m deepseek-chat --api-format openai --permission-mode auto
```

你应该看到类似：

```
2011 年 GMV 约 9,842,956.40 GBP...
```

**观察点：**

- 它有没有先加载 skill？
- 它有没有调用 `duckdb_query`？
- 它有没有用 `sales` 视图？

如果 CLI 输出看不到工具调用，下一步用脚本看。

---

### 步骤 4：看一次完整工具调用（20 分钟）

运行：

```powershell
.\.venv\Scripts\python.exe scripts\smoke_runtime.py
```

它会打印：

```
[TOOL START] skill {'name': 'ecommerce-analyst'}
[TOOL END] skill ...
[TOOL START] duckdb_query {'sql': "...FROM sales..."}
[TOOL END] duckdb_query ...
[ANSWER] **结论：9,842,956.40 GBP** ...
```

**这是整个项目最重要的一段输出。** 它证明了：

1. 模型先加载业务 Skill；
2. 模型自己写 SQL；
3. Harness 执行工具并把结果回灌；
4. 模型最后生成答案。

在笔记里画出这条链：

```
问题 → OpenHarness → skill → duckdb_query → DuckDB → 答案
```

---

### 步骤 5：打开 Streamlit（25 分钟）

```powershell
.\.venv\Scripts\python.exe -m streamlit run ui\streamlit_app.py
```

浏览器打开：

```
http://127.0.0.1:8501
```

依次问这 3 个问题（可以直接点侧边栏按钮）：

1. `2011 年总 GMV 是多少？`
2. `近 12 个月每月 GMV 趋势，画折线图。`
3. `取消单占比和退款率是多少？`

每个回答下面点开 **“查看工具调用”**，看：

- `duckdb_query` 的 `sql` 字段；
- `make_chart` 的 `x`、`y`、`chart_type`；
- 工具返回的 `row_count`。

**观察点：**

- 趋势题有没有调用 `make_chart`？
- 退款率题用的是 `transactions` 还是 `sales`？
- 图表是不是 Plotly 渲染的？

---

### 步骤 6：跑 3 题评测（20 分钟）

保持 Streamlit 运行，另开一个 PowerShell 窗口：

```powershell
Set-Location "D:\Users\Lh\Documents\deepseek-harness\default-workspace\ecommerce-agent"
$env:OPENHARNESS_CONFIG_DIR = "$PWD\.openharness"
.\.venv\Scripts\python.exe eval\run_eval.py --limit 3
```

预期：

```
[01/3] q01 PASS ...
[02/3] q02 PASS ...
[03/3] q03 PASS ...
```

然后打开：

```powershell
Get-Content eval\report.md -TotalCount 30
```

看三件事：

1. `Execution accuracy` 是多少；
2. `By category` 里每类多少题；
3. `Failures` 里失败题的 predicted SQL。

**注意：** 评测不是看模型回答的文字，而是把 gold SQL 和 predicted SQL 都执行一遍，比较结果集。

---

### 步骤 7：读 4 个关键文件（45 分钟）

不要从头读到尾，带着问题读。

#### 7.1 `src/agent_runner.py`

只看 `run_agent` 函数：

- `build_runtime(...)` 做了什么？
- `async for event in bundle.engine.submit_message(question)` 收到哪几种事件？
- `AssistantTextDelta`、`ToolExecutionStarted`、`ToolExecutionCompleted` 分别怎么处理？
- 为什么 `ToolExecutionStarted` 时要 `text.clear()`？

#### 7.2 `duckdb_query.py`

只看三处：

- `DuckDBQueryInput`：参数 schema 怎么定义。
- `_validate`：哪几层防护（单条、SELECT、文件函数、LIMIT）。
- `_run`：怎么用 `read_only=True` 连接、怎么返回 JSON。

#### 7.3 `SKILL.md`

只看：

- `sales` 视图的定义；
- GMV / 退款率 / 活跃客户的口径；
- 输出格式。

#### 7.4 `eval/run_eval.py`

只看：

- `frames_equal`：为什么忽略行顺序、怎么处理数值容差；
- `extract_sql`：从哪个工具事件里拿 SQL；
- `write_report`：指标怎么汇总。

---

### 步骤 8：动手改一个小东西（30 分钟）

选一个做，做完改回来。

#### 练习 A（最简单）：加一个示例问题

打开 `ui/streamlit_app.py`，在 `EXAMPLES` 列表里加一行：

```python
"2011 年英国市场的 GMV 是多少？",
```

保存，刷新浏览器，侧边栏应该多一个按钮。

#### 练习 B（更接近评测）：加一道评测题

1. 打开 `eval/questions.jsonl`，在最后加一行 JSON：

```json
{"id":"q51","category":"aggregation","question":"2011 年英国 GMV 是多少？","sql":"SELECT round(sum(revenue),2) AS gmv FROM sales WHERE invoice_date >= DATE '2011-01-01' AND invoice_date < DATE '2012-01-01' AND country = 'United Kingdom'"}
```

2. 运行：

```powershell
.\.venv\Scripts\python.exe eval\run_eval.py --start 50 --limit 1
```

3. 看 `eval/report.md` 里有没有 q51。

> 注意：`--start 50` 表示从第 51 题开始；这是为了只跑新增题。

---

### 步骤 9：写 5 行笔记（10 分钟）

用记事本或 Obsidian 写：

```
1. 数据流：问题 → OpenHarness → skill → duckdb_query → DuckDB → 答案
2. 工具三要素：name / description / input_model
3. GMV 口径：sales 视图，排除取消/退货/零负价格
4. 评测：执行 gold SQL 和 predicted SQL，比较结果集
5. 我还不懂：______
```

第 5 行必须写。Stage 2 就从这里开始。

---

## 三、Stage 1 验收清单

- [ ] 我能独立启动 PowerShell 并设置 `OPENHARNESS_CONFIG_DIR`
- [ ] 我能用 CLI 问出 2011 GMV
- [ ] 我能用 `smoke_runtime.py` 看到 skill 和 duckdb_query 两次工具调用
- [ ] 我能打开 Streamlit 并看到 SQL + 图表
- [ ] 我能跑 3 题评测并读懂 report
- [ ] 我能说出 `sales` 和 `transactions` 的区别
- [ ] 我改过一个小东西并恢复
- [ ] 我写了 5 行笔记

## 四、常见错误

| 现象 | 原因 | 处理 |
|---|---|---|
| Agent 不调用 `duckdb_query`，去跑 bash | 没设 `OPENHARNESS_CONFIG_DIR` | 重设后重开命令 |
| `database not found` | 没建库 | `python scripts/build_db.py` |
| 401/404 | `.env` key 或模型名不对 | 检查 `OPENAI_*` |
| `Activate.ps1` 不能运行 | 执行策略 | 不要激活，直接用 `.venv\Scripts\python.exe` |
| 8501 端口占用 | 已有 Streamlit | `--server.port 8502` |
| 评测很慢/超时 | 模型 API 网络 | 重跑，或 `--limit 3` 先验证 |
