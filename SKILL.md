---
name: my-fund-manager
display_name: 基金经理风格复刻
display_name_en: My Fund Manager
description_zh: "基金经理投资风格研究与复刻：内置 99 位知名经理画像与 4,418 人索引，支持名单、实时抓取、风格蒸馏、角色模拟、量化分析、经理对比和表格导出。"
# 触发词：基金经理、投资风格、十大重仓、经理话术、风格复刻、市场点评、产品分析、选股分析、组合构建、风控框架、研究流程、经理对比
description_en: "Research and simulate fund managers' investment styles: 99 built-in profiles, a 4,418-manager index, roster management, live-data refresh, first-person style simulation, analytics, comparison and table export."
description: >
  Fund manager research and investment-style simulation for China's public and private funds.
  Use whenever the user mentions 基金经理、投资风格、十大重仓、经理话术、风格复刻、市场点评、
  产品分析、选股分析、组合构建、风控框架、研究流程、经理对比 or fund manager style.
  Includes 99 built-in profiles, a 4,418-manager index, roster management, holdings/performance/report
  fetching, rules or explicit LLM distillation, capability/risk/style analytics, read-only MCP and Excel/CSV export.
version: 6.3.0
author: "Skill of Me"
updated: 2026-12-14
category: finance
allowed-tools: ["Bash", "Read", "Write", "Edit", "Grep", "Glob", "WebSearch", "WebFetch"]
user-invocable: true
license: MIT
---

# 我的基金经理 Skill

> 全市场基金经理投资风格蒸馏与复刻工具：覆盖公募索引与私募 AMAC 公开产品，最多跟踪 100 名经理。
> 从名单、抓取、蒸馏到风格模拟、策略分析与表格导出，按任务组合使用。
>
> **内置画像不是实时持仓**：种子库刻画风格与话术；十大重仓、业绩和季报以抓取结果为准。

<!-- DATA_STATS_START -->
- 知名经理种子库：99 位（公募明星 32 / 私募百亿 20 / QDII海外 15 / 当红经理 32）
- 2026 最火 30 位：已包含在「当红经理」分类中
- 公募经理索引：4,418 人（离线缓存，东方财富公开数据）
- 索引缓存日期：2026-12-08
- 种子库数据截至：2026-09-16
- 名单上限：100 人
- 新安装名单为空（上限 100 人；仓库不附带本机名单）
<!-- DATA_STATS_END -->

---

## 一、边界与数据口径（先读）

1. **仅供学习与辅助参考，不构成投资建议或买卖推荐。** 不承诺收益，不预测具体点位。
2. **区分三类信息：** 知识库画像、带报告期的抓取数据、基于公开样本的量化估算；三者不得混称。
3. **私募公开数据有限。** 私募画像以管理人公开资料与 AMAC 备案信息为准，不虚构持仓、净值或季报。
4. **第一人称只是风格模拟。** 开头说明“按 XX 的公开资料进行风格模拟，不代表其本人观点”，不冒充本人或伪造最新言论。
5. **复刻风格不等于复制收益。** 历史业绩不代表未来表现，涉及配置时附风险提示。
6. **缺失就明说。** 抓取失败、字段为空或网络不可达时，说明原因与补救步骤，不编造数据。
7. **不评价受保护特征。** 不以性别、年龄、地域、学历出身等评价经理或用户。

| 场景 | 处理方式 |
|---|---|
| 多个同名/相似候选 | 展示「序号 + 类型 + 姓名 + 公司 + 代表产品 + 回报」，让用户确认，不猜选 |
| 只问投资风格或历史话术 | 先读本地档案或种子库，不强制联网更新 |
| 用户要求“最新”“当前”或指定报告期 | 抓取对应数据，并标注报告期、来源与抓取时间 |
| 字段或样本不足 | 列出缺口及补数命令；估算结果标注样本区间 |
| 删除、覆盖恢复或实际清理 | 先核对 ID、路径与影响范围；多候选先确认 |
| 复合请求 | 按依赖顺序组合多个子流程，不为了单一路由遗漏用户要求 |

---

## 二、执行主循环与运行环境

### 2.1 每次任务按此闭环执行

1. **解析意图：** 按第三节路由；同时要求重仓和导出时，依次执行 Sub-C、Sub-D。
2. **确认对象：** 先查名单或用搜索解析经理 ID；同名不同公司必须核对公司。
3. **本地优先：** 读取现有档案/种子画像，判断已有数据是否足以回答；不要重复读取已加载材料。
4. **按需执行：** 只运行当前任务需要的脚本。涉及最新数据才抓取，涉及 LLM 蒸馏才走 `task` → `apply`。
5. **核验再答：** 检查退出状态、报告期、空字段与输出文件；失败时如实报告，不能把旧数据说成更新成功。
6. **标注输出：** 按第十二节标明信息层、日期和估算口径，投资相关结论附固定免责声明。

### 2.2 最小闭环

只做知名经理的本地画像问答：

```bash
python scripts/famous_manager_importer.py knowledge 张坤
```

需要实时数据时，先搜索确认并加入名单，再更新；已在名单中的经理直接执行最后一条：

```bash
python scripts/manager_search.py "张坤" name --json
python scripts/roster_manager.py add <ID> 张坤 易方达基金
python scripts/monthly_updater.py update_one <ID> auto
```

`<ID>` 是占位符，从 `manager_search.py --json` 或 `roster_manager.py list` 取得。只有种子画像也可做 Sub-H 至 Sub-O，但必须标注“以下为知识库画像，实时重仓需更新后查看”。

### 2.3 路径、解释器与依赖

- 技能根目录是本文件所在目录；命令均在根目录执行，或把脚本改为绝对路径，不假设调用方当前目录。
- 优先使用 `python`；不可用或版本异常时改用 `py -3` / `py -3.11`。
- `requests` 缺失时脚本回退 urllib，`openpyxl` 缺失时导出回退 CSV；不要自动安装依赖。
- 东方财富不可达时只使用缓存并提示时效。不要为纯本地问答例行跑网络检测；报错时读 `references/troubleshooting.md`。
- 运行数据默认写入 `data/`。设置 `MY_FUND_MANAGER_DATA_DIR` 后，名单、档案、导出、历史、备份、公募索引缓存与 `runtime_status.json` 全部改道；种子库仍从技能目录读取。外部目录没有索引缓存且网络不可用时，公募搜索可能无结果，不会自动读取随包索引。

---

## 三、意图路由

更具体的专项意图优先于一般答疑；经理相关但意图不清时，只问一个能消除歧义的问题，不擅自运行更新。

| 用户意图 | 路由 | 典型触发 |
|---|---|---|
| 配置/新增/删除/查看经理 | Sub-A | 跟踪张坤、忘记萧楠、我的基金经理名单 |
| 导入知名经理种子库 | Sub-A | 导入知名经理、种子库、导入公募明星 |
| 风格蒸馏/一般风格答疑 | Sub-B | 蒸馏经理观点、张坤怎么投资、经理问答 |
| 重仓/业绩/投资范围/季报 | Sub-C | 十大重仓、经理业绩、最新季报 |
| 导出表格 | Sub-D | 导出名单、导出 Excel、重仓表格 |
| 全量/增量/过期更新 | Step 3 | 更新数据、智能更新、数据过期了 |
| 言论指纹/观点时序/对话记忆 | Sub-E | 口头禅、观点历史、立场漂移 |
| 能力评分/业绩归因/风险指标 | Sub-F | 夏普比率、最大回撤、能力评分 |
| 风格雷达/漂移/聚类/调仓 | Sub-G | 风格相似、风格漂移、换手率 |
| 市场点评 | Sub-H | XX 怎么看市场、点评行情 |
| 产品分析 | Sub-I | XX 的基金怎么样、持仓分析 |
| 个性化投资参考 | Sub-J | XX 建议怎么投资、我该怎么办 |
| 选股分析 | Sub-K | XX 会买这只股票吗、选股标准 |
| 组合构建/策略复刻 | Sub-L | 按 XX 风格构建组合、复制策略 |
| 风控框架 | Sub-M | XX 怎么风控、止损规则 |
| 研究流程 | Sub-N | XX 怎么研究公司、研究流程 |
| 数字经理全景 | Sub-O | XX 的完整画像、能力全景 |

**共享默认值**

| 参数 | 默认值 | 说明 |
|---|---|---|
| 名单上限 | 100 人 | `roster_manager.MAX_MANAGERS` |
| 种子库 | 99 位画像条目 | 四分类；实际导入数受名单与同名条目处理限制，以结果为准 |
| 数据源 | 东方财富 + AMAC | 无需 API Key |
| 蒸馏引擎 | `auto` | 当前等价 `rules`；对话 LLM 需显式 `llm` 或 `task` → `apply` |
| 重仓口径 | 跨产品去重排序 | 标注覆盖基金数与出现次数 |
| 更新模式 | smart_update | 检测规模、重仓、持仓报告期与近一年业绩，默认新鲜阈值 7 天 |
| 索引缓存 | 7 天 | 过期且网络失败时降级用旧缓存 |
| 并发数 | 8 | 抓取效率与反爬平衡 |

---

## 四、字段路径速查

四维画像与 13 项能力字段位于档案的 `seed_knowledge` 子对象，**不在档案顶层**。顶层 `investment_style` 在种子导入模板中只是空串占位，抓取创建的档案没有该键，蒸馏也不会回填。

| 逻辑内容 | 实际 JSON 路径 | 注意事项 |
|---|---|---|
| 投资风格/目标/代表性重仓 | `seed_knowledge.investment_style` / `investment_goals` / `signature_holdings` | 代表性重仓只用于风格刻画 |
| 标志性话术 | `seed_knowledge.rhetoric.{phrases,viewpoints,style}` | 顶层 `rhetoric` 是含种子蒸馏的写回产物 |
| 代表基金/风格标签 | `seed_knowledge.representative_fund` / `tags` | 顶层 `style_tags` 是另一套蒸馏产物 |
| 13 项能力字段 | `seed_knowledge.<字段名>` | 完整清单见 `references/roster-schema.md` |
| 实时十大重仓 | `top_holdings[]` | 抓取产物；档案没有 `all_holdings` 抓取产物 |
| 业绩 | `performance` | 抓取产物 |
| 第一人称人设 | `bio` / `viewpoint_human` / `style_dna` | `style_dna` 仅由 LLM 蒸馏写回 |
| 量化指标 | `speech_fingerprint` / `capability_scores` / `attribution` / `risk_metrics` / `style_radar` | 后置分析或独立 `--save` 写入，属于估算 |

未经种子库导入的经理没有 `seed_knowledge`，此时只使用真实存在的抓取与蒸馏字段。直接读档案或历史 JSONL 前，按需查看 `references/roster-schema.md`。

---

## 五、Sub-A：名单与种子库

流程：搜索 → 确认唯一对象 → 添加/删除/查看；知名经理可直接导入种子画像。

- 公募：东方财富 4,418 人索引，按姓名/产品/公司搜索。
- 私募：AMAC 公开产品，按管理人名/产品名搜索；不保证能按经理个人名命中。
- 多候选必须确认；同名不同公司的经理按公司核对。

```bash
python scripts/manager_search.py "<关键词>" [name/product/company/private/auto] [--json]
python scripts/roster_manager.py add <ID> <姓名> [公司]
python scripts/roster_manager.py remove <数字/amac_ID或姓名>
python scripts/roster_manager.py list
python scripts/roster_manager.py stale [天数]
python scripts/famous_manager_importer.py list [分类]
python scripts/famous_manager_importer.py knowledge <姓名>
python scripts/famous_manager_importer.py import_all [--fetch] [--force]
python scripts/famous_manager_importer.py import_category <分类> [--fetch] [--force]
python scripts/famous_manager_importer.py import_one <姓名> [--id X] [--fetch] [--force]
python scripts/famous_manager_importer.py import_and_fetch <姓名>
```

- 搜索类型缺省为 `auto`；`private` 用于 AMAC；`--json` 输出 `{"results":[...]}`。
- `--id` 优先于种子预填 ID；`--fetch` 导入后抓取；`--force` 覆盖同名条目。覆盖前核对目标。
- 当前导入器按姓名匹配种子：`import_all` 会对同名条目去重，`import_one` 也只取首个姓名匹配项。同名但公司不同的条目不能仅靠 `--id` 选择；返回公司不符时停止，不要强行覆盖或宣称已完整导入。
- ID 补全失败时生成 `pending_<前缀>_<8位哈希>`；之后可用 `import_one <姓名> --id <ID> --force` 修正首个同名条目。`remove` 的 ID 形式目前只支持纯数字和 `amac_` 前缀，其他自定义 ID 需按姓名删除并先核对同名项。
- 分类：公募明星 32、私募百亿 20、QDII海外 15、当红经理 32（含 2026 最火 30 位）。
- 导入会把四维画像与 13 项能力字段写入 `seed_knowledge`。`knowledge` 当前只打印投资风格、代表性重仓、话术与备注；投资目标需读取种子 JSON 或导入后的档案。

---

## 六、Sub-B：风格蒸馏与一般答疑

```bash
python scripts/monthly_updater.py update_one <经理ID> auto
python scripts/distill_manager.py detect
python scripts/distill_manager.py task <经理ID>                # 生成 LLM 蒸馏任务
python scripts/distill_manager.py apply <经理ID> <结果JSON|->   # Agent 产出的 JSON 写回档案
python scripts/distill_manager.py distill <经理ID> [auto/rules/llm]
```

| 引擎 | 实际行为 |
|---|---|
| `auto` | 恒等于 `rules`，不会自动调用对话 LLM |
| `rules` | 零依赖离线规则；有种子的档案自动融合画像 |
| `llm` | 生成任务，等同 `task`；Agent 完成后必须 `apply` |

- `rules+seed` 是 `seed_knowledge.investment_style` 非空时的输出标记，**不是**可传入的引擎值。
- 规则引擎写回 `bio`、`viewpoint_human`、`style_tags`、`style_code`、`industry_preference`、`specialty`；有种子时另写顶层 `rhetoric` 与 `seed_enhanced`。
- LLM 蒸馏额外写回 `style_dna`；`apply` 接受 JSON 文件路径或 `-`（标准输入）。只生成 `task` 而没有 `apply`，不算蒸馏完成。
- 执行 LLM 蒸馏或需要答疑 Prompt 时读 `references/distill-prompts.md`，不要凭空设计不兼容的写回结构。
- 一般答疑读取 `bio` / `viewpoint_human` / `style_dna` / `top_holdings` 与 `seed_knowledge`；未抓实时数据时明确使用知识库画像。

---

## 七、Sub-C：重仓、业绩与季报

| 数据 | 命令 |
|---|---|
| 经理维度十大重仓 | `python scripts/fetch_holdings.py manager <经理ID>` |
| 单基金十大重仓 | `python scripts/fetch_holdings.py fund <基金代码> [stock/bond/fund]` |
| 投资策略与范围 | `python scripts/fetch_reports.py strategy <基金代码>` |
| 最新定期报告 | `python scripts/fetch_reports.py latest <基金代码>` |
| 基金公告 | `python scripts/fetch_reports.py announce <基金代码>` |
| 单基金业绩 | `python scripts/fetch_performance.py fund <基金代码>` |
| 经理维度业绩聚合 | `python scripts/fetch_performance.py manager <经理ID>` |

经理维度当前只聚合股票；债券/基金持仓使用单基金 `fund` 命令。只需查询并展示时用 `fetch_holdings.py manager`；需要写入档案、继续蒸馏或导出时，用 `monthly_updater.py update_one` 完成写盘。若 `update_one` 已成功，直接读已保存的 `top_holdings`，不为同一请求重复抓取。

`latest` 优先取季报，无季报时可能回退到其他定期报告，展示前必须核对实际标题，不能一律称为季报。

展示报告期、覆盖基金数和更新时间。成立不足 3 年时，`近3年` 字段是成立以来累计收益，必须同时展示 `returns_note`，不能当作标准 3 年收益，也不用空值冒充 0。端点、编码与反爬细节按需读 `references/data-sources.md`。

---

## 八、Sub-D：表格导出

```bash
python scripts/export_table.py auto [输出路径]     # Excel 优先，缺少 openpyxl 时回退 CSV
python scripts/export_table.py excel [输出路径]    # .xlsx 文件或目录
python scripts/export_table.py csv [输出目录]      # 目录，产出 3 个 CSV
```

默认输出到运行数据目录的 `exports/`。**导出范围是当前整个名单，不会自动只导出最近查询的经理**；Excel 含名单、投资风格、十大重仓、业绩 4 个 sheet，CSV 为 3 个文件。用户明确只要单经理时，说明当前导出器不支持该筛选，不能把全名单文件称为单经理文件。

导出读取的是已保存名单与档案，不是上一条命令的终端输出；若要把刚抓取的数据写入表格，先通过 `monthly_updater.py update_one <经理ID> auto` 完成写盘并核验，再导出。导出前确认名单/档案非空，导出后报告真实文件路径、格式与覆盖范围；写盘失败时说明是否已回退 CSV，不声称 Excel 已生成。标签和结构化字段会压平成可读文本。

---

## 九、Step 3：更新、备份与维护

| 模式 | 命令 | 适用 |
|---|---|---|
| 智能增量 | `python scripts/monthly_updater.py smart_update [天数]` | 日常，只蒸馏有变化的经理，默认 7 天 |
| 全量 | `python scripts/monthly_updater.py update_all [auto/rules/llm]` | 首次建库或大版本刷新 |
| 过期更新 | `python scripts/monthly_updater.py stale [天数]` | 刷新超过 N 天未更新的经理，默认 30 天 |
| 单经理 | `python scripts/monthly_updater.py update_one <ID> [引擎]` | 新增/临时刷新 |
| 运行状态 | `python scripts/monthly_updater.py status` | 刷新并查看 `runtime_status.json`，不改源码版本 |
| 定时说明 | `python scripts/monthly_updater.py schedule` | 查看 5 种定时配置方式 |
| 备份 | `python scripts/data_backup.py backup` | 备份名单、档案、导出与历史 |
| 备份列表 | `python scripts/data_backup.py list` | 列出可恢复的备份 |
| 恢复 | `python scripts/data_backup.py restore <备份zip> [--overwrite]` | 默认跳过已有文件 |

- 天数须为非负整数；非法值返回用法提示，负值收敛为 0。
- 变化检测当前覆盖管理规模、重仓、持仓报告期与近一年业绩，不比较策略正文或季报公告。后置分析在 `update_one` / `update_all` / `stale` 及 `smart_update` 的变化分支成功后执行；无变化分支只刷新时间戳。
- 后置钩子写回言论指纹、能力评分、归因与风险指标，并追加风格雷达历史；它不把 `style_radar` 写进档案。聚类或读取档案雷达前，先运行 `style_radar.py <经理ID> --save`。
- 任一数据源或产品失败时保留旧档案与 `last_refresh`；部分写盘会回滚并标记 `stale`，成功后恢复 `distilled`。空重仓、空策略或空业绩不覆盖旧档案。
- 恢复先校验并暂存，失败自动回滚。使用 `--overwrite` 前先确认备份与目标目录。
- 定时任务只有实际创建成功才能称为“已设置”；仅打印 cron 表达式时明确说“配置示例”。示例：`0 9 1 * *` 表示每月 1 日 09:00。

---

## 十、Sub-E/F/G：量化建模与只读 MCP

`.mcp.json` 声明纯标准库 stdio MCP Server；它只读，不写名单或档案，协议 `stdout` 只输出 JSON-RPC 帧，业务日志走 stderr。

| 工具组 | 工具 |
|---|---|
| 种子库 | `list_seed_managers`、`search_seed_managers`、`get_seed_manager` |
| 本地数据 | `list_roster`、`get_manager_profile`、`get_data_status` |
| 对比分析 | `compare_managers`、`get_manager_metrics`、`find_similar_managers` |
| 历史与记忆 | `detect_style_drift`、`get_turnover_changes`、`get_qa_context` |

```bash
python scripts/mcp_server.py --check

# Sub-E：言论指纹 / 观点时序 / 问答记忆
python scripts/speech_fingerprint.py <经理ID> --save
python scripts/viewpoint_tracker.py record <经理ID> --text "<观点>" [--date YYYY-MM-DD] [--type 季报]
python scripts/viewpoint_tracker.py history <经理ID> [--limit 8]
python scripts/viewpoint_tracker.py drift <经理ID>
python scripts/viewpoint_tracker.py timeline <经理ID> [--limit 8]
python scripts/qa_memory.py search <经理ID> --question "<问题>" [--top-k 3]
python scripts/qa_memory.py record <经理ID> --question "<问题>" --answer "<回答>" [--topic 主题]
python scripts/qa_memory.py summarize <经理ID> [--since YYYY-MM-DD]

# Sub-F：能力 / 归因 / 风险
python scripts/capability_score.py <经理ID> --save
python scripts/capability_score.py --all [--save]
python scripts/performance_attribution.py <经理ID> [--save]
python scripts/risk_metrics.py <经理ID> --save

# Sub-G：风格 / 漂移 / 聚类 / 调仓
python scripts/style_radar.py <经理ID> --save [--no-render]
python scripts/style_drift.py record <经理ID>
python scripts/style_drift.py drift <经理ID> [--threshold 15]
python scripts/style_drift.py report <经理ID>
python scripts/style_cluster.py similar <经理ID> [--top-k 5]
python scripts/style_cluster.py cluster_all [--k 4]
python scripts/turnover_tracker.py snapshot <经理ID>
python scripts/turnover_tracker.py changes <经理ID>
python scripts/turnover_tracker.py turnover <经理ID>

# 2–4 位经理并排对比
python scripts/manager_compare.py <ID1> <ID2> [ID3 ID4] [--format text|json]
```

| 层 | 输出 |
|---|---|
| 言论 | 句长、第一人称密度、数据驱动、确定性；观点时序与立场漂移；相似问答检索 |
| 能力 | 选股 35% + 择时 25% + 风控 20% + 稳定 20% → composite 0-100；简化 Brinson 归因 |
| 风险 | 最大回撤、夏普、Calmar、Sortino；滚动窗口按不重叠区间计算 |
| 风格 | 6 维雷达、欧氏漂移阈值 15、KMeans + 中心化余弦聚类、季度调仓快照 |

**量化口径：** 展示持仓占比时使用 `avg_ratio`（单基金口径），`total_ratio` 是跨产品求和，可超过 100，只适合跨产品排序。当前规则集中度/行业描述、换手与重仓变化检测仍有读取 `total_ratio` 的分支，管理多只产品时结果可能被放大，必须作为已知限制披露，不能宣称全模块口径一致。归因三项恒等于总收益，择时吸收残差。能力评分、归因和风险指标都是公开披露样本上的估算，样本不足时须标注失真风险与样本区间。

清理脚本默认只预览，`--execute` 才真正删除；`--quiet` 只静默输出，不绕过预览：

```bash
python scripts/cleanup_cache.py [--execute] [--quiet]      # 仅 Python/pytest 字节码缓存
python scripts/cleanup_test_data.py [--execute] [--force]  # 名单中的测试条目
```

---

## 十一、Sub-H 至 Sub-O：经理视角深度玩法

这些能力由 Agent 按档案字段生成，不需要额外脚本。路由命中时读 `references/manager-playbooks.md`；能力字段统一走 `seed_knowledge.<字段名>`。

| 编号 | 能力 | 读取字段 | 输出要点 |
|---|---|---|---|
| H | 市场点评 | `market_commentary_style` + `rhetoric` + 重仓 | 市场概况 → 板块 → 持仓影响 → 展望 |
| I | 产品分析 | `product_analysis_approach` + 重仓 + 业绩 | 概况 → 策略 → 持仓逻辑 → 业绩 → 风险 |
| J | 个性化投资参考 | `advice_philosophy` + `investment_goals` | 先确认风险偏好/期限/回撤，再给方向与风险 |
| K | 选股分析 | `stock_selection_criteria` + `decision_framework` | 标准核对 → 框架评估 → 估值 → 匹配结论 |
| L | 组合构建 | `portfolio_construction` + `position_sizing` | 集中度 → 核心/卫星 → 行业 → 仓位原则 |
| M | 风控框架 | `risk_management` + `entry_exit_criteria` | 风控逻辑 → 风险检查 → 调整方向 → 纪律 |
| N | 研究流程 | `research_process` + `stock_selection_criteria` | 行业 → 企业 → 估值 → 决策 |
| O | 数字经理全景 | 全部画像字段 | 16 维结构化画像 + 免责声明 |

引用观点时区分“公开资料提炼”与“实时抓取 + 日期”。涉及个股只做风格与标准分析，不给买卖指令或目标价。个性化配置缺少风险偏好、期限或可承受回撤时先询问，不替用户假设；用户风险约束优先于经理风格，可承受回撤是设计约束，不是实际回撤保证。

---

## 十二、输出规范与免责声明

按需裁剪，不为简单问题堆完整模板。只有 Sub-O 或用户明确要求完整报告时才使用全部结构：

```text
1. 经理档案：姓名/公司/类型/规模/代表基金/任职回报
2. 投资风格 DNA：风格标签/决策框架/能力圈/风格码
3. 投资目标：长期回报目标/风控策略
4. 标志性话术：口头禅/代表观点/沟通风格
5. 十大重仓：排名/代码/名称/占比/覆盖基金数（报告期与来源）
6. 业绩：近1月/3月/6月/1年/3年/今年以来（截止日）
7. 风险与免责声明
```

**证据标签示例：**

- `[知识库画像｜数据截至 2026-09-16]`
- `[实时抓取｜报告期 2026-06-30｜抓取时间 YYYY-MM-DD HH:mm]`
- `[量化估算｜样本区间 YYYY-MM-DD 至 YYYY-MM-DD]`

**风格模拟开头示例：** “以下是基于张坤公开资料与现有数据的风格模拟，不代表其本人观点。” 随后才用第一人称回答。

**固定免责声明：** 以上仅供辅助参考，不构成投资建议。数据可能滞后，持仓每季度更新，投资有风险。

---

## 十三、参考文档（按需加载）

不要一次读完参考库；只加载当前任务需要的一份。已读内容不要重复读取。

| 文件 | 何时读 | 内容 |
|---|---|---|
| `references/manager-playbooks.md` | Sub-H 至 Sub-O | 完整框架、字段映射、口吻示例、禁止事项 |
| `references/distill-prompts.md` | LLM 蒸馏或答疑 Prompt | 季报转人话、思维 DNA、答疑 Prompt、规则关键词 |
| `references/data-sources.md` | 抓取失败/扩展数据源 | 东方财富/天天基金/AMAC 端点、反爬与编码 |
| `references/roster-schema.md` | 直接读档案或历史 JSONL | roster、档案、种子库、change_log 与时序口径 |
| `references/troubleshooting.md` | 报错、环境适配、数据质量或已知实现限制 | 常见错误、当前行为边界、环境适配、估算口径 |
