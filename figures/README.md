# figures/ —— 图表产出目录

由 `math-templates` 技能铺设（S0 环境与资产准备）。本目录存放**进入论文正文的图**。

## 硬性规则

| 规则 | 说明 |
| --- | --- |
| 证据绑定 | 每张图必须绑定一个 `claim_id` 与一个结果来源，登记于 `artifacts/registries/figure_evidence.csv` |
| 分辨率 | 正文图不低于 300 dpi；矢量图优先（PDF/EPS） |
| 命名 | `fig_<分问>_<主题>.pdf`，如 `fig_q1_search_path.pdf`；禁止中文与空格 |
| 编号连续 | 图号按正文出现顺序连续，附录图单独编号 |
| 视觉检查 | 字号不小于正文的 80%，坐标轴含单位，图例无遮挡 |
| 匿名 | 图内不得出现学校、姓名、队号 |

## 工作流

1. 由 `math-code` 生成绘图脚本并输出图片到本目录 →
2. 由 `math-figure` 做视觉就绪检查 →
3. 在 `figure_evidence.csv` 登记 `figure_id / filename / claim_id / result_ref / dpi / visual_check` →
4. `visual_check = pass` 后方可在正文引用。

> 触发门禁 `eg9`（图表要进入正文）时，须先完成图证据行与视觉就绪检查。
> 无法绑定声明的图，降级到附录或直接删除（红线 `rl8`）。

## 图表清单（S6 · math-figure）

正文图 11 张（`FIG-01…FIG-11`）：每张产出 `fig_*.pdf` + 同名 `fig_*.png`（300 dpi），逐张登记于 `figure_evidence.csv`（`visual_check=pass`）。
样式库 `chart-templates/paper_style.py`；生成器 `code/make_figures.py`。

**声明绑定**：`claim_id` 取 `paperReadyConclusions`（PR-01…PR-12），已全部登记 `claim_ledger.csv`（12 条 `verified=Y`）。

**待办（math-code）**：`C_eps_contour.csv` 实为单位圆（r≡1），等值线未写出；图 5 改由 `B_scan.csv` 现场取水平集。

| 图号 | 文件 | 声明 |
| --- | --- | --- |
| FIG-01 | fig_flow_overview | PR-01/04/07/10 |
| FIG-02 | fig_q1_region_geometry | PR-01 |
| FIG-03 | fig_q1_cover_criterion | PR-02 |
| FIG-04 | fig_q2_bscan_map | PR-04 |
| FIG-05 | fig_q2_candidate_region | PR-05 |
| FIG-06 | fig_q2_rho_scan | PR-04 |
| FIG-07 | fig_q3_ring_coverage | PR-07 |
| FIG-08 | fig_q3_tv_montecarlo | PR-08 |
| FIG-09 | fig_q3_gate_criterion | PR-09 |
| FIG-10 | fig_q4_lsc_design | PR-10 |
| FIG-11 | fig_q4_identifiability | PR-11/PR-12 |
