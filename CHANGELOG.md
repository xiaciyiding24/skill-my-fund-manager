# CHANGELOG

## [6.3.0] - 2026-12-14

### 技能入口与文档优化（重点）

- `SKILL.md` 重构信息架构：新增「快速开始 · 最小闭环」「全流程决策规则」「参考文档按需加载」三块，把环境检测、路径约定并入上手章节；命令表按子流程对齐实际 CLI，仍控制在 450 行上限内。
- 修正 3 条照抄必然失败的 CLI 示例：`viewpoint_tracker.py record`、`qa_memory.py record`、`qa_memory.py summarize` 补回必填 `<经理ID>`；`manager-playbooks.md` 与 `agents/my-fund-manager.md` 同步口径。
- 修正字段路径描述：顶层 `rhetoric` 由 `rules+seed` 或 LLM 蒸馏写回（并非 LLM 专属）；档案无 `all_holdings` 抓取产物；顶层 `investment_style` 的「恒为空串」收窄为「种子导入模板为空串、抓取创建的档案无该键、蒸馏均不回填」；`rules+seed` 触发条件收窄为 `seed_knowledge.investment_style` 非空。
- 修正引擎语义：`references/distill-prompts.md` 的「对话 LLM 优先 → 规则引擎 fallback」改为 `auto` ≡ `rules`、LLM 需显式 `llm` / `task`→`apply`；`references/troubleshooting.md` 同步。
- 修正行为描述：`_post_update_hooks` 原称「每次更新」，实际 `smart_update` 不走钩子；本版在 `smart_update` 变化分支补齐后置分析，并在 `SKILL.md`、`README.md`、`references/roster-schema.md` 中写明「无变化分支只刷新时间戳」。`status` 明确会刷新 `recorded_at`。
- 修正清理脚本语义：`cleanup_cache.py` 清的是 Python/pytest 字节码缓存而非「抓取缓存」，文档不再把它叫作抓取缓存清理器；`--quiet` 的绕过行为见下方功能修复。
- `references/roster-schema.md` 新增「运行期历史目录与 ID 清洗」小节；`references/data-sources.md` 把索引缓存路径改为运行数据目录口径；`references/troubleshooting.md` 新增 6 类新症状与处理；`README.md` 补最小闭环、命令契约陷阱、MCP 畸形请求与按需加载说明。
- 版本链统一到 6.3.0（plugin / SKILL / agent / README / CHANGELOG / roster-schema 示例）；合规闸补上 `mcp_server.py` 与 CLI 必填 ID、预览语义断言。
- 同日进行第二轮 Markdown 精简：明确「解析意图 → 确认经理 → 读取本地 → 按需抓取 → 标注证据」执行主循环，拆分一般答疑、个性化建议与组合构建的路由；增加第一人称角色模拟声明，避免把模拟文本当作经理本人言论。
- 将 `SKILL.md` 定为唯一命令契约，移除重复的脚本/维护索引；Agent 改为引用主文件而非复制整套 CLI，README 增加文档分工与按需更新说明。纯文档优化，不改脚本、运行数据或数据格式。
- 对照当前实现校准文档承诺：同名种子导入、自定义 ID 删除、外部目录索引缓存、经理股票聚合、定期报告回退、成立以来收益说明、雷达保存、智能更新范围、权重例外、LLM 种子标记、状态保留与 `knowledge` 输出。已知限制集中写入 `references/troubleshooting.md`，不将代码偏差包装成已修复功能。
- `references/distill-prompts.md` 新增 LLM 结果 JSON 写回契约与核验步骤；答疑 Prompt 和深度玩法增加风格模拟披露，个性化组合在缺少风险偏好/期限/回撤信息时先询问。
- 场景验收覆盖本地风格问答、最新重仓 + 导出、带风险约束的组合构建；据此明确 `update_one` 与 `fetch_holdings` 的写盘分工、内置导出覆盖整个名单，以及用户风险约束优先且不代表回撤保证。

### 功能修复

- **历史路径安全**：`qa_memory.py`、`viewpoint_tracker.py`、`turnover_tracker.py`、`style_drift.py` 的 `_path()` 统一改用 `_common.safe_manager_id()`，与 `managers/{id}.json` 同口径；此前带 `..`、斜杠或盘符的 ID 可把 JSONL 写到运行数据目录之外。
- **MCP 健壮性**：`handle_request()` 对非对象 `params` 返回 `-32602`，`serve()` 增加顶层保护；此前一条畸形消息会抛 `AttributeError` 并终止 stdio 服务。
- **预览保护**：`cleanup_cache.py --quiet` 不再绕过 `--execute` 直接删除，改为只静默输出；`capability_score.py`、`style_radar.py --no-render` 的 help 文案与实现对齐。
- **种子导入**：`import_one --id` 末尾缺值不再抛 `IndexError`（返回用法提示）；用户显式 ID 优先于种子库预填 ID；ID 补全失败时中文名不再全部塌缩成同一个 `pending_`，改为 `pending_<前缀>_<8位哈希>` 一人一档。
- **导出与汇总容错**：`export_table.py` 用 `_as_list_text()` 归一化 `style_tags` / `industry_preference`，字符串不再被逐字拆成 CSV；`fetch_performance._summarize_performance()` 用归一化数值比较最佳/最差基金，字符串与 float 混用不再抛 `TypeError`。
- **更新与备份**：`monthly_updater._parse_days()` 校验天数并收敛负值（非法值返回用法提示而非 traceback）、`roster_manager.py stale` 同步；`data_backup.py` 的 `restore` 被拒绝时返回非零退出码。
- **换手追踪**：新增 `turnover_tracker._previous_snapshot()`，跳过与当前持仓相同的最新快照、取真正上一期；此前生产顺序「先写新持仓、再 snapshot」导致 `track_changes()` / `compute_turnover_rate()` 恒为空/0。
- **索引与 JSON 读写**：`build_manager_index()` 对缺 `meta.count` 或损坏 `meta` 的缓存按 `managers` 实际条数回落，不再被上层吞成「搜索无结果」；`read_json()` 覆盖 `OSError`/`UnicodeDecodeError`，`write_json()` 改用唯一临时文件 + `fsync` + `os.replace`，避免并发写互相截断。
- **运行期路径动态化**：`manager_search` 索引缓存与 `export_table` 名单/导出目录不再在导入时绑定路径常量，改为 `_index_path()` / `_roster_path()` / `_exports_dir()` 动态读取 `_common`；运行期数据目录被改道（`MY_FUND_MANAGER_DATA_DIR` / 测试隔离）后，索引缓存、名单读取与导出写盘都跟随当前目录，不再写回旧位置。
- **子进程编码**：`famous_manager_importer` 的两处子进程统一注入 `PYTHONIOENCODING=utf-8`，并捕获 `UnicodeDecodeError`；中文 Windows 上 `--json` 输出解码失败不再中断导入。
- **字符串守卫**：新增 `_common.as_code_list()`；`fetch_holdings` / `fetch_performance` / `fetch_reports` / `manager_search` 对字符串型 `fund_codes` / `fund_names` 先归一化，不再逐字迭代（此前 "易方达蓝筹精选混合" 会匹配出 `管理产品'易'` 这类伪结果）。
- **CLI 与导出健壮性**：`distill_manager` CLI 主体函数化为 `main(argv)`（可测试、可程序化调用），`task` / `distill` / `fetch_reports` / `fetch_performance` 缺参时返回用法提示而非 `IndexError`；Excel 写盘失败（占用/权限/磁盘满）自动回退 CSV；`apply_distill_result` 中 `mark_distilled` 失败降级为告警日志，不再静默吞掉。
- **合规闸误报**：`monthly_updater.py status` / 更新汇总正常产生的 `data/runtime_status.json` 加入 `DATA_ROOT_FILES` 白名单（仍不随包分发），不再被判为「未登记文件」。

### 量化分析模块修正（第三批）

- **归因自洽**：`performance_attribution` 改为「行业暴露 + 选股超额 + 择时 ≡ 总收益」——择时吸收残差，四舍五入后再做一次配平。旧实现只在三项与总收益同号时缩放，异号时完全不调整，约 20% 的输入下加总与总收益偏离。
- **持仓权重口径**：集中度、行业暴露、选股加成统一改用 `avg_ratio`（单基金口径）。`total_ratio` 是该股在经理全部在管产品上的占比之和（实测两位经理 top10 合计分别为 148.35 / 204.73），任何固定阈值都会被恒定触发，导致风格雷达的集中度维度在真实档案上零判别力。新增 `_common.holding_weight(holding, field)` 统一取值，旧档案缺 `avg_ratio` 时回退。
- **聚类健壮性**：`style_cluster._euclidean` 维度不等改为返回无穷远（原返回 0.0，会把异维点当成「最近」）；`_kmeans` 按最小公共维度截断，修复维度不齐时的 `IndexError`。
- **雷达维度固定**：新增 `_common.RADAR_DIMENSIONS`，`style_cluster` / `style_drift` 按固定顺序展开，不再依赖 `dict` 键序——键序不同的语义相同向量此前会得到 −1.0 的余弦相似度。
- **收益解析**：`capability_score._parse_return` 显式判空（数值 0 是合法收益，此前被 `not 0` 吞掉当成缺数，与字符串 `"0"` 得出两套分数），并用 `math.isfinite` 拦截 NaN/inf——NaN 会让 `min/max` 失效，四维全部变成 100 分，完美掩盖数据缺失。
- **评分单调性**：稳定性评分在「完全平稳」时改给高分（旧实现给 50 分，而微小偏离因 `max(vol_proxy, 1.0)` 下限拿到 100 分，评分与稳定性反相关）；风控评分改用带枢轴的线性映射，近 1 年 ≥5% 的经理不再全部压成 100 分。
- **类型容错**：`viewpoint_tracker` / `speech_fingerprint` 对 `viewpoint_human` / `bio` / `strategy_texts` 的 str / list / dict 形态统一用 `_common.as_text` 归一；`style_radar` 的 `industry_preference` 字符串不再被逐字迭代（此前 `"消费"` 迭代出「消」「费」，静默回落中性分）。
- **关键词计数**：`speech_fingerprint` / `style_radar` 的英文关键词改用非字母数字边界（`PE` 不再命中 `PERFORMANCE`，`ROE` 不再命中 `ROSE`），中文关键词按区间去重避免重叠双计（「低估值」不再同时算作「低估值」+「估值」）。
- **分句修正**：言论指纹的句子切分不再把小数点当句号（`12.5%` 曾被切碎导致句长失真、金句全丢）。
- **对比与记忆**：`manager_compare` 的「共识」按不同经理数判定（同一经理的重复行不再算作多人共识）；`qa_memory.summarize` 容忍缺 `ts` 的记录；`qa_memory.search_similar` 同分时取最近记录（QA 记忆的目的是避免重复回答）。

### 交付卫生

- 新增合规闸：一次性迁移脚本 `upgrade_seed_*.py` 不得进入交付白名单，运行脚本不得引用它们；持仓权重口径必须在 `SKILL.md` 与 `references/roster-schema.md` 中声明。
- `references/roster-schema.md` 的 `top_holdings` 示例补齐 `avg_ratio` / `funds` / `ratios` 字段，并新增「持仓权重口径」说明。

### 测试

- **测试双层化**：CLI/协议冒烟拆成「进程内层 + 子进程层」。进程内层直接调用 `distill_manager.main(argv)`、`manager_search.main()`、`data_backup.main()` 与 `mcp_server.main()/serve()`（stdin/stdout 用内存流替换），在禁止启动子进程的安全沙箱内也能完整覆盖退出码、用法提示、JSON 输出与 stdio 协议；子进程层（真实 `python scripts/...` 端到端）用 `skipif` 探测 `PermissionError`，环境允许时才运行，受限环境下优雅跳过而不是失败。9 个此前因沙箱 `PermissionError: [WinError 5]` 失败的用例全部修复。
- **测试入口加固**：`runtests.py` 启动 pytest 子进程被拒绝（`PermissionError`）时，自动回退为进程内 `pytest.main()`（同样设置 `PYTHONDONTWRITEBYTECODE`、不落缓存），受限环境下 README 的唯一测试入口仍然可用。
- 新增 14 项纯离线回归（追加到 `tests/test_bug_fixes.py`），覆盖上述 ID 清洗、MCP 畸形请求与 stdio 存活、预览保护、缓存回落、`--id` 覆盖、中文名唯一 ID、混合类型业绩汇总、字符串标签导出、恢复拒绝退出码、天数边界、生产顺序下的调仓检测；第二批 8 项覆盖动态路径跟随、`as_code_list` 守卫、字符串产品名匹配、子进程 UTF-8 与解码容错、蒸馏 CLI 缺参、`mark_distilled` 降级、Excel 写盘回退；第三批新增 `tests/test_analytics_robustness.py`（20 项）覆盖归因自洽、KMeans 维度不齐、雷达键序无关、NaN/inf/0 收益、评分单调性、权重口径、list/dict 观点容错、重叠共识、问答时间戳与同分取最近。
- 全量测试离线运行：本机验证 **332 通过 / 6 跳过 / 0 失败**（跳过项为子进程冒烟与外置头像检查）。

### 兼容性

- 名单、档案、导出、历史 JSONL 的文件格式不变；新增 ID 清洗只影响含非法字符的 ID（此前这类文件本就不应写出）。
- 种子库仍为 99 位（32/20/15/32），公募索引 4,418 人、缓存日期 2026-12-08；12 个 MCP 工具、名单上限 100、25 个运行脚本与 5 份参考文档不变。

## [6.2.0] - 2026-12-08

### 字段路径纠偏（重点）

- 新增 `SKILL.md` 第四节「字段路径速查」：四维画像与 13 项能力字段实际存放在经理档案的 **`seed_knowledge` 子对象**内（`seed_knowledge.investment_style`、`seed_knowledge.market_commentary_style` 等），**不在档案顶层**；顶层 `investment_style` 是空串占位。此前 `SKILL.md`、`agents/my-fund-manager.md` 与 `references/manager-playbooks.md` 均按顶层字段描述，导致 Sub-H 至 Sub-O 读不到人设素材。
- `references/roster-schema.md` 补齐 `seed_knowledge` 与顶层 `rhetoric` / `seed_enhanced` 的档案结构，并标注 `style_dna`、`viewpoint_human` 可能为字符串或结构化 dict / list 两种形态。
- `references/roster-schema.md` 补充 `famous_manager_importer` 与 `roster_manager.add` 两套 roster 条目字段差异（导入条目缺 `add_date` / `status` / `last_refresh`），并把 `manager_type` 取值收敛为「公募 / 私募」（QDII 属 `category` 维度，代码不会产生 `QDII` 类型）。

### 功能修复

- `capability_score.py --all` 修复崩溃：调用不存在的 `roster_manager.load_roster()` 改为 `get_roster()`，批量评分可正常运行。
- `style_cluster.py cluster_all --k N` 修复参数被吞：`render_cluster_summary()` 原硬编码 `k=4`，现透传 `--k`。
- `manager_search.py` 搜索类型不再强制必填，缺省回退 `auto`；用法行补充 `private`（AMAC 私募）类型。
- `distill_manager.py` 用法行补充 `llm` 引擎，与代码实际支持的 `auto` / `rules` / `llm` 对齐。

### 语义澄清

- 蒸馏引擎语义在文档中纠正：`auto` **恒等于 `rules`**（`detect_distill_engine` 不检测对话 LLM），此前文档描述为「优先对话 LLM」；`rules+seed` 是规则引擎在档案含 `seed_knowledge` 时的**输出标记**，不是可传入的引擎值。
- 规则引擎写回字段说明补全：`style_dna` 仅 LLM 蒸馏（`task` → `apply`）写入，规则引擎只写 `bio` / `viewpoint_human` / `style_tags` / `style_code` / `industry_preference` / `specialty`。
- 答疑 system prompt 移除与合规条款冲突的「调仓建议需结合当前位置和估值，不说仅供参考」，改为方向性建议 + 风险提示，并补固定免责声明。

### 文档补全

- 补全全部 CLI 契约：`manager_search --json` / `private`、`roster_manager stale`、`monthly_updater schedule`、`data_backup list`、`export_table` 输出路径参数、`fetch_performance manager`、`fetch_reports latest|announce`、`distill llm`，以及 `viewpoint_tracker` / `qa_memory` / `capability_score` / `performance_attribution` / `style_radar` / `style_drift` / `style_cluster` / `turnover_tracker` / `manager_compare` 的子命令与参数。
- `references/distill-prompts.md` 的行业关键词与风格关键词表补全至与 `INDUSTRY_KEYWORDS` / `STYLE_KEYWORDS` 一一对应；风格标签码取值表改为规则引擎**实际会产出**的集合（`POSITION` 恒 `MED_POS`、`TURNOVER` 恒 `LOW_TURNOVER`、`MARKET` 仅 `A_SHARE`/`HK_STOCK`、集中度含 `SECTOR_DIVERSED` 与 `UNKNOWN`），删除代码未实现的 `FIXED_INCOME` / `MONEY_MARKET` 分支说明。
- `references/data-sources.md` 更正 `pingzhongdata` 变量清单：脚本实际只读 `syl_1y` / `syl_3y` / `syl_6y` / `syl_1n`，近 3 年与今年以来由 `Data_ACWorthTrend` 累计净值序列推导；ttfund 官方 API 标注为「规划中，当前版本未接入」。
- `references/troubleshooting.md` 更正索引重建写法（删除 `manager_index.json` 后重跑即重建）、`rules+seed` 语义、`auto` 行为，并新增能力评分批量、字段路径、清理脚本预览模式等条目。
- 种子库 `meta.description` 的能力字段计数由「9 项」更正为「13 项」；`agents/my-fund-manager.md` 的 `nine capability fields` 更正为 `thirteen capability fields`，正文枚举补齐全部 13 项。

### 数据与兼容性

- 公募经理索引刷新至 **4,418 人**（缓存日期 2026-12-08，原 4,362 人 / 2026-10-21）。
- 种子库仍为 99 位（公募明星 32 / 私募百亿 20 / QDII海外 15 / 当红经理 32）；12 个 MCP 工具清单不变；名单上限仍为 100。
- 现有名单、档案、导出与历史格式不变，旧版经理档案仍可被对比与导出工具读取。
- `SKILL.md` 404 行，仍在 450 行上限内。

## [6.1.1] - 2026-12-08

### 功能修复

- `manager_compare.py` 适配真实档案结构：收益改读 `performance.summary.avg_returns` 的中文周期键，重仓改读 `top_holdings`（含 `avg_ratio` / `total_ratio`），风格从 `style_radar` / `style_tags` / `industry_preference` 推导；同时保留对旧版 `performance.1y` / `holdings` / 字典 `style_dna` 的兼容。此前对比在真实数据上全部显示 `N/A`、零重叠，现已恢复正常。
- `export_table.py` 的第二个位置参数真正生效：`excel` 可为 `.xlsx` 文件或目录，`csv` 为输出目录；openpyxl 缺失回退 CSV 时也写进同一位置；新增自定义输出路径回归测试。
- `monthly_updater.py update_all` / `stale` 在空名单时返回与正常路径一致的 `success`/`failed`/`total` 字段，CLI 不再 `KeyError`。
- `famous_manager_importer.build_seed_knowledge` 补齐 `investment_goals` 及全部 13 项能力/话术字段，Sub-H 至 Sub-O 所需的人设素材不再在导入时丢失；导入后档案的 `seed_knowledge` 携带四维画像与能力字段。

### 文档与交付

- 修正 `SKILL.md` 中 `viewpoint_tracker.py`、`qa_memory.py`、`style_drift.py` 的 CLI 示例（三个脚本必须使用子命令）。
- README 与 CHANGELOG 对齐当前平铺交付形态：根 `SKILL.md`、无 `skills/` 子目录、无 `avatars/`、无 `build_expert_package.py`、`plugin.json` 不含 `skills` 字段；构建入口统一为 `build_skill_package.py`。
- `build_skill_package.py` 补齐 README/CHANGELOG 中承诺的 `--test` 模式，只跑源目录全量测试。
- 清理一次性迁移脚本与数据结构文档中的能力字段计数口径，统一为 13 项；`SKILL.md`、`README.md`、Agent 与 `plugin.json` 版本同步到 6.1.1。

### 兼容性

- 现有名单、档案、导出与历史格式不变；旧版经理档案仍可被对比与导出工具读取。
- 种子库仍为 99 位，公募索引仍为 4,362 人；12 个 MCP 工具清单不变。

## [6.1.0] - 2026-12-02

### 运行期安全与隔离

- 移除 `requests` / `openpyxl` 自动安装逻辑：依赖缺失时直接回退 urllib / CSV，不调用 pip、不启动子进程。
- 种子导入、月度更新、备份与运行状态统一跟随 `MY_FUND_MANAGER_DATA_DIR`；名单、档案、导出、历史、备份与日志不再写死包内路径。
- `monthly_updater.py bump` 退役，改为 `status`：更新汇总写入运行目录 `runtime_status.json`，不再修改 `SKILL.md` 或包版本。
- `write_json` 自动创建目标父目录；备份 manifest 从 `SKILL.md` 读取真实版本。
- 进度任务名与经理 ID 在文件边界统一清洗；种子导入不再把首个无关搜索结果误配给目标经理。
- 数据源失败时保留旧档案、不覆盖为空、不刷新 `last_refresh`，并在更新汇总与变化日志中记录失败；多源更新的部分写盘会回滚到更新前快照，标记为 `stale` 的档案即使刚刷新过也会重试，重试成功后恢复为 `distilled`。
- 重仓、策略与业绩在抓取层和写盘层双重拒绝空记录；任一产品抓取失败或返回空数据时，整次经理更新按失败处理，避免用部分产品覆盖完整档案。只有基金名或报告日期但无有效正文/净值/收益时不再覆盖旧档案。
- 种子搜索新增纯 JSON `--json` 协议，种子导入据此准确匹配姓名与公司，不再把中文人类可读输出当 JSON 解析；私募搜索类型接入 AMAC，更新命令在抓取或蒸馏失败时返回非零退出码。
- 备份覆盖名单、档案、导出、进度及全部历史轨迹；恢复先全量校验与暂存，再提交替换，失败自动回滚，拒绝绝对路径、穿越、重复成员与符号链接父目录，并按 Windows 大小写不敏感规则拒绝重复成员。

### MCP 与专家包集成

- 新增纯标准库只读 MCP Server（`.mcp.json` + `scripts/mcp_server.py`），提供 12 个工具：种子检索、名单/档案、经理对比、能力/归因/风险/雷达、相似/漂移/调仓、问答上下文与数据状态。
- MCP 使用 stdio 行分隔 JSON-RPC，`stdout` 只写协议帧，日志走 stderr；经理 ID 在边界统一清洗，公募索引在外部运行目录缺数据时回退包内索引。
- 新增 MCP 协议与子进程端到端测试，覆盖 initialize、notification、tools/list、tools/call 与 `--check` 纯 JSON 输出。

### 发布闸与交付

- 构建脚本新增 `--check` / `--test` / `--clean`；默认构建先跑源目录测试，再解压到包外临时目录跑全量测试与 MCP 验收，最后原子产出 zip。
- 强化 frontmatter 解析与必填字段校验；禁止 Agent 声明 `tools`；校验 `.mcp.json` 命令、参数与脚本路径；拦截运行期状态文件泄漏。
- 新增纯技能上传包构建器：单一顶层目录、根 `SKILL.md`、仅运行脚本/参考/种子/索引、≤3MB、零二进制，并在解压副本上跑 MCP 与 CLI 冒烟；输出版本号强制严格语义化校验（拒绝前导零），防止文件名路径逃逸。
- 文档同步 6.1.0、25 个运行脚本、MCP、运行数据隔离与新的维护命令。

### 兼容性

- 现有名单、经理档案、导出与历史格式不变；升级不会清空或改写用户运行数据。
- 种子库仍为 99 位（公募明星 32 / 私募百亿 20 / QDII海外 15 / 当红经理 32），公募索引仍为 4,362 人。

## [6.0.0] - 2026-10-21

### 结构与市场规范

- 技能本体下沉至 `skills/my-fund-manager/`，由 `plugin.json` 的 `skills` 字段预加载；包根不再放 `SKILL.md`。
- 新增 `skills` 声明；Agent frontmatter 补齐 `skills`、`version`，路由补全 Sub-K–O。
- 市场清单重新对齐：`displayDescription.zh` 42 字、tags 3 项、quickPrompts 3 项、`defaultInitPrompt` 与首条逐字一致、头像 512×512。
- 新增专家市场合规测试与构建闸（字段、头像、版本链、SKILL 行数、零二进制、zip 结构）。

### 信息与数据口径

- 统一版本链：plugin / SKILL / seed `meta.version` / README / CHANGELOG / agent 全部为 6.0.0。
- 统一统计口径：种子库 99 位（公募明星 32 / 私募百亿 20 / QDII海外 15 / 当红经理 32），公募索引 4,362 人（2026-10-21 刷新）；删除重复且未被引用的 `top30_managers_2026Q2.json`（30 位均已包含在种子库）。
- 种子库新增 `category_counts`、`data_as_of`、`schema_updated`；明确标注数据截至 2026-09-16，避免把知识库画像当成实时数据。
- `SKILL.md` 从 728 行压缩到 306 行；Sub-H–O 的完整框架、字段映射与口吻示例移入 `references/manager-playbooks.md`。
- 新增统一的边界声明：不构成投资建议、不预测点位、不虚构持仓/业绩、不声称本人、私募不公开数据不编造。
- Agent 正文与数据层对齐：原写"三维画像 / 东方财富 4273+ 人"，改为四维画像 + 九项能力字段、4,362 人索引、99 位种子库；答疑所读字段名修正为档案里真实存在的 `rhetoric.phrases` / `rhetoric.style`。
- 参考库按真实行为重写：`troubleshooting.md` 补 `apply` 写回、名单 100 人上限、私募按管理人名称搜索、缓存残留与 `MY_FUND_MANAGER_DATA_DIR` 改道；`roster-schema.md` 对齐种子库 v6 实际结构并声明"画像 ≠ 实时数据"。

### 蒸馏与导出链路修复

- `distill_manager.py` 新增 `apply <经理ID> <结果JSON|->`：此前 LLM 蒸馏只有 `task` 生成任务，结果只能靠导入 `apply_distill_result()` 写回；非法 JSON 与非对象输入直接报错退出。
- `export_table.py` 新增 `_as_text()`：LLM 写回的 `style_dna` 是结构化对象，表格导出按字符串切片会抛 `KeyError: slice(None, 500, None)`；现在收集阶段统一压平为可读文本。
- `manager_compare.py::_compare_style` 容忍文本型 `style_dna`，不再对非 dict 值调 `.get()`。

### 构建与测试

- 新增 `clean.py`：清理 `__pycache__`、`.pytest_cache`、`*.pyc` 等，不碰种子与用户数据。
- 新增 `build_expert_package.py`：只打包运行所需脚本/参考/测试/种子；剔除 `upgrade_seed_*.py`、`roster.json`、`managers/`、`exports/`、历史记录等运行期或一次性文件。
- 新增 `conftest.py`：测试在一次性目录运行，运行期数据统一经 `MY_FUND_MANAGER_DATA_DIR` 指向临时目录，不再在包内创建 `managers/`、`exports/`、`progress/`；新增 `pytest.ini`。
- **修正 `conftest.py` 的导入顺序缺陷**：原先先 `import _common` 再设环境变量，第二次 `import` 只命中 `sys.modules` 缓存，运行期路径仍指向包内 `data/`；现在环境变量先设、只导入一次，并把五个运行期常量显式改到临时目录。
- 技能目录新增 `runtests.py`：在启动 pytest 前设置 `PYTHONDONTWRITEBYTECODE`，避免 `__pycache__` 落进技能目录（平台按二进制拒收）。
- 新增 `tests/test_profile_field_types.py`（结构化 DNA 的导出/对比回归）与 `tests/test_zz_isolation_guard.py`（跑完全部用例后比对包内 `data/` 快照，拦截测试泄漏）。
- `test_expert_compliance.py` 新增两项闸：随包分发文档不得残留旧口径（4273 / 80 位 / 91 位 / 50 人上限）、`apply` 子命令必须存在且写进 SKILL 与 agent。
- 修正种子库版本断言（5 → 6）并补充 99 位/四分类计数断言。

### 兼容性

- 脚本仍以 `__file__` 定位数据与参考目录，移入 `skills/` 后无需改路径。
- 运行期名单、经理档案、导出与历史记录保持原格式；升级不会清空用户数据。

## [5.0.0] - 2026-09-15

- 99 位经理补齐九项能力字段（选股/组合/风控/行业/买卖/研究/决策/仓位/归因）。
- 新增 Sub-K–N（选股分析/组合构建/风控框架/研究流程）与 Sub-O（数字经理全景）。

## [4.0.0] - 2026-09-15

- 种子库扩至 99 位，新增投资目标字段与 2026 最火经理画像。
- SKILL.md 增加 WorkBuddy 平台字段与触发词。

## [2.2.0] - 2026-09-03

- 种子库三维画像 + 话术复刻 + 专家 Agent 形态。

## [2.1.0] - 2026-08-23

- 修复风险指标窗口、JSONP 撇号、余弦判别力、KMeans 初始化与海外市场误判。
- 问答相似度升级为 Jaccard + 包含度混合。

## [2.0.0] - 2026-08-07

- 新增言论指纹、观点时序、对话记忆、能力评分、业绩归因、风险指标、风格雷达、漂移/聚类、调仓追踪。
