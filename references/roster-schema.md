# 数据文件结构

> 默认运行数据根目录是技能目录下的 `data/`；设置 `MY_FUND_MANAGER_DATA_DIR` 后，名单、经理档案、导出、历史、备份与运行状态全部改道到指定目录。打包时只分发种子库与公募索引，以下运行期文件均不入包。

## roster.json（基金经理名单）

```json
{
  "meta": {
    "version": 1,
    "last_update": "2026-07-23 17:02",
    "count": 1,
    "max": 100,
    "description": "已蒸馏基金经理名单 - 最多100名（支持知名经理种子库一键导入）"
  },
  "managers": [
    {
      "id": "30189744",
      "name": "张坤",
      "company": "易方达基金",
      "fund_count": 4,
      "tenure_return": "308.10%",
      "scale": "322.85亿元",
      "add_date": "2026-07-23",
      "last_refresh": "2026-07-23 17:30",
      "status": "distilled",
      "manager_type": "公募"
    }
  ]
}
```

| 字段 | 说明 | 状态值 |
|------|------|--------|
| status | 经理状态 | active=已加入待蒸馏 / distilled=已蒸馏 / stale=数据过期 |
| manager_type | 经理类型 | 公募 / 私募（QDII 属种子库 `category` 维度，不是 manager_type） |
| max | 名单上限 | 100（原50，v1.2.0扩容） |

### 种子导入条目的差异

`roster_manager.add` 与 `famous_manager_importer.import_*` 写入的字段集不同：

| 来源 | 字段 |
|------|------|
| `roster_manager.add` | id / name / company / manager_type / fund_count / tenure_return / scale / add_date / last_refresh / status |
| `famous_manager_importer` | id / name / company / manager_type / category / source / added_at |

导入条目缺 `add_date`/`status`/`last_refresh`；`roster_manager.list_managers` 会把 `status` 回落成 `active`，
`get_stale_managers` 会因缺 `add_date` 判定为过期。读取名单时按「字段可能缺失」处理，不要假定齐全。

## famous_managers_2025_2026.json（知名经理种子库）

```json
{
  "meta": {
    "version": 6,
    "updated": "2026-09-16",
    "schema_updated": "2026-10-21",
    "data_as_of": "2026-09-16",
    "description": "2025-2026 知名基金经理知识库 v6 - 99 位经理四维画像 + 13 项能力/话术字段",
    "categories": ["公募明星", "私募百亿", "QDII海外", "当红经理"],
    "total": 99,
    "category_counts": {"公募明星": 32, "私募百亿": 20, "QDII海外": 15, "当红经理": 32},
    "knowledge_fields": {"investment_style": "投资风格 DNA", "signature_holdings": "代表性重仓", "...": "其余字段含义见文件内 meta.knowledge_fields"},
    "note": "id 为空的条目，导入时通过 manager_search 按姓名+公司自动补全"
  },
  "managers": [
    {
      "name": "张坤",
      "company": "易方达基金",
      "manager_type": "公募",
      "category": "公募明星",
      "id": "30189744",
      "representative_fund": "005827",
      "tags": ["价值", "消费", "港股"],
      "status": "在任",
      "investment_style": "深度价值成长，自下而上精选商业模式优异、护城河深厚的优质企业，长期集中持有、极低换手…（全文见数据文件）",
      "investment_goals": "追求长期复合回报，以合理价格买入具备持续竞争优势的企业并长期持有…",
      "signature_holdings": ["贵州茅台", "腾讯控股", "中国海洋石油", "阿里巴巴-W", "泸州老窖", "…共10只"],
      "rhetoric": {
        "phrases": ["长期主义", "商业模式", "护城河", "自由现金流", "能力圈"],
        "viewpoints": ["投资就是找到好的生意、好的公司，用合理的价格买入并长期持有", "…"],
        "style": "内敛克制、逻辑严密，季报常引经据典强调长期主义，极少预测市场短期走势…"
      },
      "stock_selection_criteria": "…", "portfolio_construction": "…", "risk_management": "…",
      "sector_allocation_approach": "…", "entry_exit_criteria": "…", "research_process": "…",
      "decision_framework": "…", "position_sizing": "…", "performance_attribution_style": "…",
      "market_commentary_style": "…", "product_analysis_approach": "…", "advice_philosophy": "…",
      "note": "易方达蓝筹精选，长期重仓白酒+港股，价值投资代表"
    }
  ]
}
```

| 字段 | 说明 |
|------|------|
| category | 分类标签（公募明星/私募百亿/QDII海外/当红经理） |
| id | 东方财富经理ID（公募/QDII）或 amac_ 前缀ID（私募）；为空时导入时自动搜索补全 |
| representative_fund | 代表基金代码（用户参考，不影响导入） |
| tags | 风格标签数组 |
| status | 在任 / 已离任 / 奔私（截至 data_as_of，供判断"当下"参考） |
| investment_style / investment_goals / signature_holdings / rhetoric | 四维画像；`rhetoric` 含 phrases（口头禅）/ viewpoints（代表观点）/ style（表达风格） |
| stock_selection_criteria 等 13 项 | 数字经理能力/话术字段：选股标准、组合构建、风控框架、行业配置、买卖时机、研究流程、决策框架、仓位管理、业绩归因风格、市场点评、产品分析、投资建议、投资目标 |
| meta.data_as_of | 画像数据截至日期；引用时必须标注"知识库画像"，不当作实时数据 |

**种子库分类容量：** 公募明星 32 / 私募百亿 20 / QDII海外 15 / 当红经理 32 = 共 99 位画像条目。当前 `import_all` 按姓名去重，同名不同公司的条目不会全部导入；`import_one` 也只取首个姓名匹配项，因此实际导入数以名单结果为准，不能宣称全量导入必然得到 99 条。`meta.category_counts` 与 `managers` 实际分布由 `tests/test_seed_knowledge.py` 与 `tests/test_skill_compliance.py` 反向核对。

**字段计数口径：** “四维画像 + 13 项能力/话术字段”中 `investment_goals`（投资目标）既是四维之一、也在 13 项能力字段内，去重后共 16 个字段。

**画像 ≠ 实时数据：** `signature_holdings` 是用于刻画风格的标志性/历史持仓；实时十大重仓必须运行 `fetch_holdings.py` 后读 `data/managers/{id}.json`。

## managers/{id}.json（单经理完整档案）

```json
{
  "id": "30189744",
  "name": "张坤",
  "company": "易方达基金",
  "fund_codes": ["005827", "110011", ...],
  "fund_names": ["易方达蓝筹精选混合", ...],
  "tenure_return": "308.10%",
  "scale": "322.85亿元",

  "bio": "我是张坤，易方达基金基金经理...",
  "specialty": "消费、科技",
  "style_tags": ["价值", "高度集中"],
  "style_code": "VALUE-MED_POS-SECTOR_CONCENTRATED-LOW_TURNOVER-HK_STOCK",
  "industry_preference": ["消费", "科技"],
  "viewpoint_human": "我认为当前消费板块...",
  "style_dna": "### 1. 投资决策框架\n...",
  "rhetoric": {"phrases": ["长期主义"], "viewpoints": ["..."], "style": "内敛克制"},
  "seed_enhanced": true,

  "seed_knowledge": {
    "source": "famous_managers_2025_2026.json",
    "imported_at": "2026-12-08 10:00",
    "manager_type": "公募",
    "category": "公募明星",
    "status": "在任",
    "tags": ["价值", "消费", "港股"],
    "representative_fund": "005827",
    "investment_style": "深度价值成长，自下而上精选商业模式优异...",
    "signature_holdings": ["贵州茅台", "腾讯控股", "..."],
    "rhetoric": {"phrases": ["长期主义"], "viewpoints": ["..."], "style": "内敛克制、逻辑严密"},
    "note": "易方达蓝筹精选，长期重仓白酒+港股",
    "investment_goals": "追求长期复合回报...",
    "market_commentary_style": "...", "product_analysis_approach": "...",
    "advice_philosophy": "...", "stock_selection_criteria": "...",
    "portfolio_construction": "...", "risk_management": "...",
    "sector_allocation_approach": "...", "entry_exit_criteria": "...",
    "research_process": "...", "decision_framework": "...",
    "position_sizing": "...", "performance_attribution_style": "..."
  },

  "top_holdings": [
    {"code": "00700", "name": "腾讯控股", "total_ratio": 15.32, "avg_ratio": 5.11,
     "appear_count": 3, "fund_count": 3, "funds": ["005827", "110011", "..."], "ratios": [9.2, 4.1, 2.0]}
  ],
  "holdings_report_date": "2026-06-30",

  "strategy_texts": ["【易方达蓝筹精选混合】投资目标：..."],
  "latest_reports": [{"title": "...", "date": "...", "pdf_url": "..."}],

  "performance": {
    "summary": {"avg_returns": {"近1年": -18.92}},
    "funds": [{"fund_code": "005827", "fund_name": "...", "returns": {...}}]
  },

  "distill_engine": "rules",
  "distill_date": "2026-07-23 17:30",
  "holdings_updated": "2026-07-23 17:30",
  "reports_updated": "2026-07-23 17:30",
  "performance_updated": "2026-07-23 17:30",

  "_v2_comment": "speech/capability/attribution/risk 由后置钩子写回；style_radar 需独立执行 style_radar.py --save"
}
```

> **字段路径提醒：** 四维画像与 13 项能力字段都存放在 `seed_knowledge` 子对象内，**不在档案顶层**；
> 种子导入模板里顶层 `investment_style` 是空串占位，抓取路径直接创建的档案则不含该键；
> 蒸馏都不会回填顶层，真实值一律走 `seed_knowledge.<字段名>`。
> 顶层 `rhetoric` 会由 `rules+seed` 写回并标记 `seed_enhanced`。LLM 路径只有结果实际包含 `rhetoric` 或真值 `seed_enhanced` 时才写对应字段，二者不会自动同时出现。
> 档案里没有 `all_holdings` 抓取产物；实时十大重仓只读 `top_holdings`。
>
> **持仓权重口径：** `top_holdings[]` 每项有两个权重：`total_ratio` 是该股在经理**全部在管产品上的占比之和**
> （在管多只产品时可超过 100），`avg_ratio` 才是**单只基金口径**的平均占比。
> 集中度、行业权重这类「占比」语义应展示 `avg_ratio`；`total_ratio` 只用于跨产品排序与「出现在几只产品里」的比较。
> 部分量化模块通过 `_common.holding_weight(holding, "avg_ratio")` 取数，旧档案缺 `avg_ratio` 时回退 `total_ratio`。
> **当前例外：** 规则蒸馏的集中度/行业描述、`turnover_tracker` 与 `monthly_updater` 的重仓占比变化检测仍读取
> `total_ratio`。管理多只产品时这些结果可能被产品数放大，必须作为估算限制披露，不能宣称全模块已统一口径。
>
> **字段类型提醒：** `style_dna` 与 `viewpoint_human` 由 LLM 蒸馏写入，可能是**字符串，也可能是结构化
> dict / list**（`tests/test_profile_field_types.py` 覆盖两种形态）。`export_table.py` 与
> `manager_compare.py` 做了兼容处理；自行解析时先判断类型。
>
> `style_dna` 只有 LLM 蒸馏（`distill_manager.py task` → `apply`）才会写入；规则引擎只写
> `bio`/`viewpoint_human`/`style_tags`/`style_code`/`industry_preference`/`specialty`。

### v2.0.0 新增字段

```json
{
  "speech_fingerprint": {
    "avg_sentence_len": 28.5,
    "first_person_density": 0.08,
    "data_driven_score": 0.65,
    "certainty_score": 0.32,
    "dominant_style": "数据驱动+适度确定性",
    "sample_quotes": ["...", "..."],
    "computed_at": "2026-08-07 12:30"
  },

  "capability_scores": {
    "选股": 78,
    "择时": 62,
    "风控": 71,
    "稳定": 85,
    "composite": 74,
    "weights": {"选股": 0.35, "择时": 0.25, "风控": 0.20, "稳定": 0.20},
    "computed_at": "2026-08-07 12:30",
    "data_window": "近1年+3年"
  },

  "attribution": {
    "total_return": -18.92,
    "industry_exposure": -3.5,
    "stock_selection": -12.4,
    "timing": -3.0,
    "summary": "本期亏损主要来自选股贡献...",
    "method": "simplified_brinson_v1",
    "computed_at": "2026-08-07 12:30"
  },

  "risk_metrics": {
    "max_drawdown_pct": -22.5,
    "annual_volatility_pct": 18.3,
    "downside_volatility_pct": 14.7,
    "sharpe_ratio": 0.93,
    "calmar_ratio": -0.84,
    "sortino_ratio": 1.16,
    "risk_level": "中",
    "computed_at": "2026-08-07 12:30"
  },

  "style_radar": {
    "value_growth": {"value": 75, "growth": 25},
    "market_cap": {"large": 80, "mid": 20},
    "momentum": {"high": 30, "low": 70},
    "quality": {"high": 85, "low": 15},
    "concentration": {"high": 70, "low": 30},
    "turnover": {"high": 20, "low": 80},
    "computed_at": "2026-08-07 12:30"
  }
}
```

| 字段 | 类型 | 来源 | 说明 |
|------|------|------|------|
| `speech_fingerprint` | dict | speech_fingerprint.build_fingerprint() | 6 维言论指纹 |
| `capability_scores` | dict | capability_score.compute_scores() | 4 维评分 + composite |
| `attribution` | dict | performance_attribution.attribute_performance() | 简化 Brinson 归因 |
| `risk_metrics` | dict | risk_metrics.compute_risk_metrics() | 风险调整收益 5 指标 |
| `style_radar` | dict | `style_radar.py <经理ID> --save` | 6 维风格雷达；后置钩子只追加历史，不写此档案字段 |

## change_log/YYYY-MM-DD.json（smart_update 变化日志）

```json
{
  "date": "2026-07-26",
  "runs": [
    {
      "run_time": "2026-07-26 09:00",
      "engine": "auto",
      "managers": [
        {
          "name": "张坤",
          "manager_id": "30189744",
          "changed": true,
          "reasons": ["新季报：2026-03-31 -> 2026-06-30", "重仓变动：新增1只/退出1只"],
          "details": {
            "report_date_change": {"old": "2026-03-31", "new": "2026-06-30"},
            "holdings_change": {"added": ["600519"], "removed": ["000858"]}
          }
        },
        {
          "name": "萧楠",
          "manager_id": "30298742",
          "changed": false,
          "reasons": []
        }
      ]
    }
  ]
}
```

| 字段 | 说明 |
|------|------|
| runs | 当天多次运行 smart_update 的记录数组 |
| changed | 该经理是否检测到变化 |
| reasons | 变化原因数组（管理规模/重仓/持仓报告期/近一年业绩；当前不比较策略正文或季报公告） |
| details | 变化详情（old/new/diff 等结构化字段） |

## runtime_status.json（运行期更新状态）

`monthly_updater.py status`（会刷新 `recorded_at`）或每次 `smart_update` / `update_all` 后写入运行数据根目录，不修改 `SKILL.md` 或包版本。

```json
{
  "recorded_at": "2026-12-02 21:30:00",
  "skill_version": "6.3.0",
  "roster_count": 12,
  "max_managers": 100,
  "last_update": {}
}
```

| 字段 | 说明 |
|------|------|
| recorded_at | 状态写入时间 |
| skill_version | 本次运行读取到的技能包版本 |
| roster_count / max_managers | 当前名单人数与上限 |
| last_update | 最近一次更新汇总；从未记录更新时为空对象，仅查询状态时保留已有汇总 |

## 运行期历史目录与 ID 清洗

`qa_history/`、`viewpoints_history/`、`style_history/`、`track_records/` 分别存放逐经理 JSONL 时序，
文件名统一为 `<清洗后的经理ID>.jsonl`；`change_log/`、`backups/`、`exports/` 为整包级产物。
所有 JSONL 路径都经 `_common.safe_manager_id()` 清洗（`[^\w\-]` → `_`），与 `managers/{id}.json` 同一口径，
因此带 `/`、`..`、盘符的 ID 不会写到运行数据目录之外。

`_post_update_hooks(manager_id)` 在 `update_one` / `update_all` / `stale` 与 `smart_update` 的**变化分支**后执行，
依次写持仓快照、观点时序、风格雷达时序，并把 `speech_fingerprint` / `capability_scores` / `attribution` /
`risk_metrics` 一次性写回档案；无变化的 `skipped_unchanged` 分支只刷新时间戳，不会重复追加历史。
换手对比由 `turnover_tracker._previous_snapshot()` 选取与当前持仓不同的最近一期，
因此"先写新持仓、再追加新快照"的生产顺序不会让调仓变化恒为空。

## 数据时效说明

| 数据类型 | 实际滞后 | 更新频率 |
|---------|---------|---------|
| 基金净值 | T+1~T+2 | 每日 |
| 十大重仓 | 季度末后4-8周 | 每季度 |
| 投资策略 | 基金合同，极少变 | 静态 |
| 季报正文 | 季度末后4-8周 | 每季度 |
| 经理档案 | 实时 | 任职/离职时 |
| 业绩数据 | T+1~T+2 | 每日 |
