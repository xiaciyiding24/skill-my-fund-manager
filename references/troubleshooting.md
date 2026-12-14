# 故障排查

## 常见错误速查

| 症状 | 原因 | 解决 |
|------|------|------|
| `ModuleNotFoundError: requests` | requests 未安装 | 无需安装；脚本自动回退 urllib 标准库。若需 requests 加速，可由用户自行安装 |
| `ModuleNotFoundError: openpyxl` | Excel 导出依赖缺失 | 无需安装；使用 CSV 格式（`export_table.py csv`），或由用户自行安装 openpyxl |
| 东方财富返回 403 | 反爬检测 | 检查 User-Agent/Referer；增加延迟；稍后重试 |
| 经理搜索无结果 | 姓名不准确或索引过期 | 用基金代码/产品名搜索；或删除 `data/manager_index.json` 后重跑 `manager_search.py`，会自动重建索引（缓存期 7 天） |
| 重仓数据为空 | 基金无股票持仓（债券型/货币型） | 正常现象；检查基金类型 |
| 业绩数据缺失 | pingzhongdata 不可达或基金代码错误 | 检查网络；确认基金代码正确 |
| 蒸馏质量低 | 使用规则引擎 | 优先走对话 LLM：`distill_manager.py task <id>` 生成任务，Agent 产出结果后用 `distill_manager.py apply <id> <结果JSON>` 写回 |
| LLM 蒸馏结果没写进档案 | 只调用了 `task` 没调用 `apply` | `apply` 支持文件路径或 `-`（标准输入）；非法 JSON 会直接报错退出 |
| 名单已满 | 达到 100 人上限 | 先删除一些经理 `roster_manager.py remove <id>`；种子库全量导入会占 99 个名额 |
| 私募经理搜不到 | AMAC 索引的是产品与管理人，不是经理个人名 | 改搜管理人名称（如"高毅资产"）或产品名；仍无结果说明该私募未公开披露 |
| 重复添加同一经理 | 同名不同公司 | 用 `manager_search.py` 拿到确切经理 ID 再 `add`；种子库同名条目需按公司核对 |
| 测试后目录多了 `__pycache__`/`.pytest_cache` | 裸跑 pytest 会落缓存（上传按二进制拒收） | 用 `python runtests.py` 跑测试；交付前 `python clean.py --check` |
| 想在别处读写运行数据 | 默认写包内 `data/` | 设 `MY_FUND_MANAGER_DATA_DIR=<目录>`，名单/档案/导出/历史全部改道 |
| 想看最近更新结果 | 运行期状态未写入 | 执行 `python scripts/monthly_updater.py status`，读取 `data/runtime_status.json`（或 `MY_FUND_MANAGER_DATA_DIR` 指定目录） |
| SKILL.md 版本未更新 | 运行期更新不再改源码版本 | 源码版本只随发布修改；`monthly_updater.py status` 记录本次运行所用的技能版本与名单摘要 |
| 读不到 `market_commentary_style` 等能力字段 | 字段在档案的 `seed_knowledge` 子对象内，不在顶层 | 改读 `seed_knowledge.<字段名>`；若该经理未经种子库导入，则 `seed_knowledge` 为空，需先 `famous_manager_importer.py import_one <姓名>` |
| 顶层 `investment_style` 是空的 | 模板占位符，蒸馏不回填 | 真实值在 `seed_knowledge.investment_style` |
| 想给全名单打能力分 | 单经理模式不便覆盖全体 | `python scripts/capability_score.py --all [--save]` |
| 误删运行数据 | 清理脚本默认是预览模式 | `cleanup_cache.py` / `cleanup_test_data.py` **不加 `--execute` 只预览**，加 `--execute` 才真正删除；`--quiet` 只静默输出，不绕过预览。另：`cleanup_cache.py` 清的是 Python/pytest 字节码缓存，不碰抓取数据 |
| `the following arguments are required: manager_id` | `record` / `summarize` 子命令也要经理 ID | 用 `viewpoint_tracker.py record <经理ID> --text "<观点>"`、`qa_memory.py record <经理ID> --question ... --answer ...`、`qa_memory.py summarize <经理ID>` |
| 离线导入后多名经理档案互相覆盖 | 早期版本把中文名塌缩成同一个 `pending_` ID | 现为 `pending_<拼音/英文前缀>_<8位哈希>`，一人一档；`--id <ID>` 可显式指定并优先于种子库预填 ID |
| `stale`/`smart_update` 天数传了字母或负数 | CLI 天数解析 | 现会给出用法并返回非零；负值收敛为 0，不会再反转新鲜度语义 |
| 索引缓存缺 `meta.count` | 缓存文件不完整 | 现按 `managers` 实际条数回落并用新鲜缓存；格式异常则重建 |
| 调仓变化/换手率始终为空或 0 | 最新快照与当前持仓相同 | `turnover_tracker._previous_snapshot()` 会跳过与当前持仓相同的快照，取真正上一期 |
| MCP 服务收到畸形请求后无响应 | `params` 非对象会抛异常 | 现返回 `-32602`，单条坏消息不终止 stdio 服务 |

## 当前版本的已知实现限制

以下是文档与代码核对后确认的行为边界。本次仅校准文档，不把这些限制描述成已修复功能：

- **同名种子导入：** `import_all` 按姓名去重，`import_one` 只取首个姓名完全匹配的种子条目。同名不同公司时，不能用 `--id` 选择第二个画像；公司不符就停止，不要用 `--force` 猜测覆盖。
- **自定义 ID 删除：** `roster_manager.py remove` 只有纯数字或 `amac_` 前缀参数按 ID 处理；`pending_` 和其他自定义 ID 当前需按姓名删除，同名时先核对名单。
- **外部目录索引：** 设置 `MY_FUND_MANAGER_DATA_DIR` 后，索引只读该运行目录。没有缓存且离线时，即使包内有索引也可能搜索无结果。
- **经理持仓类型：** `fetch_holdings.py manager` 当前只聚合股票；债券与基金持仓用 `fetch_holdings.py fund <代码> bond|fund`。
- **定期报告回退：** `fetch_reports.py latest` 优先季报，无季报时可能返回其他最新定期报告；必须核对标题，不能直接标为季报。
- **成立不足 3 年：** `近3年` 会写入成立以来累计值，并附 `returns_note`；展示时保留该说明，不当作标准 3 年收益。
- **风格雷达写回：** 更新后置钩子只追加雷达历史，不写档案的 `style_radar`；聚类或全景需要该字段时，先运行 `python scripts/style_radar.py <经理ID> --save`。
- **智能更新范围：** 变化检测比较管理规模、重仓、持仓报告期与近一年业绩，不比较策略正文或季报公告。
- **权重例外：** 规则集中度/行业描述、换手与重仓占比变化检测仍使用 `total_ratio`；多产品结果可能被放大。展示占比使用 `avg_ratio`，并把上述结果标为有口径限制的估算。
- **LLM 种子标记：** `seed_enhanced` 只有结果显式提供真值时才写入，不会因为提供了 `rhetoric` 就自动出现。
- **本地画像查看：** `famous_manager_importer.py knowledge` 当前不打印投资目标；需要时读取种子 JSON 或导入后的 `seed_knowledge.investment_goals`。
- **状态查询：** `monthly_updater.py status` 会刷新 `recorded_at`，并保留已有 `last_update`；只有从未记录更新时该字段才为空对象。

## 环境适配

### Windows + Git Bash
- 路径用正斜杠 `/` 或双反斜杠 `\\`
- Python 命令为 `python`（不是 `python3`）
- 脚本内路径用 `os.path.join` 自动处理

### Linux / Mac
- Python 命令可能为 `python3`
- 路径用正斜杠 `/`

### 无网络环境
- 只能使用当前运行目录已有的经理索引和已保存档案；外部目录无索引缓存时不能依赖包内副本兜底
- 脚本自动蒸馏使用规则引擎；已有材料也可由 Agent 按 `task` → `apply` 完成 LLM 蒸馏，不依赖抓取网络
- 无法获取最新重仓和业绩，不能把旧缓存标成当前数据

## 数据质量提示

- **规则引擎（`rules`）**：只生成风格标签、风格码与基础简介，质量有限；离线可用、零依赖。
- **规则 + 种子（输出标记 `rules+seed`）**：`seed_knowledge.investment_style` 非空时**自动启用**，会融合知识库的投资风格/目标/话术生成第一人称人设，画像明显更饱满，并写回顶层 `rhetoric` 与 `seed_enhanced`。`rules+seed` 是输出里的 `engine` 标记，**不是**可传给脚本的引擎值（传入会报「未知引擎」）。
- **对话 LLM（`llm`）**：质量最高，能生成完整思维 DNA（含 `style_dna`）；`task` 生成任务 → `apply` 写回。
- **`auto` 的真实行为**：等价 `rules`（`detect_distill_engine` 不检测对话 LLM）。要走 LLM 必须显式 `distill <ID> llm`，或走 `task` → `apply`。
- 建议：首次添加经理后让 LLM 蒸馏一次，后续增量更新用规则引擎即可。
- **能力评分/业绩归因/风险指标都是估算**：基于已抓取的重仓与阶段收益样本，样本少时置信度低；呈现时必须说明是估算口径，不得包装成官方披露数据。
- **知识库画像不是实时数据**：`signature_holdings` 用于刻画风格；实时十大重仓、业绩、季报一律以抓取结果为准并标注报告期。
