# contest-project-template —— 竞赛项目脚手架

> **技能**：`math-templates`（资产与脚手架 · S0 环境与资产准备）
> **赛题**：2026 年高教社杯全国大学生数学建模竞赛 B 题 —— 机器狗搜索与干扰源清除
> **状态**：骨架已铺设，正文待填（`paper/sections/` 下均为 TODO 占位）
> **下游**：`math-latex`（排版）· `math-code`（求解）· `math-figure`（图表）

---

## 1. 脚手架定位

S0 阶段的任务是**把项目基座铺好，让后续每个阶段只需"填内容"而不必"搭结构"**。
本脚手架一次性解决三件事：

1. **目录契约** —— 论文 / 代码 / 图表 / 证据登记表各自的家在哪，谁产出、谁消费；
2. **格式基座** —— 符合国赛要求的 LaTeX 骨架，开箱可编译；
3. **证据载体** —— 8 张登记表的空白表头，与作战面板严格同构。

---

## 2. 已铺设的目录结构

```
math_model2/
├─ problem/
│  └─ attachments/          赛题与附件原件（附件1.docx · 附件2.docx）
├─ paper/                   论文（LaTeX）
│  ├─ main.tex              主骨架：只管格式与结构，不含正文
│  ├─ refs.bib              参考文献库（核验后方可引用）
│  └─ sections/             正文分节文件（唯一允许写正文的地方）
│     ├─ 00-abstract.tex                摘要页
│     ├─ 01-problem-restatement.tex     一、问题重述
│     ├─ 02-assumptions.tex             二、模型假设
│     ├─ 03-notation.tex                三、符号说明
│     ├─ 04-model.tex                   四、模型的建立
│     ├─ 05-solution.tex                五、模型的求解
│     ├─ 06-validation.tex              六、模型的检验
│     ├─ 07-sensitivity.tex             七、灵敏度分析与稳健性
│     ├─ 08-evaluation.tex              八、模型的评价与推广
│     ├─ 09-conclusion.tex              九、结论
│     └─ 10-appendix.tex                附录
├─ code/                    计算（所有论文级数字的来源）
│  ├─ src/                  正式源码
│  ├─ outputs/              脚本输出
│  ├─ tests/                真实数据 PoC（≤30 行）
│  ├─ reproduce_all.py      一键复现入口
│  └─ README.md             目录契约
├─ figures/                 进入正文的图 + 产出规范
├─ artifacts/               证据与工件
│  ├─ handoff/              模型交接（model_handoff.md 等）
│  ├─ registries/           8 张证据登记表 CSV
│  ├─ reports/              审查 / 合规 / 提交材料
│  └─ templates/            本套模板资产
└─ exports/                 对外提交包与导出件
```

---

## 3. 8 张证据登记表（列头对照）

CSV 表头使用英文 `key`（与面板导入导出格式一致），下表给出 `key ↔ 中文名` 对照。

| # | 文件 | owner | 列（key） |
| --- | --- | --- | --- |
| 1 | `claim_ledger.csv` | math-hub | `claim_id` 声明ID · `claim_text` 声明内容 · `claim_type` 类型 · `source_type` 来源类型 · `source_ref` 来源引用 · `verified` 已核验 · `tier` 声明级别 · `owner` 负责模块 |
| 2 | `result_registry.csv` | math-code | `result_id` 结果ID · `subquestion` 分问 · `metric` 指标 · `value` 数值 · `unit` 单位 · `scenario` 场景/参数 · `script` 脚本 · `run_id` 运行号 · `verified` 已核验 · `freeze_ver` 冻结版本 · `status` 状态 |
| 3 | `poc_registry.csv` | math-code | `poc_id` · `target` 目标模型/分问 · `data_source` 真实数据来源 · `script` 脚本 · `lines` 行数(≤30) · `runtime_s` 耗时(s) · `passed` 通过 · `evidence` 证据路径 · `notes` 备注 |
| 4 | `run_record.csv` | math-code | `run_id` · `script` 脚本 · `command` 命令 · `env` 环境 · `seed` 随机种子 · `start` · `end` · `status` 状态 · `outputs` 输出路径 |
| 5 | `numerical_diagnostics.csv` | math-code | `diag_id` · `target` 对象 · `check_type` 检查类型 · `method` 方法 · `value` 实测值 · `threshold` 阈值 · `passed` 通过 · `action` 处置动作 |
| 6 | `figure_evidence.csv` | math-figure | `figure_id` · `filename` 文件名 · `claim_id` 绑定声明 · `result_ref` 结果来源 · `fig_type` 图表类型 · `dpi` · `visual_check` 视觉检查 · `placement` 位置 · `caption` 题注 |
| 7 | `consistency_audit.csv` | math-consistency | `audit_id` · `artifact_a` 工件A · `artifact_b` 工件B · `field` 比对字段 · `value_a` 值A · `value_b` 值B · `consistent` 一致 · `fix` 修复动作 |
| 8 | `review_pass_items.csv` | math-review | `item_id` · `dimension` 评分维度 · `pass_item` 通过项 · `evidence_ref` 证据引用 · `judge_risk` 评委风险 · `fixed` 已修复 |

**证据链**：`claim_ledger` → `result_registry` → `figure_evidence` → `consistency_audit` → `review_pass_items`。
任何要写进摘要或正文的声明，都必须能沿这条链回溯到脚本与运行号。

---

## 4. 技能 ↔ 阶段 ↔ 产出的映射

| 阶段 | 模块 | 在本脚手架上的落点 |
| --- | --- | --- |
| S0 环境与资产准备 | `math-templates` · `math-hub` | 本脚手架 + 8 张登记表 + 句式库/章节模板 |
| S1 题面解读 | `math-problem-reader` · `math-hub` | `artifacts/handoff/problem_brief.md` · `deliverable_matrix.csv` |
| S2 文献侦察 | `math-literature` · `math-hub` | `artifacts/handoff/research_brief.md` · `method_source_matrix.csv` · `idea_bank.csv` |
| S3 分问建模 | `math-model` | `artifacts/handoff/model_handoff.md` + 填 `paper/sections/04-*.tex` |
| S4 核验与复现 | `math-verifier` · `math-code` | `code/tests/` · `code/src/` · `poc_registry.csv` · `run_record.csv` |
| S5 诊断与冻结 | `math-code` · `math-verifier` · `math-hub` | `numerical_diagnostics.csv` · 数字置为 `paper-ready` |
| S6 图表 | `math-figure` · `math-table` | `figures/` · `figure_evidence.csv` |
| S7 摘要与排版 | `math-abstract` · `math-latex` | 填 `paper/sections/00-abstract.tex` · 编译 `main.tex` |
| S8 审查与合规 | `math-consistency` · `math-review` · `math-compliance` | `consistency_audit.csv` · `review_pass_items.csv` · `artifacts/reports/` |

---

## 5. S0 完成检查清单

- [ ] `problem/attachments/` 已放入赛题原件与全部附件
- [ ] 8 张 CSV 表头与面板一致（列顺序、key 拼写）
- [ ] `paper/main.tex` 可编译（xelatex），章节结构完整
- [ ] `code/reproduce_all.py` 可运行（当前无记录时输出 warn 并正常退出）
- [ ] `figures/README.md`、`code/README.md` 规范已读
- [ ] **模板残留检查通过**（见第 6 节）
- [ ] 面板「总览」的项目档案已填写（题目名、赛制、期限）

---

## 6. 模板残留检查（防污染）

面板红线 `rl11` 与最终门禁 `fg12` 要求：**旧竞赛的数值、路径、场景标签、结论不得残留**。
复用本脚手架开新题时，逐项执行：

| 检查项 | 执行方式 | 通过标准 |
| --- | --- | --- |
| 场景标签 | 全文搜索上一题的关键词（如「碳化硅」「外延层」「红外反射」） | 0 命中 |
| 数值残留 | 检查 `paper/sections/*.tex`、`refs.bib`、`code/` | 无上一题的具体数字与结论 |
| 路径残留 | 搜索绝对路径、他人机器的盘符路径 | 全部为相对路径 |
| 引用残留 | 检查 `refs.bib` 中与本题无关的条目 | 条目均服务于本题 |
| 登记表 | 8 张 CSV 除表头外无数据行 | 均为空表头 |
| 示例数据 | 面板如载入过「示例数据」，提交前必须清空 | 面板无示例残留 |

> 本脚手架生成时已执行上述检查：`paper/`、`code/`、`figures/` 中**不含任何上一题内容**，
> `refs.bib` 仅含本题题面自带来源，8 张 CSV 均为空表头。

---

## 7. 复用方式（进入下一题时）

1. 清空 `problem/attachments/`，放入新题原件；
2. 清空 `paper/sections/*.tex` 中的 TODO 正文（保留骨架注释与章节结构）；
3. 清空 8 张 CSV 的数据行（保留表头）；
4. 清空 `code/src/`、`code/outputs/`、`figures/`、`artifacts/handoff/`、`artifacts/reports/`；
5. `refs.bib` 仅保留新题题面来源；
6. 执行第 6 节的残留检查；
7. 在面板中清空状态并重建项目档案。

---

## 8. 相关红线速查

| 红线 | 含义 | 本脚手架的对策 |
| --- | --- | --- |
| `rl3` | 模型只有名字，没有变量/目标/约束/单位/验证 | `04-model.tex` 强制"目标函数 + 约束条件"小节 |
| `rl4` | 代码生成数字但无交接、运行记录或验证状态 | `run_record.csv` + `result_registry.csv` 双登记 |
| `rl7` | 摘要/正文/表/图/附录/登记表数值互相矛盾 | `consistency_audit.csv` 跨工件比对 |
| `rl9` | 引用未核验 | `refs.bib` 顶部写入核验规则，禁止未核验 DOI |
| `rl11` | 模板残留旧竞赛内容 | 第 6 节残留检查清单 |
| `rl12` | 最终行文使用 candidate/stale 等措辞 | 结论/摘要章节骨架中显式禁止 |
