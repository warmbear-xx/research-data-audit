# 科研材料自动化核对工具（research-data-audit）

> 对应简历里「独立开发自动化工具，处理 800+ 份材料，效率提升约 40%」这条经历。
> 一个**纯标准库**实现的命令行工具：批量扫描材料清单，按可插拔规则做格式/口径/异常校验，
> 输出结构化问题清单，把人工「逐份核对」变成「只看异常项」。

**一句话定位**：把数据清洗、口径校验、异常识别这套能力，做成一个可复用、可测试、可批量运行的工程工具。

---

## 它解决什么问题

课题组积累 800+ 份科研材料（论文、项目、数据、报告），过去靠人工逐份核对：
标题漏填、文件类型不对、分类口径不一致、年份写错……重复、枯燥、易漏。

这个工具把规则固化下来，机器先跑一遍：
- **自动拦截**：空标题、非法文件类型、空文件、年份越界等明确错误（error）。
- **提示风险**：分类缺失、编号不规范、标题重复等需人工确认的问题（warning）。
- **聚焦复核**：只导出需要人工看的 227 条（28.4%），而不是 800 条全看。

真实项目里这套逻辑后来被抽成 service 嵌进了 Django 网站的上传流程（见 `research-group-platform` 仓库），本仓库是它的独立 CLI 形态。

---

## 架构与数据流

```mermaid
flowchart LR
    A[材料清单 CSV<br/>800+ 行] --> B[read_csv<br/>读取]
    B --> C[audit_rows<br/>批量核对引擎]
    C --> D1[规则引擎 RULES<br/>6 条可插拔规则]
    C --> D2[跨行规则<br/>标题重复检测]
    D1 --> E[AuditResult<br/>status + issues]
    D2 --> E
    E --> F[summarize<br/>汇总统计]
    E --> G[write_report<br/>问题清单 CSV]
    F --> H[终端汇总报告]
    G --> I[人工只看异常项]

    style A fill:#e8f0fe,stroke:#4285f4
    style E fill:#e6f4ea,stroke:#34a853
    style H fill:#fef7e0,stroke:#f9ab00
    style I fill:#fce8e6,stroke:#ea4335
```

**分层设计**：
- `rules.py` — 每条规则是一个纯函数 `(row) -> Issue | None`，注册进 `RULES` 列表即生效，新增规则不改主流程。
- `engine.py` — 批量核对、状态判定、跨行重复检测、汇总统计。
- `models.py` — `Issue` / `AuditResult` 数据结构，`needs_review` 属性驱动"只看异常项"。
- `cli.py` — argparse 命令行入口，读 CSV → 核对 → 导出报告 + 打印汇总。

规则与 Django 项目的 `data_audit.py` 使用**同一套口径**（标题、文件类型白名单、大小上限、分类枚举），同一份逻辑两种形态：CLI 批量跑历史数据，service 实时跑上传。

---

## 规则清单

| 规则 | 字段 | 级别 | 说明 |
|---|---|---|---|
| `rule_row_id` | id | warning | 编号格式，建议 `MAT-0001` |
| `rule_title` | title | error / warning | 空标题阻断；超 200 字符提示 |
| `rule_filename` | filename | error | 文件扩展名须在白名单（pdf/doc/xls/csv/txt…） |
| `rule_size` | size_bytes | error / warning | 空文件或超 50MB 阻断；缺失提示 |
| `rule_category` | category | error / warning | 非法分类阻断；未填提示 |
| `rule_year` | year | error / warning | 年份越界 [1990, 今年+1] 阻断 |
| 跨行重复 | title | warning | 同批次标题重复 |

---

## 快速开始

纯标准库，**无需安装依赖**，Python 3.10+ 即可。

```bash
# 1. 生成 800 条演示数据（含约 30% 注入异常，可复现）
python generate_sample.py 800 -o examples/materials.csv

# 2. 批量核对，导出问题清单
python -m data_audit.cli examples/materials.csv -o report.csv

# 3. 只导出 error 级问题
python -m data_audit.cli examples/materials.csv -o errors.csv --errors-only

# 4. 跑测试
python -m unittest discover -s tests -v
```

---

## 运行效果（真实输出，非示意图）

```
$ python -m data_audit.cli examples/materials.csv -o report.csv
================================================
  核对完成 · 汇总报告
================================================
  材料总数        : 800
  通过            : 573
  警告            : 47
  失败            : 180
  需人工复核      : 227  (28.4%)
  问题总数        : 227  (error 180 / warning 47)
  估算工时节省    : 39.9%
================================================

问题清单已导出: report.csv
```

导出的问题清单 `report.csv`（节选）：

| id | title | filename | status | level | field | message |
|---|---|---|---|---|---|---|
| MAT-0001 | 课题组材料-0001 | material_0001.pdf | failed | error | year | 年份超出合理范围 [1990, 2027]: 1980 |
| MAT-0002 | 课题组材料-0002 | m0002.exe | failed | error | filename | 不支持的文件类型: .exe |
| MAT-0003 | 课题组材料-0003 | material_0003.csv | failed | error | size_bytes | 文件为空 |

---

## 效率提升 40% 是怎么算的（面试必答）

> "40% 是 (原工时 - 现工时) / 原工时，口径写死在 `summarize()` 里，可以复算。"

- **原工时**：人工逐份核对，按 1.5 分钟/份 × 800 = **1200 分钟**。
- **现工时**：机器批量跑约 0.05 分钟/份（40 分钟量级），人工只复核异常项，但异常项要追溯、沟通修正，按 3 分钟/项 × 227 = 681 分钟 → 合计约 **721 分钟**。
- **提效**：(1200 − 721) / 1200 ≈ **40%**。

关键点：**异常识别把人从「逐份看」变成「只看报错的」**。同时口径是保守的——异常项复核按 3 分钟算（比逐份看更慢），如果异常率过高（比如 100% 都错），工具反而更慢，测试里专门有 `test_high_error_rate_can_be_negative` 覆盖这个边界。所以这个数字不是拍脑袋，是可复算、有边界意识的。

---

## 测试

```bash
python -m unittest discover -s tests -v
```

14 个用例，三类覆盖：
1. **规则判定**：空标题、非法扩展名、空文件、非法分类、年份越界、合法数据通过。
2. **状态与去重**：error→failed、warning→warning、正常→passed、标题重复检测。
3. **汇总口径**：计数正确、规模化提效为正、高异常率提效为负（边界诚实）。

---

## 面试话术速记

**Q：这个工具最核心的设计是什么？**
> "规则可插拔 + 纯函数。每条规则是一个独立函数，注册进列表就生效；核对逻辑不依赖 IO，所以能单测、能被 Django service 复用。我做科研数据时最深的感觉是口径容易乱，所以把口径固化成规则，而不是靠人记。"

**Q：为什么用标准库不用 pandas？**
> "输入是 CSV 清单，标准库 csv 足够，省依赖意味着在任何环境都能跑、面试官 clone 下来零配置。如果数据量更大或要做复杂聚合，我会换 pandas——按场景选工具，不为了炫技引入依赖。"

**Q：和 Django 项目里的数据核对是什么关系？**
> "同一套规则两种形态。这里是独立 CLI，批量跑历史材料；Django 里抽成 service，上传时实时跑。规则改动只改一处——我特意让两个仓库的口径一致，就是为了避免规则分叉。"

**Q：哪里是简化的？**
> "输入是结构化 CSV，不是直接解析 PDF/Excel 正文；规则是硬编码枚举，真实系统应做成配置化；提效是估算模型，不是实际工时统计。README 里都写明了。"

---

## 诚实说明

- 这是**根据简历经历还原的实现**，用于展示设计思路和工程能力，不是原始生产代码。
- 演示数据由 `generate_sample.py` 生成并注入异常，用于可复现地展示效果。
- 提效数字是基于保守模型的估算，真实项目应以实际工时统计为准。
