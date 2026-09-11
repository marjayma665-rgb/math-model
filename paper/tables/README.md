# 表格清单（math-table · S6 表格层）

本目录存放正文与附录的**全部三线表**（LaTeX 片段，由 `paper/sections/*.tex` 以
`\input{tables/...}` 引入）。表的编号由 LaTeX 自动生成，故本文档只按**逻辑名**索引。

## 一、清单与放置

| 文件 | 表内容 | 放置节 | 证据来源 | 状态 |
| --- | --- | --- | --- | --- |
| `t1-official-test.tex` | 表 1 / 表 2：问题 3、问题 4 正式测试结果（题面规定列） | 五、模型的求解 | 待 E2 模拟器返回 | **骨架（待填）** |
| `t2-drill-q3.tex` | 问题 3 演练结果 + 守卫降级对照 | 五、模型的求解 | `R03_q3_search/summary.json`、RES020–RES023、D020–D026 | 已填 |
| `t3-mc-q3.tex` | 问题 3 蒙特卡洛稳健性（30 次） | 五、模型的求解 | `R03/summary.json`、RES024–RES026、D024 | 已填 |
| `t4-drill-q4.tex` | 问题 4 演练结果（LSC 三环）+ 漏检率方案对照 | 五、模型的求解 | `R04_q4_search/summary.json`、RES030–RES036、D030–D039 | 已填 |
| `t5-key-results.tex` | 逐问关键结果汇总（Q1–Q4 + 门限接口） | 五、模型的求解 | RES###、D###、`R0*/summary.json` | 已填 |
| `t6-criterion.tex` | 关键判据的表达式、阈值与实测结论 | 六、模型的检验 | `numerical_diagnostics.csv` 全 38 项 | 已填 |
| `t7-sensitivity.tex` | 灵敏度：已实测项 + 待执行项（两张表） | 七、灵敏度分析与稳健性 | D012 / D013 / D014 / D032–D035 | 已填 |
| `t8-frozen-appendix.tex` | 附录：冻结结果全表（26 条，`longtable`） | 附录 C 补充数据表 | `result_registry.csv` | 已填 |

## 二、硬性约定

1. **数值唯一来源**：正文表格中的所有数值只能来自
   `artifacts/registries/result_registry.csv`（`status=frozen` 且 `verified=Y`，即论文级）
   或 `numerical_diagnostics.csv`（含阈值与实测值）。未登记为冻结行的**过程量**
   （如请求次数、$B^{*}$ 坐标、蒙卡分位数）必须在表注中标注 `run_id`。
2. **记法唯一来源**：全表使用 `paper/sections/03-notation.tex` 的规范记法；
   附录表 `t8` 的 `metric` 列照抄 registry 原文以保证逐字可复算，映射关系见
   `artifacts/reports/notation_audit.md`。
3. **精度**：冻结值按 registry 原样引用（不截断、不扩位）；过程量按「长度/时间 3 位小数、
   角度 1 位小数、比率 6 位小数、面积 3 位小数或科学计数法」记录；无量纲量单位列写 `--`。
4. **E2 未执行项**：`t1` 的数据格一律为「待填（E2）」，严禁以演练值或估计值填充
   （对应红线：不得以未实测数据充数）。
5. **否证型结论**：`t6` 中 D012、D030、D051 三项为「被实测否决」的判据，必须在正文中
   按「发现问题 $\to$ 修正实现」叙述，不得隐去。
