# skill-my-fund-manager
**Start here / 从这里开始** · [⚡ Quickstart / 30 秒上手](#quickstart) · [English](#english) · [Download ZIP / 下载](https://github.com/xiaciyiding24/skill-my-fund-manager/releases/latest/download/skill-my-fund-manager.zip) · [All 29 Skills / 全部合集](https://github.com/xiaciyiding24/xiaciyiding24)

<a id="top"></a>

![封面：基金经理风格复刻 — My Fund Manager](assets/cover.png)

> **基金经理风格复刻 · My Fund Manager**
>
> 把基金经理的公开披露变成可复用的研究档案：99 位经理的现成画像、4,418 人的公募索引，以及从名单维护、公开数据抓取、风格蒸馏到量化对比与 Excel 导出的本地工作流。
>
> **Turn public fund disclosures into a working research file:** 99 curated manager profiles, a 4,418-person public-fund index, and a local workflow for roster management, public-data fetching, style distillation, comparison and Excel export.

**导航 / Nav**：[⚡ 30 秒上手](#quickstart) · [English 完整文档](#english) · [⬇️ Download ZIP](https://github.com/xiaciyiding24/skill-my-fund-manager/releases/latest/download/skill-my-fund-manager.zip) · [全部技能 / Skill hub](https://github.com/xiaciyiding24/xiaciyiding24)

**👉 不想先读文档？把仓库链接发给你的 Agent，或直接[下载最新版 ZIP](https://github.com/xiaciyiding24/skill-my-fund-manager/releases/latest/download/skill-my-fund-manager.zip)。**

**版本**：6.3.0 · **运行方式**：本地 Python 脚本 + 可选只读 MCP Server

<a id="quickstart"></a>
## ⚡ 30 秒上手 · 30-second quickstart

**让 Agent 自己装（推荐）**：把下面这段话复制给支持 `SKILL.md` 的 Agent：

> 帮我安装这个技能：https://github.com/xiaciyiding24/skill-my-fund-manager 。请先阅读根目录的 SKILL.md；安装后先用内置画像介绍张坤的投资风格，再演示如何把经理加入名单、抓取最新重仓并导出表格。

**Let your agent install it (recommended)** — paste this to an Agent that supports SKILL.md:

> Install this skill: https://github.com/xiaciyiding24/skill-my-fund-manager . Read SKILL.md first. Then introduce Zhang Kun's investment style from the built-in profile, and show me how to add a manager to my roster, fetch the latest holdings, and export a table.

**下载 / Download:**

[![Download ZIP](https://img.shields.io/badge/Download_ZIP-2ea44f?style=for-the-badge&logo=github&logoColor=white)](https://github.com/xiaciyiding24/skill-my-fund-manager/releases/latest/download/skill-my-fund-manager.zip) [![全部技能 / Skill hub](https://img.shields.io/badge/全部技能-Skill_Hub-24292f?style=for-the-badge)](https://github.com/xiaciyiding24/xiaciyiding24)

⭐ [喜欢就点个 Star / Star this repo](https://github.com/xiaciyiding24/skill-my-fund-manager/stargazers) — 你的 Star 会帮助更多人发现这个 Skill。/ Your star helps more people discover it.

**手动安装 / Manual install：**

```bash
# 一条命令安装（推荐，自动识别 SKILL.md）/ one-command install via skills CLI
npx skills@latest add xiaciyiding24/skill-my-fund-manager
# 或者 / or clone the repo
git clone https://github.com/xiaciyiding24/skill-my-fund-manager.git
cd skill-my-fund-manager
python scripts/famous_manager_importer.py knowledge 张坤
python scripts/mcp_server.py --check
```

**环境 / Requirements**：Python 3.9+（Windows 本机以 3.13.15 验证） · 无需 API Key · 无必需第三方依赖（`requests` 可选，缺失时回退 `urllib`；`openpyxl` 可选，缺失时导出回退 CSV） · 仅实时抓取需要联网。示例使用 `python`；若系统只有 `python3`，替换命令前缀即可。把整个 `skill-my-fund-manager/` 目录作为 Skill 加载，所有命令都在该目录执行。

---

## 它适合谁

- **投研与财富管理从业者**：集中整理关注的经理名单、公开持仓、业绩与季报，按同一套指标并排比较 2–4 位经理。
- **用 Agent 做研究的人**：可以用自然语言启动流程，也可以直接运行 CLI；`SKILL.md` 规定数据时点、字段路径和边界，避免只凭功能名猜测结果。
- **投教创作者与学习者**：按四维画像与能力字段拆解经理方法论，用第一人称风格模拟辅助表达；模拟内容需明确标注，不代表经理本人。

## 它能做什么

- **内置画像**：**99 位**知名经理，当前构成为 `公募明星 32 / 私募百亿 20 / QDII海外 15 / 当红经理 32`，数据截至 **2026-09-16**。每位含投资风格、投资目标、代表性重仓、标志性话术四维画像，以及 13 项能力 / 话术字段；导入后写入档案的 `seed_knowledge`。
- **搜索与名单**：内置 **4,418** 位公募基金经理索引（东方财富公开数据，缓存于 **2026-12-08**，7 天缓存），可按姓名、产品、公司搜索；私募可通过 AMAC 公开产品信息检索。名单最多 **100 人**。
- **公开数据抓取**：经理 / 单基金十大重仓、投资策略与范围、最新定期报告、基金公告、单基金 / 经理维度业绩。查询与写盘分开：`fetch_*` 脚本用于查询，`monthly_updater.py update_one` 负责写入档案。
- **风格蒸馏**：无种子时由零依赖规则生成第一人称档案；有种子时规则引擎融合画像（输出标记 `rules+seed`）。需要 LLM 时走 `task → Agent 返回 JSON → apply`；`auto` 当前等价 `rules`，不会自动调用对话 LLM。
- **量化研究**：言论指纹、观点时序 / 立场漂移、问答记忆检索；能力评分、简化 Brinson 归因、风险指标、6 维风格雷达、风格漂移 / 相似聚类、季度调仓快照，以及 2–4 位经理并排对比。
- **可控输出**：名单 Excel（4 个 sheet）或 CSV（3 个文件）、备份 / 恢复、清理缓存与测试条目；根目录 `.mcp.json` 声明 12 个纯标准库只读 MCP 工具。
- **自然语言入口**，例如：
  > “导入知名经理种子库” · “张坤的十大重仓” · “用萧楠的口吻分析消费行业” · “对比张坤和谢治宇的风格”

  纯风格问答先读本地画像；只有用户要求“最新”“当前”或指定报告期时，才抓取相应经理的数据。

## 安装与环境

1. **交给 Agent**：把仓库地址和上方安装提示发给能读取 `SKILL.md` 的 Agent，或下载 ZIP 解压。
2. **本地使用**：`git clone` 后把整个目录作为 Skill 加载，在根目录运行命令；`SKILL.md` 是唯一执行契约。
3. **依赖**：Python 3.9+；无需 `pip install`、无需 API Key。`requests` 缺失时回退标准库 `urllib`；`openpyxl` 缺失时表格导出回退 CSV；MCP Server 纯标准库。仅实时抓取 / 刷新索引会联网。
4. **自检**：`python scripts/mcp_server.py --check` 应返回版本 `6.3.0` 与 12 个工具；这是只读检查，不写名单或档案。

## 常用命令与流程

示例均在技能根目录执行；把 `<经理ID>` 换成从 `roster_manager.py list` 或 `manager_search.py ... --json` 得到的真实 ID。方括号 `[...]` 表示可选参数。

### 1）离线看画像，导入第一份档案

```bash
python scripts/famous_manager_importer.py list 公募明星
python scripts/famous_manager_importer.py knowledge 张坤
python scripts/famous_manager_importer.py import_one 张坤
python scripts/roster_manager.py list

# 导入后先做一次规则蒸馏，再导出，避免空字段导致导出失败
python scripts/distill_manager.py distill 30189744 rules
python scripts/export_table.py auto
```

`knowledge` 是离线查看，只打印投资风格、代表性重仓、话术与备注；投资目标在种子 JSON 或导入后的 `seed_knowledge` 里。`import_one` 默认按姓名取第一条匹配并加入名单（种子中的张坤 ID 为 `30189744`）；批量可用 `import_category`、`import_all`、`import_and_fetch`，受 100 人上限和同名规则约束。**仅 `import_one` 后直接导出可能报 `ValueError: Cannot convert {} to Excel`，先蒸馏或更新后再导出。**

### 2）搜索、维护名单与更新

```bash
python scripts/manager_search.py "张坤" name --json
python scripts/roster_manager.py add <经理ID> <姓名> [公司]
python scripts/roster_manager.py remove <经理ID或姓名>
python scripts/roster_manager.py list
python scripts/roster_manager.py stale 30

python scripts/monthly_updater.py update_one <经理ID> auto
python scripts/monthly_updater.py smart_update 7
python scripts/monthly_updater.py update_all auto
python scripts/monthly_updater.py status
python scripts/monthly_updater.py schedule
```

- `smart_update` 默认 7 天，只处理有变化的经理；`stale` 默认 30 天；`update_one` 刷新一人；`update_all` 全量更新。
- `monthly_updater.py status` 查看运行状态；`schedule` 只打印 5 种定时配置示例，不等于已经创建定时任务。
- 更新失败时保留旧档案；部分写盘失败会回滚并标记 `stale`；空重仓、空策略或空业绩不覆盖旧档案。

### 3）抓取重仓、业绩与报告

```bash
python scripts/fetch_holdings.py manager <经理ID>
python scripts/fetch_holdings.py fund <基金代码> stock
python scripts/fetch_reports.py strategy <基金代码>
python scripts/fetch_reports.py latest <基金代码>
python scripts/fetch_reports.py announce <基金代码>
python scripts/fetch_performance.py fund <基金代码>
python scripts/fetch_performance.py manager <经理ID>
```

`fetch_holdings.py manager` 是只读查询；要把数据写入档案并继续分析，用 `python scripts/monthly_updater.py update_one <经理ID> auto`。经理维度当前只聚合股票，债券 / 基金持仓请用单基金 `fund` 命令（第三个参数可为 `stock` / `bond` / `fund`）。`fetch_reports.py latest` 可能回退到非季报，展示前核对报告标题。

### 4）显式 LLM 蒸馏闭环

```bash
python scripts/distill_manager.py task <经理ID>
# 把 Agent 按其提示生成的 JSON 保存为 result.json，然后：
python scripts/distill_manager.py apply <经理ID> result.json
python scripts/distill_manager.py distill <经理ID> rules
```

`apply` 也接受 `-` 从标准输入读入。只生成 `task` 而不 `apply` 不算蒸馏完成。`distill_manager.py distill <经理ID> auto` 等同 `rules`；`llm` 仅生成 task，仍需 apply。提示词与写回字段见 [references/distill-prompts.md](references/distill-prompts.md)。

### 5）量化分析、对比与观点追踪

```bash
# Sub-E：言论指纹、观点时序、问答记忆
python scripts/speech_fingerprint.py <经理ID> --save
python scripts/viewpoint_tracker.py record <经理ID> --text "<观点>" --date YYYY-MM-DD --type 季报
python scripts/viewpoint_tracker.py history <经理ID>
python scripts/viewpoint_tracker.py drift <经理ID>
python scripts/viewpoint_tracker.py timeline <经理ID>
python scripts/qa_memory.py search <经理ID> --question "<问题>"
python scripts/qa_memory.py record <经理ID> --question "<问题>" --answer "<回答>"
python scripts/qa_memory.py summarize <经理ID>

# Sub-F：能力评分、业绩归因、风险指标
python scripts/capability_score.py <经理ID> --save
python scripts/capability_score.py --all --save
python scripts/performance_attribution.py <经理ID> --save
python scripts/risk_metrics.py <经理ID> --save

# Sub-G：风格雷达、漂移、聚类、调仓，以及 2–4 位经理对比
python scripts/style_radar.py <经理ID> --save
python scripts/style_drift.py record <经理ID>
python scripts/style_drift.py drift <经理ID>
python scripts/style_cluster.py similar <经理ID>
python scripts/style_cluster.py cluster_all
python scripts/turnover_tracker.py snapshot <经理ID>
python scripts/turnover_tracker.py changes <经理ID>
python scripts/turnover_tracker.py turnover <经理ID>
python scripts/manager_compare.py <ID1> <ID2> --format json
```

- 能力分由选股 35% + 择时 25% + 风控 20% + 稳定 20% 组成（0–100）；风险指标含最大回撤、夏普、Calmar、Sortino；风格为 6 维雷达（默认漂移阈值 15）。这些均是公开披露样本上的估算，需标注样本区间与口径。
- 风格雷达用 `style_radar.py <经理ID> --save` 单独写入档案；`style_cluster.py` 支持相似与全量聚类；`manager_compare.py` 接受 2–4 位经理，可输出 text / json。
- `viewpoint_tracker.py record` 和 `qa_memory.py record` / `summarize` 必须带 `<经理ID>`；其余参数见 [SKILL.md](SKILL.md)。

### 6）导出、备份与清理

```bash
python scripts/export_table.py auto
python scripts/export_table.py excel [输出路径]
python scripts/export_table.py csv [输出目录]

python scripts/data_backup.py backup
python scripts/data_backup.py list
python scripts/data_backup.py restore <备份zip>

# 默认只预览；加 --execute 才会真正删除
python scripts/cleanup_cache.py
python scripts/cleanup_test_data.py
```

导出默认写入运行数据目录的 `exports/`：`auto` 优先 Excel（名单、投资风格、十大重仓、业绩 4 个 sheet），缺少 `openpyxl` 时回退 CSV（3 个文件）。**每次导出覆盖当前整个名单，不支持按单个经理筛选。** `data_backup.py backup` 备份名单、档案、导出与历史；`restore` 默认跳过已有文件，使用 `--overwrite` 前先确认。清理脚本默认只预览；加 `--execute` 才删除（`--quiet` 只是静默），`cleanup_cache.py` 仅清 Python / pytest 缓存，`cleanup_test_data.py` 针对名单里的测试条目。

### 7）MCP Server

根目录 [.mcp.json](.mcp.json) 声明只读 stdio Server；`python scripts/mcp_server.py --check` 检查版本与 12 个工具。工具分组：

| 分组 | 工具 |
|---|---|
| 种子库 | `list_seed_managers` · `search_seed_managers` · `get_seed_manager` |
| 本地数据 | `list_roster` · `get_manager_profile` · `get_data_status` |
| 对比分析 | `compare_managers` · `get_manager_metrics` · `find_similar_managers` |
| 历史与记忆 | `detect_style_drift` · `get_turnover_changes` · `get_qa_context` |

Server 纯标准库，`stdout` 只输出 JSON-RPC 帧，日志走 stderr；不会写名单或档案。

## 输出、运行数据与恢复

默认运行数据根是技能目录下的 `data/`。仓库随附种子画像与公募索引，其余运行产物不入库，已由 `.gitignore` 排除：

| 位置 | 内容 |
|---|---|
| `data/roster.json` | 当前名单（上限 100 人）与每人状态 |
| `data/managers/<经理ID>.json` | 经理档案：种子画像、重仓、业绩、蒸馏字段、量化结果 |
| `data/exports/` | Excel / CSV 导出 |
| `data/backups/` | `data_backup.py backup` 生成的备份 |
| `data/change_log/` · `data/*_history/` · `data/track_records/` · `data/progress/` | 变化日志、风格 / 观点 / 问答等历史、调仓记录、进度 |
| `data/update_log.json` · `data/runtime_status.json` | 更新日志与运行状态 |

要把运行数据移出仓库（多实例、只读安装或迁移），设置 `MY_FUND_MANAGER_DATA_DIR`：

```bash
export MY_FUND_MANAGER_DATA_DIR="/absolute/path/to/runtime-data"
```

```powershell
$env:MY_FUND_MANAGER_DATA_DIR = "D:/fund-runtime"
```

设置后名单、档案、导出、历史、备份、变化日志、索引缓存与运行状态都改道；种子库仍从技能目录读取。**外部运行目录没有公募索引缓存且离线时，不会自动回退包内索引，搜索可能无结果；需联网建立缓存。** `data_backup.py restore <zip>` 会先校验并暂存，失败自动回滚。

**目录速览**：[SKILL.md](SKILL.md)（执行契约与路由）、[agents/my-fund-manager.md](agents/my-fund-manager.md)（人设与合规）、`scripts/`（25 个运行脚本 + 4 个不入包的 `upgrade_seed_*` 迁移脚本）、`references/`（5 份按需参考）、`data/`（种子 + 索引）、`tests/`、`build_skill_package.py`、`runtests.py`、`clean.py`。`.codebuddy-plugin/plugin.json` 是兼容 Agent 市场的清单，`.mcp.json` 是只读 MCP 声明。

## 数据口径、已知限制与安全边界

### 时点、估算与角色边界

- **所有画像与指标仅供学习与辅助参考，不构成投资建议。** 种子画像是公开资料提炼，不是实时持仓。种子截至 2026-09-16；索引缓存日期 2026-12-08。十大重仓为季度披露（季末后约 4–8 周），净值约 T+1~T+2；输出应标注报告期与抓取时间，实时结果以抓取为准。
- **第一人称是风格模拟**：`bio` / `viewpoint_human` / `style_dna` 只用于风格化答疑，不代表经理本人观点，也不能冒充其最新言论。能力评分、归因、风险、风格与相似度都是公开披露样本上的估算。
- **私募边界**：AMAC 用于公开产品检索，不公开私募持仓、净值与季报；画像以管理人与公开资料为准。
- 四维画像与 13 项能力字段在 `seed_knowledge` 子对象内，不在档案顶层；`knowledge` 不打印投资目标。完整字段见 [references/roster-schema.md](references/roster-schema.md)。

### 当前版本的行为限制

- **导入后先蒸馏再导出**：刚用 `import_one` 导入的档案可能含空对象字段（`bio`、`viewpoint_human`），直接执行 `export_table.py auto` 会触发 `ValueError: Cannot convert {} to Excel`。先运行 `distill_manager.py distill <经理ID> rules`（或 `monthly_updater.py update_one` 完成写盘）即可；已在临时运行目录验证。
- `import_one` 按姓名取首个匹配项，同名不同公司不能仅靠 `--id` 选择；`remove` 的 ID 仅支持纯数字或 `amac_` 前缀，自定义 `pending_*` 需按姓名删除并核对。同名规则以当前种子库为准。
- 持仓展示占比用 `avg_ratio`（单基金口径）；`total_ratio` 是跨产品求和，可超过 100，只适合跨产品排序。规则集中度 / 行业描述、换手与重仓变化检测仍有读取 `total_ratio` 的分支，多产品场景须披露放大风险。经理维度持仓仅聚合股票；债券 / 基金用单基金查询。
- `fetch_reports.py latest` 可能返回非季报；展示前核对标题。成立不足 3 年时，`近3年` 字段是成立以来收益，必须同时显示 `returns_note`。
- `smart_update` 变化检测只覆盖管理规模、重仓、持仓报告期和近一年业绩，不比较策略正文或公告正文。后置钩子写回言论指纹 / 能力 / 归因 / 风险并追加风格雷达历史，**不会写档案 `style_radar`**；需要时单独运行 `style_radar.py <经理ID> --save`。无变化分支仅刷新时间戳。
- 表格导出始终是整个名单；不支持单经理筛选。外部 `MY_FUND_MANAGER_DATA_DIR` 无索引缓存时不会回退包内索引。实时数据依赖公开端点可用性，失败时保留旧档案与 `last_refresh`。
- 抓取数据与归档会随时间变化；本 README 中与种子库、索引、测试数量相关的数字以随附数据快照为准。

### 安全、隐私与删除操作

- 无需 API Key，也不要求任何账户凭据；脚本只请求公开数据源；MCP Server 只读。是否把内容发送给外部模型取决于你选择的 Agent 与 LLM 路径；本技能不提供或托管模型服务。
- 运行数据、导出、历史、备份、`.env`、虚拟环境和构建产物不应提交，已用 `.gitignore` 排除。历史与备份可能包含你的研究记录，分享前请检查。
- `cleanup_cache.py` 与 `cleanup_test_data.py` **默认只预览，只有显式 `--execute` 才删除**；`data_backup.py restore ... --overwrite` 会覆盖同名文件。执行前确认路径并先备份。

## 开发、测试与打包

```bash
python runtests.py
```

完整回归（Windows，Python 3.13.15，pytest 9.2.0）：收集 **338** 项，**332 passed / 6 skipped / 0 failed**。5 项真实子进程测试在禁止启动子进程的环境中自动跳过；另 1 项外部头像检查因资源不在包内而跳过。测试全程离线，运行数据写入包外临时目录，不污染仓库 `data/`。

覆盖种子库完整性、名单 CRUD、抓取解析、蒸馏回退、能力 / 风险 / 风格算法、导出与备份恢复、MCP 协议、路径安全、CLI 契约与字段容错。修改数字、版本或 CLI 后，同步所有受影响文档并跑合规测试。

```bash
python build_skill_package.py --clean   # 只清缓存 / 临时文件
python build_skill_package.py --check   # 只组装并做静态校验
python build_skill_package.py --test    # 只跑源目录全量测试
python build_skill_package.py           # 测试 + 打 zip + 解压副本冒烟验收
```

产物文件名为 `my-fund-manager-v<版本>.zip`；具体输出位置与文件数见终端摘要。上传包按白名单组装，不包含 README、tests、`assets/`、运行数据或一次性 `upgrade_seed_*` 迁移脚本。上传检查要求源码树无二进制文件；[tests/test_skill_compliance.py](tests/test_skill_compliance.py) 只豁免 README 使用的 `assets/cover.png`，其余二进制与缓存规则不变。

## 延伸阅读

| 文档 | 用途 |
|---|---|
| [SKILL.md](SKILL.md) | 唯一执行契约：边界、主循环、意图路由、命令与输出 |
| [references/troubleshooting.md](references/troubleshooting.md) | 报错、数据源异常与已知实现限制 |
| [references/data-sources.md](references/data-sources.md) | 公开数据源、端点、字段与编码细节 |
| [references/distill-prompts.md](references/distill-prompts.md) | 规则 / LLM 蒸馏 Prompt、结果 JSON 结构与写回 |
| [references/manager-playbooks.md](references/manager-playbooks.md) | 经理视角深度玩法（市场点评、组合构建等） |
| [references/roster-schema.md](references/roster-schema.md) | 名单与档案 JSON 字段路径 |
| [CHANGELOG.md](CHANGELOG.md) | 版本历史与变更 |

<a id="english"></a>
## English

**Version:** 6.3.0 · **Shape:** a local Python Agent Skill with an optional read-only MCP server.

**Disclosure:** All profiles and metrics are for learning and research support only. They are not investment advice.

### Who it is for

- **Analysts and wealth-management professionals** who want one consistent worksheet for the managers they follow: roster, public holdings, performance, quarterly reports, and side-by-side comparison of 2–4 managers.
- **People researching through an Agent** who prefer natural language but still need a single source of truth for data dates, field paths and limits. [SKILL.md](SKILL.md) is that contract; the CLI remains available for direct runs.
- **Educators and learners** who want structured explanations of a manager's process through four profile dimensions and capability fields. First-person answers are explicitly labeled style simulations, never statements attributed to the real manager.

### What it does

- **Built-in profiles:** **99** notable managers — currently `公募明星 32 / 私募百亿 20 / QDII海外 15 / 当红经理 32` — with profile data as of **2026-09-16**. Each has four profile dimensions (investment style, goals, representative holdings, signature language) plus 13 capability/communication fields, stored under `seed_knowledge` after import.
- **Search and roster:** an index of **4,418** public-fund managers from public Eastmoney data, cached on **2026-12-08** with a 7-day cache. Search by name, product or company; private funds are looked up through public AMAC product information. The roster holds at most **100** people.
- **Public data fetching:** top holdings for a manager or a single fund, strategy and scope, latest periodic reports, announcements, and performance for a fund or manager. Queries are separate from writes: `fetch_*` scripts read; `monthly_updater.py update_one` saves to the manager's profile.
- **Style distillation:** an offline, zero-dependency rules engine produces a first-person profile; when seed knowledge exists it blends that seed and marks the result `rules+seed`. LLM use is explicit: `task → the Agent returns JSON → apply`. `auto` equals `rules` today and never calls a chat LLM by itself.
- **Quantitative research:** speech fingerprints, viewpoint timelines and stance drift, QA-memory search; capability scoring, simplified Brinson attribution, risk metrics, six-axis style radars, style drift and similarity clustering, quarterly turnover snapshots, and 2–4 manager comparison.
- **Controlled outputs:** Excel (4 sheets) or CSV (3 files) roster exports, backup/restore, cache and test-entry cleanup; [.mcp.json](.mcp.json) declares 12 read-only, standard-library MCP tools.
- **Natural-language entry points**, for example:
  > “导入知名经理种子库” · “张坤的十大重仓” · “用萧楠的口吻分析消费行业” · “对比张坤和谢治宇的风格”

  Style-only questions read the local profile first. Only a request for “latest” / “current” data or a specific reporting period triggers fetching for the relevant manager.

### Install and requirements

1. **Through an Agent:** send the repository URL and the install prompt above to an Agent that reads `SKILL.md`, or download and unpack the ZIP.
2. **Locally:** `git clone` the repository, load the whole directory as a Skill, and run commands from its root. `SKILL.md` is the only execution contract.
3. **Dependencies:** Python 3.9+; no `pip install` and no API key. If `requests` is missing, the code falls back to `urllib`; if `openpyxl` is missing, export falls back to CSV; the MCP server uses only the standard library. Network access is needed only for live fetching or index refresh.
4. **Smoke check:** `python scripts/mcp_server.py --check` should report version `6.3.0` and 12 tools. It is a read-only check.

### Common workflows

Run these from the Skill root. Replace `<经理ID>` with an ID returned by `roster_manager.py list` or `manager_search.py ... --json`. Brackets `[...]` mark optional arguments.

#### 1) View a profile offline; import the first manager

```bash
python scripts/famous_manager_importer.py list 公募明星
python scripts/famous_manager_importer.py knowledge 张坤
python scripts/famous_manager_importer.py import_one 张坤
python scripts/roster_manager.py list

# Distill the imported profile before exporting to avoid empty fields breaking export
python scripts/distill_manager.py distill 30189744 rules
python scripts/export_table.py auto
```

`knowledge` is offline and prints investment style, representative holdings, rhetoric and notes only; investment goals live in the seed JSON or in `seed_knowledge` after import. `import_one` takes the first name match by default and adds it to the roster (Zhang Kun's seed ID is `30189744`). Batch commands are `import_category`, `import_all` and `import_and_fetch`, subject to the 100-person limit and same-name rules. **Running `export_table.py auto` immediately after `import_one` can fail with `ValueError: Cannot convert {} to Excel`; distill or update first.**

#### 2) Search, maintain the roster and update

```bash
python scripts/manager_search.py "张坤" name --json
python scripts/roster_manager.py add <经理ID> <姓名> [公司]
python scripts/roster_manager.py remove <经理ID或姓名>
python scripts/roster_manager.py list
python scripts/roster_manager.py stale 30

python scripts/monthly_updater.py update_one <经理ID> auto
python scripts/monthly_updater.py smart_update 7
python scripts/monthly_updater.py update_all auto
python scripts/monthly_updater.py status
python scripts/monthly_updater.py schedule
```

- `smart_update` defaults to 7 days and only distills managers whose data changed; `stale` defaults to 30 days; `update_one` refreshes one person; `update_all` does a full pass.
- `monthly_updater.py status` reads runtime status. `schedule` prints five scheduling examples only; it does not install a task.
- A failed update retains the previous profile. A partial-write failure rolls back and marks `stale`; empty holdings, strategy or performance do not overwrite existing data.

#### 3) Fetch holdings, performance and reports

```bash
python scripts/fetch_holdings.py manager <经理ID>
python scripts/fetch_holdings.py fund <基金代码> stock
python scripts/fetch_reports.py strategy <基金代码>
python scripts/fetch_reports.py latest <基金代码>
python scripts/fetch_reports.py announce <基金代码>
python scripts/fetch_performance.py fund <基金代码>
python scripts/fetch_performance.py manager <经理ID>
```

`fetch_holdings.py manager` is a read-only query. To save the data into a profile for further analysis, run `python scripts/monthly_updater.py update_one <经理ID> auto`. Manager-level aggregation is currently stock-only; use the single-fund `fund` command for bond/fund holdings (its third argument may be `stock`, `bond` or `fund`). `fetch_reports.py latest` may fall back to a non-quarterly report, so check the actual report title before presenting it.

#### 4) Explicit LLM distillation loop

```bash
python scripts/distill_manager.py task <经理ID>
# Save the Agent's JSON as result.json, then:
python scripts/distill_manager.py apply <经理ID> result.json
python scripts/distill_manager.py distill <经理ID> rules
```

`apply` also accepts `-` to read from standard input. Generating a `task` without `apply` is not a completed distillation. `distill_manager.py distill <经理ID> auto` is the same as `rules`; `llm` only generates a task and still needs an apply. Prompts and written fields are documented in [references/distill-prompts.md](references/distill-prompts.md).

#### 5) Analytics, comparison and viewpoint tracking

```bash
# Sub-E: speech fingerprint, viewpoints, QA memory
python scripts/speech_fingerprint.py <经理ID> --save
python scripts/viewpoint_tracker.py record <经理ID> --text "<观点>" --date YYYY-MM-DD --type 季报
python scripts/viewpoint_tracker.py history <经理ID>
python scripts/viewpoint_tracker.py drift <经理ID>
python scripts/viewpoint_tracker.py timeline <经理ID>
python scripts/qa_memory.py search <经理ID> --question "<问题>"
python scripts/qa_memory.py record <经理ID> --question "<问题>" --answer "<回答>"
python scripts/qa_memory.py summarize <经理ID>

# Sub-F: capability, attribution, risk
python scripts/capability_score.py <经理ID> --save
python scripts/capability_score.py --all --save
python scripts/performance_attribution.py <经理ID> --save
python scripts/risk_metrics.py <经理ID> --save

# Sub-G: style radar/drift/clustering, turnover, 2–4 manager comparison
python scripts/style_radar.py <经理ID> --save
python scripts/style_drift.py record <经理ID>
python scripts/style_drift.py drift <经理ID>
python scripts/style_cluster.py similar <经理ID>
python scripts/style_cluster.py cluster_all
python scripts/turnover_tracker.py snapshot <经理ID>
python scripts/turnover_tracker.py changes <经理ID>
python scripts/turnover_tracker.py turnover <经理ID>
python scripts/manager_compare.py <ID1> <ID2> --format json
```

- The capability composite is selection 35% + timing 25% + risk control 20% + stability 20%, scaled 0–100. Risk metrics include max drawdown, Sharpe, Calmar and Sortino. Style uses a six-axis radar and a default drift threshold of 15. Every metric is an estimate from public disclosure samples; show the sample window and definition.
- `style_radar.py <经理ID> --save` writes the radar separately. `style_cluster.py` supports similarity search and all-manager clustering. `manager_compare.py` accepts 2–4 managers and can emit text or JSON.
- `viewpoint_tracker.py record` and `qa_memory.py record` / `summarize` require `<经理ID>`. See [SKILL.md](SKILL.md) for every option.

#### 6) Export, backup and cleanup

```bash
python scripts/export_table.py auto
python scripts/export_table.py excel [输出路径]
python scripts/export_table.py csv [输出目录]

python scripts/data_backup.py backup
python scripts/data_backup.py list
python scripts/data_backup.py restore <备份zip>

# Preview by default; add --execute to actually delete
python scripts/cleanup_cache.py
python scripts/cleanup_test_data.py
```

Exports go to `exports/` under the runtime data directory by default: `auto` prefers Excel (roster, style, top holdings, performance — 4 sheets), falling back to CSV (3 files) when `openpyxl` is unavailable. **Each export covers the current entire roster; filtering to one manager is not supported.** `data_backup.py backup` backs up roster, profiles, exports and history; `restore` skips existing files unless `--overwrite` is given, so verify targets first. Cleanup scripts preview by default; `--execute` is required to delete items, and `--quiet` only silences output. `cleanup_cache.py` removes Python / pytest caches only; `cleanup_test_data.py` targets test entries in the roster.

#### 7) MCP server

[.mcp.json](.mcp.json) declares a read-only stdio server. `python scripts/mcp_server.py --check` reports its version and 12 tools:

| Group | Tools |
|---|---|
| Seed library | `list_seed_managers` · `search_seed_managers` · `get_seed_manager` |
| Local data | `list_roster` · `get_manager_profile` · `get_data_status` |
| Comparison | `compare_managers` · `get_manager_metrics` · `find_similar_managers` |
| History and memory | `detect_style_drift` · `get_turnover_changes` · `get_qa_context` |

The server uses only the standard library. `stdout` carries JSON-RPC frames and logs go to stderr; it never writes the roster or profiles.

### Outputs, runtime data and restore

The default runtime data root is `data/` inside the Skill directory. The repository ships the seed profiles and the public-fund index; generated runtime artifacts are ignored by `.gitignore`:

| Path | Contents |
|---|---|
| `data/roster.json` | Current roster (limit 100) and per-person status |
| `data/managers/<经理ID>.json` | Manager profile: seed knowledge, holdings, performance, distilled fields, analytics |
| `data/exports/` | Excel / CSV exports |
| `data/backups/` | Archives created by `data_backup.py backup` |
| `data/change_log/` · `data/*_history/` · `data/track_records/` · `data/progress/` | Change logs, style/viewpoint/QA history, turnover records, progress |
| `data/update_log.json` · `data/runtime_status.json` | Update log and runtime status |

To keep runtime data outside the repository (multiple instances, read-only install, or migration), set `MY_FUND_MANAGER_DATA_DIR`:

```bash
export MY_FUND_MANAGER_DATA_DIR="/absolute/path/to/runtime-data"
```

```powershell
$env:MY_FUND_MANAGER_DATA_DIR = "D:/fund-runtime"
```

With it set, roster, profiles, exports, history, backups, change logs, index cache and runtime status move there; the seed library still comes from the Skill directory. **If the external runtime directory has no public-fund index cache and the network is unavailable, it does not fall back to the bundled index, so search may return nothing.** `data_backup.py restore <zip>` validates and stages first and rolls back automatically on failure.

**Layout at a glance:** [SKILL.md](SKILL.md) (execution contract and routing), [agents/my-fund-manager.md](agents/my-fund-manager.md) (persona and compliance), `scripts/` (25 runtime scripts plus 4 `upgrade_seed_*` migration scripts that are not packaged), `references/` (5 on-demand references), `data/` (seed + index), `tests/`, `build_skill_package.py`, `runtests.py` and `clean.py`. `.codebuddy-plugin/plugin.json` is the Agent-market manifest and `.mcp.json` is the read-only MCP declaration.

### Data definitions, limitations and safety

#### Dates, estimates and role boundaries

- **All profiles and metrics are for learning and research support only and are not investment advice.** Seed profiles are distilled from public material, not live holdings. Seed data is dated 2026-09-16; the index cache is dated 2026-12-08. Top holdings are disclosed quarterly (roughly 4–8 weeks after quarter end); NAV is around T+1 to T+2. Outputs must state report period and fetch time; fetched data wins for current figures.
- **First person means a style simulation.** `bio` / `viewpoint_human` / `style_dna` support stylized answers only; they do not represent the manager's actual views and must not be presented as their latest statements. Capability scores, attribution, risk, style and similarity are estimates from public disclosure samples.
- **Private-fund boundary:** AMAC is used for public product lookup; private funds do not publish holdings, NAV or quarterly reports. Profiles rely on public manager and product material.
- The four profile dimensions and 13 capability fields sit under `seed_knowledge`, not at the profile top level. `knowledge` does not print investment goals. See [references/roster-schema.md](references/roster-schema.md) for field paths.

#### Current behavior limitations

- **Distill after import, before export.** A profile just created by `import_one` can contain empty-object fields (`bio`, `viewpoint_human`), and `export_table.py auto` may then fail with `ValueError: Cannot convert {} to Excel`. Run `distill_manager.py distill <经理ID> rules` (or complete a write with `monthly_updater.py update_one`) first; this was verified in a temporary runtime directory.
- `import_one` takes the first name match. Managers with the same name at different companies cannot be selected via `--id` alone. `remove` accepts numeric IDs or IDs starting with `amac_` only; custom `pending_*` IDs need name-based removal after checking for duplicates. Same-name behavior follows the current seed library.
- Display holding weights with `avg_ratio` (single-fund basis). `total_ratio` sums exposure across funds and can exceed 100; use it only for cross-product ranking. Rule-based concentration/industry descriptions and turnover/holding-change detection still have branches using `total_ratio`, so multi-product results may be inflated and must carry that caveat. Manager-level holdings aggregate stocks only; use single-fund queries for bond/fund holdings.
- `fetch_reports.py latest` may return a non-quarterly report; check the title first. For funds younger than 3 years, `近3年` is since-inception return and must be shown with `returns_note`.
- `smart_update` change detection covers AUM, top holdings, holdings reporting period and 1-year performance only; it does not diff strategy or announcement text. Post-update hooks write speech fingerprints, capability, attribution and risk and append style-radar history, but **do not write `style_radar` into the profile**. Run `style_radar.py <经理ID> --save` separately when needed. An unchanged branch only refreshes timestamps.
- Table export always covers the entire roster; no single-manager filter exists. An external `MY_FUND_MANAGER_DATA_DIR` with no index cache does not fall back to the bundled index. Live data depends on public endpoints; failures keep the previous profile and `last_refresh`.
- Fetched data and archives change over time. Numbers tied to the seed library, index and tests in this README reflect the bundled snapshot.

#### Security, privacy and destructive actions

- No API key or account credentials are required; scripts call public data sources and the MCP server is read-only. Whether content reaches an external model depends on the Agent and LLM path you choose; this skill does not host a model service.
- Do not commit runtime data, exports, history, backups, `.env`, virtual environments or build outputs; `.gitignore` covers them. History and backups may contain your research notes, so review them before sharing.
- `cleanup_cache.py` and `cleanup_test_data.py` **preview by default and delete only with explicit `--execute`**. `data_backup.py restore ... --overwrite` replaces existing files. Check paths and take a backup first.

### Development, tests and packaging

```bash
python runtests.py
```

Full regression (Windows, Python 3.13.15, pytest 9.2.0): **338 collected, 332 passed, 6 skipped, 0 failed**. Five real-subprocess tests are skipped automatically where the environment forbids launching subprocesses; one external avatar check is skipped because the asset is not in the package. Tests run fully offline and isolate runtime data outside the repository, so `data/` stays clean.

Coverage includes seed integrity, roster CRUD, fetch parsing, distillation fallbacks, capability/risk/style algorithms, export and backup restore, the MCP protocol, path safety, CLI contracts and field-type tolerance. If a number, version or CLI changes, update every affected document and run the compliance tests.

```bash
python build_skill_package.py --clean   # cache/temporary files only
python build_skill_package.py --check   # assemble to a temp directory and validate
python build_skill_package.py --test    # source-tree tests only
python build_skill_package.py           # tests + zip + extracted-copy smoke checks
```

The artifact is named `my-fund-manager-v<version>.zip`; see the printed terminal summary for its exact output location and file count. The upload package is whitelist-assembled and excludes README, tests, `assets/`, runtime data and one-off `upgrade_seed_*` migration scripts. The source-tree check requires no binary files; [tests/test_skill_compliance.py](tests/test_skill_compliance.py) exempts only `assets/cover.png` used by the README and leaves all other binary/cache checks unchanged.

### Reference map

| Document | Purpose |
|---|---|
| [SKILL.md](SKILL.md) | The execution contract: boundaries, main loop, routing, commands and outputs |
| [references/troubleshooting.md](references/troubleshooting.md) | Errors, data-source problems and known implementation limits |
| [references/data-sources.md](references/data-sources.md) | Public sources, endpoints, fields and encoding details |
| [references/distill-prompts.md](references/distill-prompts.md) | Rules/LLM prompts, result JSON and write-back fields |
| [references/manager-playbooks.md](references/manager-playbooks.md) | Deep manager-voice playbooks (market commentary, portfolio construction and more) |
| [references/roster-schema.md](references/roster-schema.md) | Roster and profile JSON field paths |
| [CHANGELOG.md](CHANGELOG.md) | Version history |



## 使用边界 / Usage boundaries

- **中文**：请先阅读 `SKILL.md` 与仓库内的 `references/`；核验输入、来源、假设与输出，再用于实际决策。涉及外部发送、提交、付款、投资或隐私数据时，最终操作由用户确认。
- **English**: Read `SKILL.md` and the repository references first. Verify inputs, sources, assumptions and outputs before acting. For external messages, submissions, payments, investments or private data, the user should make the final decision.

## License / 许可

MIT License © 2026 xiaciyiding24 · 可自由使用、复制、修改、合并、发布、分发、再许可及销售，须保留版权与许可声明。见 [LICENSE](LICENSE)。

<p align="right"><sub><a href="#top">↑ 中文 / Back to top</a></sub></p>
