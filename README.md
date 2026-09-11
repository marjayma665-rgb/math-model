# 数模竞赛全链路作战面板

一个纯前端、零依赖的**数学建模竞赛作战面板**，把开源 skill 包
[My-MathModeling-skills](https://github.com/capwitf/MY-MathModeling-skills)（MIT License）
的「证据链驱动」技能契约，结构化为可点击、可勾选、可导出的操作中枢。

## 打开方式

方式一（推荐，数据持久化最稳定）：

```powershell
cd d:\math_model2
python -m http.server 8123
# 浏览器打开 http://localhost:8123
```

方式二：直接双击 `index.html`（部分浏览器在 `file://` 下会禁用 localStorage，此时数据不落盘，但仍可完整使用与导出）。

## 面板能力

| 视图 | 作用 |
| --- | --- |
| 总览 / Hub 锁定 | 项目档案、当前阶段、允许的下一步模块（Allowed next module）、交付物矩阵、统一术语、阻塞项、证据链概览与下一步建议 |
| 技能矩阵 | 14 个 `math-*` 技能的触发条件、产出工件、上下游依赖、参考文件与一键复制触发指令 |
| 全链路阶段 | S0–S8 九个阶段，绑定对应模块与状态推进 |
| 证据登记表 | 8 张核心 CSV 登记表的增删改查 + CSV 导入导出 |
| 门禁 / 红线 | 9 条事件门禁、13 条 Hub 红线、9 项自动断链检测 |
| 任务路由 | 按任务描述匹配最小阻塞模块 + 完整路由表 |
| 评委视角审查 | 六维评分风险映射、审查通过项（≥5）、**QC 输出生成器** |
| 最终提交门禁 | 15 项提交门禁（硬门禁/建议）、就绪度判定、提交包清单 |
| 导出 / 交付 | 状态 JSON、`hub_state.json`、8 张 CSV、审查报告 Markdown、QC 输出 txt、示例数据 |

## 8 张证据登记表（skill 之间传递证据的载体）

`claim_ledger.csv` · `result_registry.csv` · `poc_registry.csv` · `run_record.csv`
`numerical_diagnostics.csv` · `figure_evidence.csv` · `consistency_audit.csv` · `review_pass_items.csv`

## 目录结构

```
math_model2/
├─ index.html          面板骨架（侧边导航 + 顶栏 + 视图容器）
├─ css/style.css       设计系统（卡片 / 表格 / 徽标 / 门禁清单 / 表单）
├─ js/data.js          技能元数据层（技能 / 阶段 / 登记表 / 门禁 / 红线 / 路由 / 评分）
├─ js/app.js           应用逻辑（9 个视图、状态持久化、CSV、QC 输出、导出）
└─ README.md
```

## 核心原则（来自 skill 契约）

- **证据优先**：任何论文级声明必须能沿 `claim → result/figure → run → verification` 链条回溯。
- **数字冻结**：结果需冻结为 `paper-ready`，跨工件数值 / 单位 / 场景必须一致。
- **路由即许可**：下游模块被路由 ≠ 可产出论文级内容，须先满足上游门禁。
- **违反门禁 = 阻塞项**，不是风格提示；红线违反时不得软化 `blocked` 判定。
- **防模板污染**：禁止旧竞赛的数值、路径、场景标签残留进新论文。

## 说明

面板仅把 skill 的**方法论与工件契约**操作化，不替代 skill 本身。
实际建模时，仍应在 AI IDE 中把仓库里的 `math-*` 技能放入可发现的 skills 目录，
由 AI 按事件触发调用；本面板负责记录证据、判定门禁、生成 QC 输出与提交判定。

AI 负责组织证据链与可复现材料；人负责定方向、做取舍、验事实、审表达、负责任。
