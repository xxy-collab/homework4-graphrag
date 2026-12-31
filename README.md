# 深见 SeekGraph · 深市 A 股行业与概念板块关联分析

**专业综合实践 · 实验四** ｜ 面向实际业务场景的 GraphRAG 智能应用系统设计与实现

**[下载完整工程（ZIP）](homework4-graphrag.zip)** · [实验报告 PDF](实验报告.pdf) · [Word 版](实验报告.docx) · [报告正文](实验报告.md) · [69 秒操作视频](深见操作演示.mp4) · [测试汇总](audit.json) · [复现说明](#复现实验)

**比亚迪和宁德时代都涉及储能，能据此判断两家公司有供货关系吗？** 深见在 TuGraph 中找到共同主题“储能”，并用两家公司各自披露的年报解释这条关联。现有材料没有证明双方交易，系统对供货问题拒答。这个案例贯穿数据整理、建图、检索、生成和验证全过程。

| 实验要求 | 实现与结果 | 可核查材料 |
|---|---|---|
| 1. 领域数据资源 | 2,906 条公司记录、17 家公司年度披露、18 个概念 | [来源与样例](数据来源.md) · [年报标注](reports.json) |
| 2. 知识图谱构建、TuGraph、问题理解与检索 | 7 类节点、7 类关系，3,242 个节点、9,071 条边。12 种 Cypher 中 7 种为多跳查询 | [Schema](schema.json) · [回读](remote.json) · [查询及样例结果](checks.json) |
| 3. GraphRAG 检索增强生成 | 识别企业，查询共同主题，回查报告页，将图事实和编号证据交给 Qwen 生成解释 | [问答实现](qa.py) · [三题无缓存生成记录](generation.json) |
| 4. 前后端一体化 | Vue 3、ECharts 与 FastAPI 实现场景 C、E、F，支持追问、溯源、拒答与路径分析 | [前端](homework4-graphrag.zip) · [接口](app.py) · [操作截图](homework4-graphrag.zip) |

![研究总览中的公司规模、主题网络与地区分布](overview.png)

## 1　领域数据与业务边界

使用者可以按地区和行业筛选企业，再用年度披露核查企业与产业主题的联系。公司清单反映基础属性，年报支持具体业务判断。二者的时间和覆盖范围不同。

- **公司清单**取自[深交所股票列表](https://www.szse.cn/market/product/stock/list/)，快照日期为 2026 年 12 月 30 日。主板 1,493 家、创业板 1,413 家。原始文件摘要见[构建统计](stats.json)。
- **概念证据**来自 17 家公司的 2025 年年度报告或摘要。逐页记录公司代码、标题、页码、原文链接、事实概括和主题。没有用模拟企业补齐样本。
- **使用范围**为公司资料查询和已核验业务关联。未标注不代表企业没有该业务。系统不提供实时行情、投资建议或交易推断。

**操作**　在首页搜索 `002594` 并按回车，核对清单第 1091 行及年报第 26 页。

![比亚迪详情及原始资料入口](detail.png)

## 2　从原始资料到 TuGraph

### 2.1　Schema、抽取与融合

```mermaid
graph LR
  C[Company 公司] -->|IN_SECTOR| I[Industry 行业]
  C -->|ON_BOARD| B[Board 上市板块]
  C -->|LOCATED| L[City 城市]
  L -->|IN_REGION| P[Region 地区]
  C -->|DISCLOSES| R[Report 年报]
  R -->|COVERS| T[Theme 产业概念]
  C -->|INVOLVES| T
```

1. [构建脚本](build.py)按清单列名抽取基础字段，保留六位证券代码及原始行号。对简称统一全半角并清理空白，用省份和城市组合区分同名地点。
2. 以证券代码融合清单和人工标注的报告。公司直接连到概念，便于求交集。公司经年报再连到概念，便于追溯依据。上市板块和业务主题分别建模。
3. 校验代码唯一性、字段完整性和边端点。相同类型与主键的节点必须属性一致，关系按类型和端点去重。输出 7 张节点表与 7 张关系表。

### 2.2　存储、查询与图遍历

[TuGraph 导入程序](graph.py)通过 Bolt 新建独立子图、定义顶点主键和边约束，再分批写入。读回时逐字段核对节点、逐对核对关系端点。全部 3,242 个节点与 9,071 条边均与导出数据一致。清单属性与主题索引另有本地副本，便于界面筛选和冲突检查。

**操作**　打开「数据与证据」检查分类计数，再点击报告标题跳至材料页。

![节点、关系和年报索引](data.png)

### 2.3　问题理解与受限 Text2Cypher

输入“比亚迪和宁德时代有哪些共同概念？”后，词典将简称解析为 `002594` 和 `300750`。“共同概念”触发双公司交集模板。系统限制可执行的图查询结构，用户文字不会直接成为 Cypher。大模型负责后续解释，当前问题解析使用规则和实体词典。

```cypher
MATCH (a:Company {uid:"002594"})-[:INVOLVES]->(t:Theme)
      <-[:INVOLVES]-(b:Company {uid:"300750"})
RETURN t.name AS name;
```

返回一行“储能”。随后按两家公司的代码分别回查披露。下面是比亚迪对应的语句。

```cypher
MATCH (c:Company {uid:"002594"})-[:DISCLOSES]->(d:Report)-[:COVERS]->(t:Theme)
RETURN d.name AS title, d.url AS url, d.evidence AS evidence, t.name AS theme;
```

**操作**　在「智能问答」点击共同概念示例，展开「查看检索语句」。可对照 [12 种查询](examples.cypher)和[测试实际执行语句](queries.cypher)。

![从问答页面查看实际 Cypher](cypher.png)

## 3　GraphRAG 如何生成可追溯的解释

```mermaid
flowchart TD
  A[自然语言问题与上一轮公司代码] --> B[识别实体并选择查询模板]
  B --> C[TuGraph 检索关系、路径与报告]
  C --> D{与清单和标注一致且有依据吗}
  D -->|否| E[提示冲突或拒答]
  D -->|是| F[图检索结论与编号证据]
  F --> G[本机 Qwen2.5 3B 生成解释]
  G --> H[检查数字、公司、主题和名单遗漏]
  F --> I[显示图结论与来源]
  H --> I
```

### 一条可复核的问答

| 环节 | 本次运行结果 |
|---|---|
| 图检索 | 比亚迪 → 储能 ← 宁德时代。两家公司都通过报告连接到同一主题 |
| 证据 2 | [比亚迪年报第 26 页](https://disc.static.szse.cn/download/disc/disk03/finalpage/2026-03-28/f5cdbdbf-b138-4e83-8c6d-5a7eecb9e670.PDF#page=26)披露沙特电网侧储能项目开始交付 |
| 证据 4 | [宁德时代年报第 22 页](https://disc.static.szse.cn/download/disc/disk03/finalpage/2026-03-10/f019f96b-b960-410b-b88f-08838a36d81b.PDF#page=22)披露储能电池销售与系统交付 |
| 上下文组织 | 原问题、图检索结论、两条清单记录和两条年报证据按编号组成提示。一般问题最多送入前 5 条证据 |
| 模型原始解释 | “比亚迪和宁德时代的共同概念是储能，这从宁德时代披露的储能电池销售和储能系统交付中可以体现。” |
| 回答校验 | 核对数字、实体和主题，程序补充比亚迪 [2]、宁德时代 [4]。可点击来源核查原文 |

[本次生成记录的第一题](generation.json)保存问题、代码、查询、证据和生成文本。无缓存运行耗时 95.9 秒。网页先展示图结果，再补充解释。只有问题、结论和来源均匹配时才复用缓存，页面会显示缓存状态。模型不可用时保留检索结果。

![图检索结论、模型解释与各条年报来源](chat.png)

### 如何现场验证模型确实使用了图证据

确认当前引擎为 TuGraph，并启动本机模型。在作业目录激活虚拟环境后执行以下只读实验。第一遍只查图，第二遍关闭生成缓存，打印交给模型的证据与模型原文。执行过程不会覆盖报告中的测试记录。

```bash
python - <<'PY'
from backend.graph import online
from backend.qa import ask
db = online()
q = "比亚迪和宁德时代有哪些共同概念？"
try:
    facts = ask(db, q, generate=False)
    print(db.name, facts["answer"], facts["cypher"])
    result = ask(db, q, generate=True, use_cache=False)
    assert facts["answer"] == result["answer"] and facts["refs"] == result["refs"]
    for i, r in enumerate(result["refs"][:5], 1):
        print(i, r["evidence"], r["url"])
    print(result["model"], result.get("raw"), result["alerts"])
    assert result.get("raw"), "本次没有通过校验的模型解释，请检查本地模型服务和提示"
finally:
    db.close()
PY
```

## 4　前后端与三项场景约束

Vue 3 管理搜索、问答与历史会话，ECharts 绘制子图。FastAPI 的 `/api/data` 读取索引，`/api/ask` 处理问答，`/api/path` 返回路径和相似度。浏览器通过后端访问 TuGraph 与本机推理服务。

### C　对话式工作台

问“哪些公司涉及储能？”得到 7 家，再问“其中哪些在安徽？”得到国轩高科和阳光电源。后端将上一轮代码集合与安徽企业取交集。会话保存在当前浏览器，刷新后可继续。大集合最多保留 50 家供追问。

### E　高可信问答

在储能题中，模型只提及 7 家中的 2 家。界面显示遗漏提醒并保留完整名单与对应来源。另问“比亚迪给宁德时代供货吗？”时，系统因没有交易证据而拒答。

![模型名单不完整时的警告、图检索结果与证据编号](coverage.png)

### F　多条件筛选与复杂关联分析

在「公司筛选」同时选储能和动力电池，返回国轩高科、欣旺达、先导智能。先导智能涉及生产与检测设备，同属一个主题仍需区分其业务角色。

![两个主题的交集](filter.png)

在「关联分析」选择比亚迪与宁德时代。系统从 TuGraph 读取公司与概念的边，在内存中用广度优先搜索找最短路径。两家公司共享储能，主题并集为储能、新能源汽车、换电，Jaccard 相似度为 1/3。该数值描述标签重合程度。可在问答中询问两家公司的最短路径并查看解释。

![最短路径与相似企业](path.png)

在「图谱探索」选择储能，点击蓝色企业查看详情，点击绿色主题切换观察范围。

![储能主题关联子图](graph.png)

## 5　测试、误差与结论

| 检查 | 实测结果 | 评价边界 |
|---|---|---|
| [固定问题](evaluation.json) | 20 道基础、10 道概念、10 道多跳、5 道追问、5 道拒答，共 50/50 通过 | 追问比对代码集合，其余检查关键词。测试集参与过调试 |
| [跨引擎复核](audit.json) | TuGraph 与 Kùzu 的结论、引用、代码和警告逐题一致 | 检索与拒答耗时中位数 0.41 秒，不含模型生成 |
| [证据复核](evidence_check.json) | 18 个概念的公司集合均匹配标注，6 个额外越界问题均拒答 | 清单行号异常与年报证据缺失均触发拦截，故障只在内存模拟 |
| [无缓存模型抽测](generation.json) | 三题分别耗时 95.9、114.3、92.1 秒，原文提及 5/10 家次 | 程序为 10/10 家次关联年报，编号由程序补充。50 道检索题的通过率不能当作生成准确率 |

**结论**　图谱支持核查共同业务与关联路径，交易判断仍需独立证据。17 家年度披露只覆盖清单约 0.58%。下一步应扩大年报样本，并由不同标注者在未参与开发的公司上复核遗漏和误判。

## 复现实验

请下载上方的 **[完整工程](homework4-graphrag.zip)**，解压后进入 `homework4-graphrag/作业四/`。仓库首页单独列出报告、截图和关键代码以便阅读。运行请使用压缩包里的目录结构，完整前端、后端、测试、模型服务及配置样例均在其中。


### 本机使用

在原工作目录执行 `bash start.command`。打开 http://127.0.0.1:8764/ 。若原进程已在服务，直接访问即可。按 Control+C 结束前台服务。首次启动模型加载时可先查图谱。模型未启动时只显示证据检索或标注缓存的既有结果。问答历史仅存当前浏览器。

### 从提交包重建

使用 Python 3.11，以下命令在解压后的作业四目录运行。先按[数据说明](数据来源.md)准备清单，按[本地模型说明](模型安装.md)准备运行时。包含已构建的前端，可直接使用。

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m scripts.build
python -m backend.graph
python -m scripts.checks
python -m scripts.evaluate
bash start.command
```

如需修改界面，安装 Node 22 及 pnpm，进入 frontend 后运行 `pnpm install --frozen-lockfile` 和 `pnpm run build`。Vue 3、TypeScript、Vite、ECharts、Lucide 用于界面。FastAPI、Uvicorn 提供接口，openpyxl 读取清单，Neo4j Python 驱动仅用作 Bolt 协议客户端。问答采用实体词典和受限 Cypher 模板，图算法在查询结果上运行，Qwen2.5-3B-Instruct 经 llama-cpp-python 生成解释。代码和文档制作使用了 AI 辅助，数据来自公开文件。

### TuGraph 独立子图

将 .env.example 的连接参数填入本地 .env，将 GRAPH_ENGINE 设为 tugraph，配置现有 TuGraph 的 Bolt 地址、用户、密码及独立的 seekgraph_ 前缀子图名，不要提交此文件。推荐在可信网络连接。激活虚拟环境后执行以下命令。新建需要建图权限，脚本拒绝覆盖已有图，导入中断时核对后换新图名。已有完整子图跳过 --create。

```bash
python -m backend.db
python -m backend.graph --create
python -m backend.graph --verify
python -m backend.graph  # 生成 Kùzu 对照计数
export GRAPH_ENGINE=tugraph
python -m scripts.checks
python -m scripts.evaluate
python -m scripts.audit
python -m scripts.evidence_check  # 使用随包提供的三题生成记录和对应快照
bash start.command
```

请先停止旧的本地工作台。TuGraph 模式连接失败会直接停止，不自动切换。验证记录写入 results/remote.json。查询样例和冲突测试见 results/checks.json。引擎选择只影响查询，清单及证据索引保留本地副本。服务只绑定本机，不面向公网。

### 复核路径

- backend/graph.py 负责 Schema、批量导入、全量比对和 BFS。data/examples.cypher 提供 12 个不同查询。data/queries.cypher 为测试产生的具体语句。
- scripts/evaluate.py 默认只核对 50 道检索与拒答。设置 FULL_LLM=1 可逐题调用生成流程。scripts/model_test.py 用于复测三条代表题，按 GRAPH_ENGINE 选择数据库，并绕过模型缓存。复测会覆盖 results/generation.json，请先备份。
- GET /api/data 返回基础索引；GET /api/path?a=002594&b=300750 返回路径和相似度。POST /api/ask 接收 q、可选 codes 和 generate。/docs 提供接口文档。用户输入不直接执行为 Cypher。
