# 数模作战平台与 2026 国赛 B 题解题实录

**无线电干扰源的快速自动定位与清除** · 高教社杯全国大学生数学建模竞赛

[阅读完整论文 PDF](exports/CUMCM2026B-paper.pdf) · [查看四问源码](code/src/) · [查看实验输出](code/outputs/) · [启动作战平台](#启动作战平台) · [复现实验](#复现实验)

机器狗第一次测到信号，只知道一个带误差的方向。下一步该走多远、向哪走？如果在新位置收不到信号，又该怎样判断干扰源是否存在？本项目从这两个决策出发，研究如何在有限时间内搜索、定位并清除多个干扰源。

仓库同时提供一套浏览器端**数模作战平台**。平台管理从审题到提交的任务、实验记录和论文证据，Python 程序负责求解与仿真。读者可以直接阅读论文，也可以沿着一条结论回查图表、参数和代码。

## 赛题与建模思路

目标区域是半径 **1,800 m** 的圆，包含 **10–16 个干扰源**，涉及频道 1–20。每次测向允许 ±1° 误差。多走一段路可能改善定位精度，也会增加任务耗时。遇到定向源时，即使距离足够近，机器狗也可能处在信号覆盖范围之外。

![从测向定位到混合源搜索的建模流程](figures/fig_flow_overview.png)

### 第一问 · 多次测向后，干扰源可能在哪里？

将每次测向的误差范围表示为一个楔形区域，取所有楔形的交集，得到可行位置集合。对有界多边形，用旋转卡壳求直径 $d$，用 Welzl 算法求最小覆盖圆半径 $R^*$。

**直径只能描述最远两点之间的距离。** 以这两点为直径画圆，能覆盖整个区域的充要条件是 $R^*=d/2$。等边三角形给出了直观反例，第三个顶点会落在圆外。这个区别直接影响第三问中机器狗能否安全地执行清除动作。

[几何算法](code/src/geom.py) · [第一问计算](code/src/q1_diameter.py) · [覆盖判据图](figures/fig_q1_cover_criterion.png)

### 第二问 · 第二次检测应该选在哪里？

源距离未知时，对每个候选站位扫描 5–1,500 m 的可能源距离，取定位区域直径的最大值作为精度指标。下表展示同一次搜索在不同偏好下选出的站位。角度采用论文中的极坐标约定。

| 选点偏好 | 角度 | 移动距离 | 最坏情形定位直径 |
| --- | ---: | ---: | ---: |
| 精度优先 | 132° | 1,550 m | 78.36 m |
| 行走优先 | 24° | 425 m | 360.15 m |
| 约束下选点 | 49° | 1,075 m | 112.39 m |

与精度优先方案相比，约束方案少走 475 m，按 5 m/s 计算可节省 95 s，代价是最坏情形定位直径增加约 34 m。

[选点算法](code/src/q2_second_point.py) · [候选点扫描数据](code/outputs/R02_q2_second_point/B_scan.csv) · [扫描热力图](figures/fig_q2_bscan_map.png)

### 第三问 · 如何搜索并清除全向源？

先用七个环形站位覆盖目标区域，再按各源的定位结果安排巡游和补测。当最小覆盖圆半径不超过清除半径 20 m 时，在圆心执行清除即可覆盖全部可能位置。

在最小探测距离 1,000 m 的条件下，七站位方案在 10 万个采样点中没有遗漏。16 源、30 次蒙特卡洛仿真的清除率为 **100%**，虚拟时间均值为 **7,952.4 s**，第 95 百分位为 **9,340.7 s**。虚拟时间反映任务耗时，与程序实际运行的 1,200 s 上限分别计量。七站位是可行方案，站位数的最小性尚未证明。

[搜索策略](code/src/q3_search.py) · [仿真输出](code/outputs/R03_q3_search/) · [耗时分布](figures/fig_q3_tv_montecarlo.png)

### 第四问 · 如何避免漏掉定向源？

一次未收到信号有三种可能，分别是无源、超距和方向盲区。为降低误判风险，模型检查每个候选位置是否被探测距离内的站位从多个方向围住。具体判据是该位置落在这些站位的凸包内部。

| 全向源的七站位覆盖 | 混合源的三环 46 站位设计 |
| :---: | :---: |
| ![七站位覆盖](figures/fig_q3_ring_coverage.png) | ![三环局部环绕设计](figures/fig_q4_lsc_design.png) |

三环方案在 21,601 个网格点上全部通过局部环绕检验。论文的定向源模拟中，七站位方案漏检率为 **19.5%**，三环方案未观察到漏检。混合源单次演练的虚拟时间为 **12,853.0 s**。这些数值对应本项目的网格、随机样本和演练条件，不能直接外推到任意真实场景。

[混合源搜索](code/src/q4_search.py) · [局部环绕判据](code/src/lsc.py) · [实验输出](code/outputs/R04_q4_search/)

## 启动作战平台

平台由 HTML、CSS 和 JavaScript 构成，无需安装前端依赖。已下载仓库的读者可直接在项目根目录运行最后一条命令。

```bash
git clone https://github.com/marjayma665-rgb/math_model2.git
cd math_model2
python -m http.server 8123 --bind 127.0.0.1
```

打开 [本机作战平台](http://127.0.0.1:8123/)。状态保存在当前浏览器的本地存储中。换设备、换端口或清理浏览器数据前，请先导出状态 JSON 和登记表。直接打开 [index.html](index.html) 也可使用界面，部分浏览器会限制本地文件的存储权限。

### 用平台组织一次比赛

| 阶段 | 在平台上的操作 | 本项目中的对应材料 |
| --- | --- | --- |
| 审题与分工 | 在总览记录题目、约束、阻塞项和交付物，按 S0–S8 阶段查看下一步任务 | [模型交接文档](artifacts/handoff/model_handoff.md) |
| 建模与编程 | 从技能矩阵查看 14 个模块的输入与产出，先做小规模验证，再登记正式运行 | [验证脚本](code/tests/) · [运行记录](artifacts/registries/run_record.csv) |
| 写作与核对 | 导入 CSV，关联论文论断、数值和图表，检查缺失引用及口径冲突 | [结果表](artifacts/registries/result_registry.csv) · [图表证据](artifacts/registries/figure_evidence.csv) |
| 提交前检查 | 检查阻塞项和 15 项提交条件，导出审查报告、状态 JSON 与 CSV | [一致性审查](artifacts/registries/consistency_audit.csv) · [论文交付目录](exports/) |

**示例：核对第三问的平均耗时。** 在“证据登记表”中导入仓库里的运行记录和结果表，查找 `q3_search.py` 对应的运行参数。进入 [R03 输出目录](code/outputs/R03_q3_search/) 核对重复次数与时间统计，再对照[论文中的蒙特卡洛表格](paper/tables/t3-mc-q3.tex)。这样可以区分单次演练的 6,879.9 s 和 30 次仿真的均值 7,952.4 s。

平台的八张核心登记表覆盖论断、结果、小规模验证、运行记录、数值诊断、图表证据、一致性审查和复核条目。可在 [registries](artifacts/registries/) 中查看原始文件。网页操作保存在浏览器中，更新仓库文件需要手动导出并提交。

## 复现实验

以下命令取自[运行记录](artifacts/registries/run_record.csv)，将原机器的解释器绝对路径替换为当前环境的 `python`。原记录使用 Python 3.14。建议在独立副本的根目录运行，避免覆盖已归档的实验结果。

```bash
python -m pip install numpy
python code/src/q1_diameter.py --seed 20260910
python code/src/q2_second_point.py --seed 20260910
python code/src/q3_search.py --seed 20260910 --n 16 --repeats 30 --cov-points 100000
python code/src/q4_search.py --seed 20260910 --n 16 --mc 200
```

四问的输出分别位于 [code/outputs](code/outputs/) 下的 R01–R04 目录。`OFFICIAL_*` 目录保存赛时测试记录，离线仿真与赛时测试应分开解读。需要检查计算口径时，可查阅[参数配置](code/src/config.py)、[仿真器](code/src/simulator.py)和[数值诊断](artifacts/registries/numerical_diagnostics.csv)。

## 项目导航与致谢

- **前端开发** · [界面入口](index.html)、[交互逻辑](js/app.js)、[阶段和检查规则](js/data.js)、[样式](css/)。
- **论文与图表** · [LaTeX 主文件](paper/main.tex)、[章节](paper/sections/)、[表格](paper/tables/)、[绘图脚本](code/make_figures.py)、[全部插图](figures/)。
- **平台方法来源** · 作战平台参考 [My-MathModeling-skills](https://github.com/capwitf/MY-MathModeling-skills)（MIT License）的竞赛流程和证据管理方法。网页可独立使用，技能矩阵中的指令供配置相应技能的开发环境使用。
