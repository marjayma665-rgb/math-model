# 符号与记法统一审计报告

> **执行技能**：`math-table`（S6 表格层：符号表 / 结果表 · 三线表）
> **日期**：2026-09-10
> **输入**：`artifacts/handoff/model_handoff.md`、`artifacts/handoff/assumptions.md`、
> `artifacts/handoff/problem_brief.md`、`paper/sections/*.tex`（原骨架）、
> `artifacts/registries/*.csv`、`code/outputs/R0*/summary.json`
> **输出（规范件）**：
> - 符号表 → `paper/sections/03-notation.tex`（分组三线表，全文唯一权威）
> - 机器可读副本 → `artifacts/handoff/notation_table.csv`（65 条）
> - 结果表 → `paper/tables/t1…t8`（8 张，清单见 `paper/tables/README.md`）

---

## 一、审计结论

- 全文符号原有 **14 处冲突/混用**（下文 C-01…C-14），其中 **10 处为同名异义或同义异名**，
  4 处为「复合字段 / 取数口径」问题。
- 本轮已**全部给出裁定**并落到规范件；其中 C-01…C-10 属记法层面的重命名，
  已在 `model_handoff.md` 就地统一（改动位置逐条记录于第二节）。
- **未改动任何冻结数据**：`result_registry.csv` 的 `value`、`status`、`verified` 字段零改动；
  其 `metric` 文本中的旧记法（如 `站位环半径 ρ*`）**保留原文**，以保证逐字可复算，
  正文一律改用规范记法，映射见第三节。
- 残留 2 项需其他工件配合（C-13 图注、C-14 诊断值串联），已登记为残余项。

---

## 二、冲突清单与裁定

| 编号 | 位置 | 冲突描述 | 裁定（规范记法） | 落地位置 |
| --- | --- | --- | --- | --- |
| C-01 | `paper/sections/03-notation.tex`（原骨架） | 目标区域记 $V$，与全文「集合用花体」体系不一致 | $\mathcal{T}=\mathrm{B}(O,1800)$ | 符号表 N001 |
| C-02 | `model_handoff.md` §3.3 / §4.2 vs §1–§2 | 圆盘记 $B(c,r)$ 与**第二检测点** $B$ 同名（同一文件内并存，最易误读） | 圆盘改**正体** $\mathrm{B}(c,r)$，点 $B$ 保持斜体 | N002 / N008 |
| C-03 | §2.1 vs §3.2 vs §3.3 | 源位置 $S$、状态 $s_k$、站位集合 $\mathcal{S}$ 三处 $s/S$ 混用 | 源位置 $\mathbf p$；状态 $x_k$；站位 $\mathbf s_j$ | N005 / N035 / N004 |
| C-04 | §3.1 / §3.2 vs §4.2 | **机器狗位置**与**源位置**同记 $\mathbf p$，同名异义 | 机器狗位置 $\mathbf q$；源位置 $\mathbf p$ | N006 / N005 |
| C-05 | §0.2 / §1 vs §4.1 / §4.2 | 检测点有 $P_i$、$\mathbf q$、$\mathbf s_j$ 三种写法 | 统一为 $\mathbf s_j$（集合 $\mathcal{S}$） | N004 |
| C-06 | §0.2 / §1.4 vs §3.4 vs §1 | 面积记 $S^{*}$、又记 $A$（§3.4 的 $\sqrt{nA}$），与**第一检测点** $A$ 冲突 | 面积 $A_{\mathcal{D}}$ / $A_{\mathcal{T}}$；巡回点数 $n_\star$ | N050 / N060 / N058 |
| C-07 | §3.2 vs §0.2 / §2.2 | 站位环半径 $\rho^{*}$ 与源距离 $\rho$ 同根，且 §3.2 的求解式内 $\rho$ 先作未知量、再作输出量 | 站位环半径 $r_{\mathrm{ring}}^{*}=1122.9558$ m | N046 |
| C-08 | §2.1 vs §4.1 | 检测点侧方位角 $\alpha,\beta$（§2.1）与源侧方位角 $\alpha_1,\alpha_2$（§4.1）同名异义 | 检测点侧 $\alpha,\eta$，交会角 $\theta_{\mathrm{cross}}$；源侧 $\kappa_j$，视角差 $\psi$ | N040–N044 |
| C-09 | §3.2 vs §0.2 | 策略目标 $J(\pi)$ 与度量 $J_{\mathrm{diam}}(\cdot)$ 同名 | 策略目标 $\Phi(\pi)=\mathbb{E}[t_v(\pi)]$ | N038 |
| C-10 | 论文模板 vs `model_handoff` | 时间记号两套：$t_{\mathrm{move}},t_{\mathrm{band}},T$ 与 $\tau_{\mathrm{move}},\tau_{\mathrm{switch}}$ | 单次耗时统一 $\tau_{\cdot}$；上限 $T_v^{\max}$；耗时 $\bar t_v$；实测 $t_{\mathrm{real}}$ | N026–N033 / N063 |
| C-11 | `result_registry.csv` RES010/012/013 | `value` 为复合字段 `132.0,1550.0`、`unit` 为 `deg,m`，违反「一列一单位」 | 正文表格拆成两列（$\theta^{*}$ / $r^{*}$）并注明顺序；registry 作为冻结快照保留原样 | `t8` / `t5` |
| C-12 | `result_registry.csv` vs `paper/main.tex` / `code/README.md` | 结果状态字段取值 `frozen`，而文档声明口径写作 `paper-ready`，两者未对齐 | **裁定**：`status=frozen ∧ verified=Y` **即**论文级（paper-ready）；正文表注明确写出该判等 | `paper/tables/README.md` 二.1 |
| C-13 | `figure_evidence.csv` | 11 行的 `caption` 列为空，图注尚未落笔 | 图注由 `math-figure` 补齐；**表的表注已自备**，故表格层不阻塞 | 残余项 R-01 |
| C-14 | `numerical_diagnostics.csv` D013/D014 等 | `value` 为多值串联（如 `0.000;3235333.197;8687889.042`），无法直接进表 | 结果表按行拆解呈现（`t7` 灵敏度表），并注明对应三档；registry 原文保留 | `t7` |

---

## 三、旧记法 → 规范记法映射（供一致性审计逐条比对）

| registry / 旧文档写法 | 规范记法 | 出现在 |
| --- | --- | --- |
| `V` | $\mathcal{T}$ | 论文模板符号表 |
| `S`（源位置） | $\mathbf p$ | `model_handoff` §2.1 |
| `S*` | $A_{\mathcal{D}}$ | `model_handoff` §0.2 / §1.4 |
| `P_i` | $\mathbf s_j$ | `model_handoff` §0.2 |
| `B(c,r)` | $\mathrm{B}(c,r)$ | `model_handoff` §3.3 / §4.2 |
| `s_k` | $x_k$ | `model_handoff` §3.2 |
| `J(π)` | $\Phi(\pi)$ | `model_handoff` §3.2 |
| `ρ*`（站位环半径，RES020） | $r_{\mathrm{ring}}^{*}$ | `result_registry.csv` RES020、D021 |
| `α_j`（源侧视角，§4.1） | $\kappa_j$ | `model_handoff` §4.1 |
| `β`（B 点方位角，§2.1） | $\eta$ | `model_handoff` §2.1 |
| `C_ε 面积`（RES015） | $A_{\mathcal{C}}$ | `result_registry.csv` RES015 |
| `t_move / t_band / T` | $\tau_{\mathrm{move}} / \tau_{\mathrm{switch}} / T_v^{\max}$ | 论文模板符号表 |
| `d_gate`（RES050）、`r_clr` | $d_{\mathrm{gate}}$、$r_{\mathrm{clr}}$ | `result_registry.csv` RES050、假设 A17 |

---

## 四、结果表与证据链的对应（`math-table` 交付）

| 表 | 文件 | 数值来源 | 是否为论文级冻结值 |
| --- | --- | --- | --- |
| 表 1 / 表 2（正式测试） | `t1-official-test.tex` | 待 E2 返回 | —（骨架，数据格为「待填（E2）」） |
| 演练结果（问题 3） | `t2-drill-q3.tex` | RES020–RES023、D020–D026、`R03/summary.json` | 是（过程量已在表注标明） |
| 蒙特卡洛（30 次） | `t3-mc-q3.tex` | RES024–RES026、D024、`R03/summary.json` | 是（标准差/分位为过程量） |
| 演练结果（问题 4） | `t4-drill-q4.tex` | RES030–RES036、D030–D039、`R04/summary.json` | 是 |
| 逐问关键结果 | `t5-key-results.tex` | RES### + D### + `R02/summary.json` | 是（过程量逐条标注） |
| 判据对照 | `t6-criterion.tex` | `numerical_diagnostics.csv` 全 38 项 | 是（含 3 项否证型） |
| 灵敏度 | `t7-sensitivity.tex` | D012 / D013 / D014 / D032–D035；待执行项单列 | 是（待执行项显式标注） |
| 冻结结果全表（附录） | `t8-frozen-appendix.tex` | `result_registry.csv` 全 26 条 | 是（逐字照抄） |

**表格层覆盖度**：26 条冻结结果在 `t5`+`t8` 中 **26/26 全覆盖**；
38 项数值诊断在 `t6`+`t7` 中 **38/38 全覆盖**。

---

## 五、残余项（不在本技能范围，已登记）

| 编号 | 残余项 | 责任技能 | 说明 |
| --- | --- | --- | --- |
| R-01 | `figure_evidence.csv` 的 `caption` 列 11 行全空 | `math-figure` | 图注待补；不影响表格层 |
| R-02 | `status` 字段建议增加 `paper_ready` 布尔列（当前靠 `frozen ∧ verified=Y` 判等） | `math-code` + `math-hub` | 本次以表注声明替代，未改冻结表 |
| R-03 | 五项未执行灵敏度扫描（$R_{\min}$、$v$、$\delta$、$N$、定向源占比） | `math-code`（E1） | 已在 `t7` 第二张表显式标注「待执行」 |
| R-04 | 表 1 / 表 2 的正式测试数据 | `math-code`（E2） | 前置：E1 达标（B-03） |
| R-05 | 旧记法文本仍留在部分历史工件（`problem_brief.md`、`dag.md` 的历史行） | `math-hub` | 按第三节映射读取，正文不受影响 |
