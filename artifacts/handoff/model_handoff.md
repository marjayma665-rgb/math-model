# model_handoff.md —— 分问建模交接（S3）

> **技能**：`math-model`（模型建立 · S3）
> **上游**：`artifacts/handoff/problem_brief.md`（S1 范围锁）· `hub_state.json`（8 项裁定）· `research_brief.md`（S2 方法先例）
> **下游**：`math-hub`（模型质量门禁复核）→ `math-code`（S4，`eg5`：须先有本文件）
> **本次产出**：本文件 + `artifacts/handoff/assumptions.md`（假设清单 A01–A22）+ `artifacts/reports/model_quality_review.md`（回写至 S3 状态）
> **门禁**：`eg5` 于本文件定稿后成立；`eg4` 已于 S2 履行，本轮**未**改变主模型路线
> **一句话结论**：问题 1/2/3 的模型已闭合；问题 4 的 **P0 B-01「不漏源」完备性论证已给出可执行判据（§4.2，局部环绕判据 LSC）**，据此 B-01 具备关闭条件，但**判据的数值校验须由 S4 执行**，故本轮仍记 `conditional`。

---

## 0. 交接口径

### 0.1 三句话交接（给 `math-code`）

1. **问题 1**：把每条示向度写成「±1° 楔形 = 2 个半平面」，求 $2n$ 半平面交得凸多边形 $\mathcal{D}$，用旋转卡壳取直径 $d$；覆盖性用 Welzl 算 $R^*$，判定式 **$R^*=d/2$**。
2. **问题 2**：对源距离 $\rho$ 取**最坏情形**聚合，令 $J(B)=\max_{\rho\in[\rho_{\min},\rho_{\max}]}\operatorname{diam}\mathcal{D}(B,\rho)$；最优第二点是「精度-成本」权衡的解，候选区域 = $\{B:J(B)\le\varepsilon\}$。
3. **问题 3/4**：先把「保证式探测」与「清除巡游」两阶段解耦；问题 4 在探测阶段加**局部环绕判据**（§4.2）以保证定向源不漏。**全程用虚拟时间 $t_v$ 度量，另设现实 1200 s 守卫。**

### 0.2 符号表（MQ-01）

**规范符号表已统一由 `math-table` 技能维护**，唯一权威位置：

- 论文版（三线表，分组）：`paper/sections/03-notation.tex`
- 机器可读版（65 条）：`artifacts/handoff/notation_table.csv`
- 记法审计与旧→新映射：`artifacts/reports/notation_audit.md`

本文件及下游 `math-code` 一律使用规范记法。**关键约定**（避免同名异义）：

| 记号 | 含义 | 已弃用写法 |
| --- | --- | --- |
| $\mathbf s_j$ | 检测点（站位）位置；集合 $\mathcal{S}=\{\mathbf s_j\}$ | $P_i$ |
| $\mathbf p$ | 干扰源真实位置 | $S$（§2.1） |
| $\mathbf q$ | 机器狗当前位置 | $\mathbf p$（§3.1/§3.2 的机器狗位置） |
| $\mathrm{B}(c,r)$ | 闭圆盘（正体算子） | $B(c,r)$（与斜体点 $B$ 混淆） |
| $x_k$ | 第 $k$ 步状态 | $s_k$ |
| $\Phi(\pi)=\mathbb{E}[t_v(\pi)]$ | 策略目标 | $J(\pi)$ |
| $A_{\mathcal{D}}$ / $A_{\mathcal{T}}$ | 定位区域 / 目标区域面积 | $S^{*}$、$A$ |
| $r_{\mathrm{ring}}^{*}$ | 站位环半径（$=1122.9558$ m） | $\rho^{*}$ |
| $\kappa_j$ / $\psi$ | 源侧方位角 / 源侧视角差 | $\alpha_j$（§4.1） |
| $\eta$ | 由 $B$ 看源的方位角 | $\beta$（§2.1） |
| $\tau_{\cdot}$ | 单次动作虚拟耗时 | $t_{\mathrm{move}},t_{\mathrm{band}}$ |

---

## 1. 问题 1 —— 交会定位的区域直径算法与覆盖性判定

### 1.1 模型（对应 D1-01 / D1-02 / MQ-11）

第 $i$ 个检测点 $P_i$、示向度 $\varphi_i$、误差界 $\delta=1°$。误差带给出楔形

$$W_i=\{X:\ \angle(P_i\!\to\! X)\in[\varphi_i-\delta,\ \varphi_i+\delta]\},\qquad \mathcal{D}=\bigcap_{i=1}^{n}W_i \quad(\text{Q2 裁定 A}).$$

**半平面表示**（把楔形精确代数化，供算法直接用）：记 $\mathbf u_i=(\cos\varphi_i,\sin\varphi_i)$，$\mathbf n_i^{L,R}=\big(\cos(\varphi_i\mp\delta),\ \sin(\varphi_i\mp\delta)\big)$。楔形 = 两条边界射线所夹、且**张角 $2\delta<180°$** 的锥形区域，等价于

$$W_i=\{X:\ \mathbf e_z\cdot\big((X-P_i)\times \mathbf n_i^{L}\big)\le 0\}\ \cap\ \{X:\ \mathbf e_z\cdot\big((X-P_i)\times \mathbf n_i^{R}\big)\ge 0\},$$

即**两个以 $P_i$ 为公共边界点的半平面之交**（$P_i$ 为楔顶，两半平面边界都过 $P_i$；仅当 $P_i=O$ 时才可说「含原点」）。因此 $\mathcal{D}$ 是 $2n$ 个半平面的交 —— **凸集**。**否决交点凸包（Q2 裁定 B）的理由**：任取两条纯方位射线的交点仅是 $\mathcal{D}$ 的一个角点候选，其凸包是 $\mathcal{D}$ 的**超集**，会把角约束之外的物理不可能位置计入，系统性高估不确定度；且当 $n\ge3$ 时凸包包含大量未受任何楔形约束的点。

**退化情形必须显式处理（MQ-09）**：

| 情形 | 判据 | 处置 |
| --- | --- | --- |
| 空交 | 半平面交得空多边形 | 报告「量测不相容」；回溯检查是否 $\lvert\delta\rvert$ 取值或检测点重复 |
| 无界 | 边界法向的凸包不以原点为内点（含 $n=1$；「同一开半圆」为其特例，会漏判法向仅取 $0°/180°$ 两族的情形） | 报告无界（记为 $d=\infty$），触发补测 |
| 平行/近平行边界 | 相邻边界夹角 $<10^{-9}$ rad | 归并重复半平面，避免退化顶点 |
| 边界平行于坐标轴以外的数值问题 | 全部运算用相对坐标平移 + 长双精度容差 $\epsilon_{\text{mach}}\cdot\mathrm{scale}$ | 见 §1.6 验证 |

### 1.2 算法（对应 D1-04 · 伪代码级）

```
输入: 检测点 {P_i}, 示向度 {φ_i}, 误差界 δ
1  对每个 i: 生成 2 个半平面 (过 P_i, 法向由 φ_i±δ 给出)
2  半平面交(HalfPlaneIntersection): 按极角排序 O(n log n) → 双端队列增量求交
3  输出 D 的顶点序列 (逆时针, 去共线点)
4  若 |顶点| > 1: 旋转卡壳(rotating calipers) 求最远点对 → d      O(h)
5  若 |顶点| == 1: d ← 0
6  最小覆盖圆: Welzl 期望 O(h) → R*
7  返回 (D, d, area(D), R*, isBounded)
```

- **复杂度**：步骤 2 为 $O(n\log n)$（排序主导，增量求交为线性），步骤 4、6 为线性/期望线性 ⇒ **总 $O(n\log n)$ 时间、$O(n)$ 空间**（$n$ 为检测点数，本题 $n\le 10$，实际可忽略）。
- **数值稳健性**：半平面改用齐次坐标 $(a,b,c)$ 表示 $ax+by\le c$；比较用「叉积 + 归一化」判据；顶点取相邻边界交点后**回代校验**（$10^{-9}$ 相对容差）。

### 1.3 覆盖性判定（对应 D1-03 · MQ-12）

**命题**：设 $d=\operatorname{diam}(\mathcal{D})$，$R^{*}$ 为 $\mathcal{D}$ 的最小覆盖圆半径，则

$$\boxed{\ \text{以 }d\text{ 为直径的圆能覆盖 }\mathcal{D}\iff R^{*}=\tfrac{d}{2}\iff \operatorname{diam}(\text{最小覆盖圆})=\operatorname{diam}(\mathcal{D})\ }$$

**证明**：
（⇒）设 $C$ 为直径 $d$、半径 $d/2$ 的圆且 $\mathcal{D}\subseteq C$。取 $\mathcal{D}$ 中实现直径的点对 $A,B$（$\lvert AB\rvert=d$）。任何覆盖 $A,B$ 的圆半径 $\ge d/2$，而 $C$ 的半径恰为 $d/2$，故 $C$ 是覆盖 $\mathcal{D}$ 的最小覆盖圆之一，$R^{*}=d/2$。
（⇐）设 $R^{*}=d/2$，取最小覆盖圆 $C^{*}$，其直径 $=d$，且 $\mathcal{D}\subseteq C^{*}$ —— 即存在一个以 $d$ 为直径的圆覆盖 $\mathcal{D}$（覆盖性只问「能否」，与圆心位置无关）。

**推论（Jung 定理，S06）**：平面上几何跨度为 $d$ 的集合必含于半径 $\le d/\sqrt3$ 的圆内，即

$$\frac{1}{2}\ \le\ \frac{R^{*}}{d}\ \le\ \frac{1}{\sqrt3}\approx0.5774 .$$

**故覆盖一般不成立** —— 只需 $R^{*}>d/2$。**最小反例（可画、可算、可进论文图）**：$\mathcal{D}$ 取边长 $d$ 的等边三角形：直径 $=d$，最小覆盖圆为其外接圆，$R^{*}=d/\sqrt3\approx0.577d>d/2$ ⇒ 以 $d$ 为直径的圆**不能**覆盖。等宽曲线（Reuleaux 三角形）同样取到 $R^{*}=d/\sqrt3$ 的紧界。

**【推断 · 须 S4 数值验证】** 本题 $\mathcal{D}$ 是若干张角仅 $2°$ 的窄楔形之交，形状细长；当 $\mathcal{D}$ 退化为线段时 $R^{*}\to d/2$。故**典型算例中覆盖很可能成立**，但这是数值命题，**不得写成定理**。

### 1.4 结果 schema（MQ-04）

| 字段 | 含义 | 单位 | 精度 |
| --- | --- | --- | --- |
| `case_id` | 算例编号 | — | — |
| `n_points` | 检测点数 | 个 | 整数 |
| `D_vertices` | $\mathcal{D}$ 顶点序列 | m | 6 位小数 |
| `is_bounded` / `is_empty` | 退化标志 | bool | — |
| `diam` | 直径 $d$ | m | 6 位小数 |
| `diam_pair` | 实现直径的点对索引 | — | — |
| `area` | 面积 $S^{*}$ | m² | 6 位小数 |
| `R_star` | 最小覆盖圆半径 | m | 6 位小数 |
| `cover_ratio` | $2R^{*}/d$ | — | 6 位小数（判据量） |
| `cover_holds` | $R^{*}=d/2$ 判定 | bool | 容差 $10^{-9}$ 相对 |

### 1.5 验证设计（MQ-05 · 对应 D1-05）

| 验证项 | 独立方法 | 允许偏差 |
| --- | --- | --- |
| 半平面交 | 对 $\mathcal{D}$ 用「采样点 + 逐楔形代入」判定内外，均匀撒 $10^6$ 点，比较面积占比 | $<10^{-3}$ 相对 |
| 直径 | 顶点对暴力 $O(h^2)$ 枚举 | 精确一致（容差 $10^{-9}$） |
| $R^{*}$ | 三顶点枚举（最小覆盖圆由 2 或 3 个边界点确定） | 精确一致（容差 $10^{-9}$） |
| 覆盖判据 | 随机生成 5000 个凸多边形，比较「判据结论」与「以最远点对为直径构造圆后逐顶点检验」 | 0 例不一致 |
| 退化 | 手工构造空交 / 平行 / $n=1$ 三类算例 | 分支覆盖 100% |

---

## 2. 问题 2 —— 第二检测点选择策略与候选区域

### 2.1 几何设置与决策变量

第一检测点固定为起点 $A=(0,0)$（机器狗自 $(0,0)$ 出发）。源为**全向**源，位于第一条示向度方向上的未知距离处：

$$S=\rho\,(\cos\varphi_1,\ \sin\varphi_1),\qquad \rho>0\ \text{未知}.$$

第二检测点 $B$ 为**决策变量**（二维，可落在坐标域任意可达位置）。在 $B$ 处测得第二条示向度 $\varphi_2$（误差带 $\pm1°$）。定位区域为两楔形之交：

$$\mathcal{D}(B,\rho)=W_1\cap W_2(B),\qquad \text{当 } \angle(A\!\to\!S)\ \text{与}\ \angle(B\!\to\!S)\ \text{不平行时}\ \mathcal{D}\ \text{为四边形}.$$

**两个楔形的四个顶点**（把 $\mathcal{D}$ 写成显式四边形，供解析计算）：令 $\alpha=\varphi_1$，$\beta=\angle(B\!\to\!S)$，
$\alpha^{\pm}=\alpha\pm\delta$，$\beta^{\pm}=\beta\pm\delta$。**同侧配对**的两条边界射线（同取 $+$ 或同取 $-$）的交点为顶点：

$$V_{++}=\text{ray}(A,\alpha^{+})\cap\text{ray}(B,\beta^{+}),\quad
V_{+-}=\text{ray}(A,\alpha^{+})\cap\text{ray}(B,\beta^{-}),$$
$$V_{-+}=\text{ray}(A,\alpha^{-})\cap\text{ray}(B,\beta^{+}),\quad
V_{--}=\text{ray}(A,\alpha^{-})\cap\text{ray}(B,\beta^{-}).$$

$\mathcal D$ 的顶点集为这四个点（顺序由极角排序确定，须注意两条**对侧**射线在源后方也可能相交，取**靠近源**的一支，即 $\mathcal{D}$ 中满足两楔形约束的那个有界四边形）。

### 2.2 目标：最坏情形度量（MQ-13 · Q5 裁定）

$$\boxed{\ J_{\text{diam}}(B)=\max_{\rho\in[\rho_{\min},\rho_{\max}]}\operatorname{diam}\mathcal{D}(B,\rho)  \qquad\text{（主度量）} }$$

$$J_{\text{area}}(B)=\max_{\rho\in[\rho_{\min},\rho_{\max}]}\operatorname{area}\mathcal{D}(B,\rho)\qquad\text{（辅度量，强制对照）}$$

**源距离区间的取法（须在论文中显式声明，属假设 A05）**：$\rho_{\max}=R_{\max}=1500$ m（在 $A$ 处能被测到 ⇒ $\rho\le R(A)\le1500$）；$\rho_{\min}$ 取几何下界 $\rho_{\min}=5$ m（更近即触发 `near`，不再是交会定位问题）。

**最坏情形为何取 $\rho_{\max}$ 端**（可解析论证，简化计算）：$B$ 固定时，$\mathcal{D}$ 的横向尺寸随 $\rho$ 近似**线性放大**（角误差 $\delta$ 在距离 $\rho$ 处对应弧长 $\rho\delta$），而 $\rho_{\max}$ 处交会角通常最小 ⇒ 直径通常由 $\rho=\rho_{\max}$ 取到。**但该单调性对 $\varphi_2$ 近 $180°$ 的退化构型不成立**，故 **S4 必须对 $\rho$ 网格（51 点）扫描验证单峰性**，不得直接取端点。

### 2.3 精度-成本权衡与策略（对应 D2-02 · MQ-13）

第二点须由机器狗**实际移动**到达，且**移动没有独立指令**（附件1 §2.1/§2.3），故代价必含

$$\tau_{\text{move}}(B)=\frac{\lvert AB\rvert}{v}=\frac{\lvert B\rvert}{5}\ \text{[s]},\qquad
\tau_{\text{probe}}(B)=5+1\cdot[c\ne c_m]\ \text{[s]（到达后必附一次检测）}.$$

**候选策略（三种，S4 须全部评估后择优，不得只报一种）**：

| 编号 | 策略 | 目标函数 | 说明 |
| --- | --- | --- | --- |
| **P2-a** | 纯精度最优 | $\min_B J_{\text{diam}}(B)$ | 忽略移动代价，作为基准下界 |
| **P2-b** | 精度-成本权衡（**推荐主用**） | $\min_B\ \big[J_{\text{diam}}(B)+\lambda\,\tau_{\text{move}}(B)\big]$，取 $\lambda=v=5\ \mathrm{m\cdot s^{-1}}$（故 $\lambda\tau_{\text{move}}$ 量纲为 m） | 「1 m 移动 = 0.2 s」是 $1/v$ 换算率而非 $\lambda$ 本身；正文按「等效移动距离」解释 |
| **P2-c** | 约束式 | $\min_B \tau_{\text{move}}(B)\ \ \text{s.t.}\ J_{\text{diam}}(B)\le\varepsilon$ | 与 Q15 的候选区域口径天然对齐，$\varepsilon$ 可解释为「可接受的定位不确定度」 |

> **⚠️ 文献结论不可照搬（`rl2`，承 `research_brief.md` §3.2 D4）**：高斯/CRLB 下「交会角 $\to90°$ 最优」在有界误差下**不成立**，须由 S4 参数扫描重推（$B$ 的角度与距离二维扫描，输出 $J_{\text{diam}}$ 等值线）。**面积最优与直径最优的第二点未必相同**，两度量结论不一致时**必须同时报告**（MQ-13）。

### 2.4 候选区域（对应 D2-03 · MQ-14 · Q15 裁定）

$$\boxed{\ \mathcal{C}_\varepsilon=\{\,B:\ J_{\text{diam}}(B)\le\varepsilon\,\}\cap\{\,B:\ \lvert B\rvert\le \rho_{\max}+R_{\max}\ \}\ }$$

第二项为**最坏情形可探测的「必要条件」（外逼近）**：由 $\lvert B\rvert\le\lvert B-S\rvert+\lvert S\rvert\le R_{\max}+\rho_{\max}$ 得到，**域内点不保证可测**，不得当作充要条件（在 $B$ 处仍须能收到源信号，否则无从测量）。**$\mathcal{C}_\varepsilon$ 的可计算表达**（不接受仅一张示意图）：

1. **等值线**：沿 $B$ 的极角 $\theta_B\in[0,2\pi)$ 以 $1°$ 步长、半径 $\lvert B\rvert$ 以 25 m 步长做二维网格，对每格点求 $J_{\text{diam}}$，输出水平集 $\{J_{\text{diam}}=\varepsilon\}$ 的**等值折线坐标表**（CSV）与封闭区域面积。
2. **解析近似（供论文正文，**仅在 $\beta\to90°$ 时可用**）**：当两检测点间距 $L=\lvert B\rvert\ll\rho$ **且交会角 $\beta\to90°$** 时，
   $$\operatorname{diam}\mathcal{D}\approx 2\rho\delta_{\text{rad}}+O\!\big(\delta_{\text{rad}}^2L\big),\qquad \delta_{\text{rad}}=\delta\cdot\tfrac{\pi}{180}\approx1.745\times10^{-2},$$
   此时 $\varepsilon$ 与 $B$ 的距离约束近似为 $J_{\text{diam}}$ 对 $\lvert B\rvert$ 的缓变函数，$\mathcal{C}_\varepsilon$ 近似为**以 $A$ 为心的环形扇区**。
   **$\beta\to90°$ 这一条件不可省（V08 更正）**：数值反例（$\rho=1500$ m, $\delta=1°$）给出 $\beta=90°\Rightarrow d\approx74.1$ m、$\beta=45°\Rightarrow d\approx137.1$ m、$\beta=33.7°\Rightarrow d\approx199.7$ m —— 交会角越小 $d$ 越大，故正文**不得**把 $2\rho\delta_{\text{rad}}$ 当作通式；一般构型一律以 §2.5 的半平面交数值为准。
3. **$\varepsilon$ 的选取与灵敏度（MQ-06）**：以「$\varepsilon$ 使得在 $\mathcal{C}_\varepsilon$ 内选点有可行解、且在 $\mathcal{C}_\varepsilon$ 外平均 $J$ 至少劣化 20%」为原则标定；取基准值 $\varepsilon_0$，做 $\varepsilon\in[0.6,1.4]\varepsilon_0$ 的 ±40% 扰动，报告最优第二点与候选区域面积的响应区间。**$\varepsilon$ 属 `candidateOnly`，须落入 `run_record` 后方可进正文（`rl4`）。**

### 2.5 结果 schema 与验证（MQ-04 / MQ-05 / D2-04）

| 字段 | 含义 | 单位 |
| --- | --- | --- |
| `B_opt_polar` | 最优第二点极坐标 $(\lvert B\rvert,\theta_B)$ | m, ° |
| `B_opt_xy` | 最优第二点直角坐标 | m |
| `J_diam_worst` / `J_area_worst` | 最坏情形主/辅度量 | m / m² |
| `argmax_rho` | 实现最坏情形的 $\rho$ | m |
| `tau_move` / `tau_total` | 移动/含检测的虚拟耗时 | s |
| `eps`, `C_eps_area` | 阈值与候选区域面积 | m, m² |
| `metric_conflict` | 主辅度量最优第二点是否不一致 | bool |

**验证**：① 与「网格穷举 $B$」的最优值比对（偏差 $<1\%$）；② 与「蒙特卡洛撒点构造 $\mathcal{D}$ + 直接求 $\operatorname{diam}$」比对（MC 收敛慢，容差取 $<10^{-2}$ 相对；严格的 $<10^{-6}$ 比对由 ① 的顶点枚举法承担）；③ 候选区域内/外各取 20 点做 $J$ 的对比统计（对应 D2-04：区域内 $J\le\varepsilon$ 全部成立，区域外至少 80% 违反）。

---

## 3. 问题 3 —— 全向源的自动搜索、定位与清除

### 3.1 代价模型（MQ-17：逐项拆解，与题面 $\sum$ 定义一致）

$$t_v=\underbrace{\sum\tau_{\text{move}}}_{0.2\lvert\Delta\mathbf p\rvert}+\underbrace{\sum\tau_{\text{switch}}}_{1\cdot[c\ne c_m]}+\underbrace{\sum\tau_{\text{meas}}}_{5}+\underbrace{\sum\tau_{\text{locate}}}_{3\ \text{（随 /clear）}}+\underbrace{\sum\tau_{\text{clr}}}_{2\cdot[\text{成功}]},\qquad \text{单位：s}$$

| 动作 | 虚拟耗时 | 移动等价（$v=5$ m·s⁻¹） |
| --- | --- | --- |
| 移动 | $\lvert\Delta\mathbf p\rvert/5$ | 0.2 s·m⁻¹ |
| 单次检测 `/measure` | $5+1\cdot[c\ne c_m]$ s | 25 m（不换频道）/ 30 m（换频道） |
| **全频道扫描（20 频道顺序）** | $5+19\times6=119$ s | **595 m** |
| 清除成功 `/clear` | $5$ s（定位 3 + 清除 2） | 25 m |
| 清除落空 `/clear` | $3$ s | 15 m |

> **核心换算率 $\boxed{1\ \text{次全频道扫描}\approx119\ \text{s}\approx595\ \text{m 移动}}$** —— 把「多听」与「多走」放到同一标尺，是全部策略比较的基础（`research_brief.md` §4.3）。
> **结构性约束（文献中不存在，必须显式建模）**：移动无独立指令 ⇒ **不存在纯赶路**，每次重定位至少附带 5 s（检测）或 3 s（清除落空）。

### 3.2 状态与决策（序贯决策模型）

| 量 | 含义 |
| --- | --- |
| 状态 $s_k$ | (当前位置 $\mathbf p$, 测向机频道 $c_m$, 未清除频道集合 $\mathcal{U}\subseteq\{1..20\}$, 各频道已观测记录 $\mathcal{O}_c=\{(\mathbf p,\ \text{signal type},\ \text{值})\}$, 虚拟时钟 $t_v$, 现实时钟 $t_{\text{real}}$) |
| 动作 $a_k$ | `/measure(channel, position)` 或 `/clear(channel, position)`（含隐含的位移） |
| 观测 | `direction`（含 `svd_deg`）/ `near` / `no_signal` |
| 目标 | $\min\ t_v$ **s.t.** 全部源被清除（硬约束，Q7 不降级） |

$$\min_{\pi}\ J(\pi)=\mathbb{E}\big[t_v(\pi)\big]\quad \text{s.t.}\quad \forall \text{源}\ \exists k:\ \text{clear 成功};\quad t_{\text{real}}\le\min(1200,\texttt{remaining\_real\_duration\_s})$$

**三段式策略（推荐主结构，`math-code` 按此实现）**：

**阶段 I —— 保证式扫描探测（覆盖率优先）**
取探测半径最坏值 $R_{\min}=1000$ m（$R$ 不返回 ⇒ 必须按最坏情形设计）。要让**区域外无死角**，须使所有检测点的 $R_{\min}$ 邻域之并覆盖半径 1800 m 的圆盘。**可行的 7 站位方案（覆盖性可证；「最小性」未证，面积仅给出 $n\ge\lceil1800^2/1000^2\rceil=4$）**：1 个站位在原点 $+$ 6 个站位在半径 $\rho^{*}$ 处 60° 均布，其中 $\rho^{*}$ 由「环上相邻站位之间、位于 $r=1800$ 处的最坏点」恰被覆盖解出：

$$1800^2+\rho^2-2\cdot1800\cdot\rho\cos30°=1000^2\ \Longrightarrow\ \rho^{*}=1122.9558\ \text{m}.$$

**覆盖性证明（须 S4 复算并落记录）**：把区域按角向分成 6 个 $60°$ 扇区；扇区内最坏点为半径 1800 m 处的「环间角平分线方向」，其到最近环站位的距离恰为 1000 m（由 $\rho^{*}$ 定义），其余点距离更小；圆心区域由原点站位的 1000 m 邻域覆盖 ⇒ 并集覆盖全盘。
**代价**：检测 $7\times119=833$ s；巡游 原点→环上 6 点 $=6\times1122.9558=6737.7$ m $=1347.5$ s；**合计 ≈2181 s**。

**阶段 II —— 交会定位与确认**
对每个「有信号」频道，收集其在不同站位/不同时刻的示向度记录 $\{(\mathbf p_j,\varphi_j)\}$，调用 §1 的 $\mathcal{D}$、$d$ 与 **$R^{*}$（最小覆盖圆半径）**。**终止/继续探测判据**：

$$R^{*}\le r_{\text{clr}}\ \Longrightarrow\ \text{到 MEC 圆心直接 }/clear;\qquad R^{*}>r_{\text{clr}}\ \Longrightarrow\ \text{追加检测点（§2）或驱近后再直清}.$$

**判据更正（V09/V10，S4 数值复核，见 `q3_search.py::gate_criterion_report`）**：

- **精确判据**为 $R^{*}\le r_{\text{clr}}=20$ m —— 源 $\in\mathcal{D}\subseteq\text{MEC}(\text{圆心},R^{*})$，故到 MEC 圆心直清必成。由 Jung 定理 $R^{*}\le d/\sqrt3$ 得**保守充分**条件 $d\le d_{\text{gate}}=\sqrt3\,r_{\text{clr}}\approx34.64$ m。旧稿的 $d\le2r_{\text{clr}}=40$ m 隐含了 $R^{*}=d/2$（仅当 $\mathcal{D}$ 退化为线段时成立），**已弃用**。
- **两检测点不足以达标（V10）**：$\rho=\rho_{\max}=1500$ m 时，两站交会（取最优的 $\beta=90°$）给出 $R^{*}\approx37.0$ m $>20$ m；其渐近下界约为 $\rho\delta_{\text{rad}}\approx26.2$ m。故**两站无法直接清除**。
- **达标须「≥3 站环绕 + 逼近」**：数值上，环绕 4 站于 $r=600$ m 得 $R^{*}\approx14.6$ m $\le20$ m，环绕 6 站于 $r=500$ m 得 $R^{*}\approx10.0$ m。故**先逼近至源附近 ~600 m 再交会**是达到直清门限的关键；逼近由 `/measure` 的示向度驱动，而**全向源恒可测**，故对问题 3 恒可行。
- **兜底（与朝向无关）**：若仍 $R^{*}>r_{\text{clr}}$，则移动到 MEC 圆心并执行**螺旋 `/clear` 扫描**（步距 12 m、覆盖半径 $R^{*}+12$ m），或继续逼近至 `near`（<5 m）后直清。`/clear` **只要求距离 $\le r_{\text{clr}}$，不受定向覆盖角限制**。

**阶段 III —— 清除巡游（TSP 序）**
已定位的源构成巡游点集，按「最近邻 + 2-opt」求近似最短巡游序；每到一个源执行 `/clear`（成功 5 s）。**频道维度套利**：已判「无信号」的频道**永久降权**（不再扫描），已清除频道直接移出 $\mathcal{U}$ —— 使后续扫描的 $\tau_{\text{meas}}$ 与请求次数单调下降。

### 3.3 完备性论证（MQ-15：为何不漏源）

**命题**：设 $R\ge R_{\min}=1000$ m。若检测点集合 $\mathcal{S}$ 满足「$\bigcup_{\mathbf q\in\mathcal{S}} B(\mathbf q,R_{\min})\supseteq \overline{B(O,1800)}$」，则**区域的任一同频（全向）源都至少在某个检测点被检出**。

**证明**：源位于 $\mathbf p\in\overline{B(O,1800)}$。由覆盖条件 $\exists\mathbf q\in\mathcal{S}:\lvert\mathbf p-\mathbf q\rvert\le R_{\min}\le R(\mathbf p)$。全向源的探测与方位无关，故在该 $\mathbf q$ 处的 `/measure` 必返回 `direction` 或 `near`（题面：覆盖角内且距离 $\le R$ 即收到）⇒ 检出。∎

**⇒ 阶段 I 的 7 站位方案满足该覆盖条件，故问题 3 的「确保全部清除」在探测环节成立**（全向源探测与朝向无关）。

**V41 更正 —— 清除环节的完备性论证**：不再依赖 $d\le40$ m。对**全向**源，`/measure` 在有效接收半径内**恒返回示向度**，故可沿示向度反复逼近直至源附近；清除完备性由以下二者之一保证：① 交会得 $R^{*}\le r_{\text{clr}}$ ⇒ 在 MEC 圆心 `/clear` 必成；② 否则继续逼近，直至 `near`（<5 m）后 `/clear` 必成（`/clear` 仅要求距离 $\le r_{\text{clr}}$，与覆盖角无关）。因此问题 3 仍可写「**确保全部清除**」，但其成立依据是「**可测 ⇒ 可逼近 ⇒ 可直清**」，而非旧稿的距离-门限论证。

### 3.4 上界与守卫（MQ-16，二者不得混为一谈）

| 口径 | 上界论证 | 数值 |
| --- | --- | --- |
| **虚拟时间** $t_v$ | 阶段 I ≈2181 s + 阶段 II（每源追加 ≤2 次「检测+位移」：$16\times[\,2\times(\tau_{\text{meas}}+\tau_{\text{switch}})+2\times\tau_{\text{move}}(100\,\text{m})\,]=16\times[12+2\times20]=832$ s）+ 阶段 III 巡游 $L\le0.7124\sqrt{nA}$ 量级 $9.1$ km ≈1.82×10³ s | **≈ 4.8×10³ s，占 360000 s 的 1.3%** ⇒ 宽松 |
| **请求次数** | 阶段 I $7\times20=140$ 次 `/measure` + 阶段 II ≤64 次 + 阶段 III ≤16 次 `/clear` | **≤ 220 次** |
| **现实程序运行** $t_{\text{real}}$ | 220 次本机回环 HTTP（毫秒级）+ 程序内计算（须 O(n log n) 级，禁 Monte-Carlo 重规划） | **秒级**，但**必须有显式守卫** |

**守卫规则（B-02，交 `math-code` 强制执行）**：
1. 每次 `/enter` 后**读取** `remaining_real_duration_s`，用 `min(它, 1200)` 作为真实预算，**不得固定假定 1200**；
2. 每完成一个动作后检查 `t_real` 余量，余量 < 预估剩余循环耗时 $\times1.5$ 时，**立即降级为「就近清除 + 安全退出」**并记录日志；
3. 程序内计算量上界：单次决策 $\le 10^5$ 基本运算（禁控制回路内做全局重优化）。

### 3.5 结果 schema / 验证 / 灵敏度

| 字段 | 含义 | 单位 | 登记去向 |
| --- | --- | --- | --- |
| `n_cleared` | 被清除源个数 | 个 | `result_registry.csv` |
| `clear_ratio` | 清除比例 = 个数/总数 | — | 同上（真值来源须标注**演练测试**，Q16） |
| `t_v_total` | 定位清除总时间（虚拟） | s | 同上 |
| `t_v_avg` | 平均定位清除时间 = 总时间/个数 | s | 同上（表 1 第 3 列） |
| `t_real_program` | 程序运行时间（实测） | s | 表 1 第 4 列（Q14） |
| `case_code` | 测试案例编码 | — | 表 1 第 1 列（模拟器给出） |
| `per_channel_trace` | 各频道发现/清除时点 | — | 日志支撑材料 |

**验证**：① 与「单源解析算例」比对（源已知、两站交会，$d$ 与解析值偏差 $<1\%$）；② 与「随机布局的蒙特卡洛基准」比对（固定种子、≥30 次重复，报告 $t_v$ 分布而非单次值，MQ-07）；③ 覆盖率验证：撒 $10^5$ 点检验 7 站位邻域并集是否覆盖全盘（应 100%）。
**灵敏度（MQ-06）**：$v=5$、$R\in\{1000,1250,1500\}$、$\delta=1°$、$n\in\{10,16\}$、`no_signal` 误判率 0/5/10% 共 5 类扰动，报告 $t_v$ 的响应区间与策略排序是否翻转。

---

## 4. 问题 4 —— 全向 + 定向混合源

> 复用问题 3 的三阶段框架，**唯一结构性增量是覆盖角判别与定向源不漏源的完备性论证**。定向源的检测函数为 $b(\mathbf q;\mathbf p,D_s)=\mathbf 1[\lvert\mathbf q-\mathbf p\rvert\le R]\cdot\mathbf 1[\angle(\mathbf p\!\to\!\mathbf q)-D_s\ \text{mod}\ 360°\in[-90°,90°]]$。

### 4.1 `no_signal` 三分支判别（D4-01 · MQ-18）

`no_signal` 有且仅有三种成因（题面原文确认）：① 该频道无未清除源；② 距离超过有效接收半径 $R$；③ 该频道是定向源但当前位置不在覆盖角 $\Omega$ 内。

| 实验设计 | 观测 | 判别结论 |
| --- | --- | --- |
| 同方位缩短距离 $\lvert\mathbf p-\mathbf p'\rvert$ 后复测 | 出现 `direction`/`near` | **②超距**（并给出 $R$ 的下界估计 $\lvert\mathbf p-\mathbf p'\rvert$） |
| 换一方位（保持相近距离）复测 | 出现 `direction`/`near` | **③覆盖角**（并给出 $D_s$ 的可行区间） |
| 多个方位、多个距离均 `no_signal` | 恒为 `no_signal` | **①无源**（记为「暂定」，须**主动复访**后才可升级为结论） |

**可辨识性条件（形式化）**：设两次观测点的方向（由源看去）为 $\alpha_1,\alpha_2$。若 $\lvert\alpha_1-\alpha_2\rvert_{\text{arc}}<180°$，则存在一个覆盖角半平面 $[\![$朝 $D_s=\frac{\alpha_1+\alpha_2}{2}+180°]$\!]$ 同时排除两点 ⇒ **两次观测不足以判定 ③**。故**可辨识的必要条件是存在两次观测的方向角差严格等于 $180°$**（两点与源共线、源居中间），**实践上取尽可能接近 $180°$ 的方向差**（建议 $\ge170°$，此时残余歧义 $\le2.8\%$），并把「方向差」作为判别置信度的自变量记录。

### 4.2 ★ P0 B-01 关闭判据：局部环绕判据（LSC）

**问题重述（承 `problem_brief.md` §9.2 B-01）**：定向方向 $D_s$ 任意未知，且 $\forall \mathbf p,\exists D_s:\mathbf p\notin\Omega(D_s)$ ⇒ 单一站位集合**无法**先验保证探测。故 MQ-20 要求给出**可执行判据**或下调措辞。

**判据（Local Surrounding Criterion, LSC）**：

$$\boxed{\ \forall \mathbf p\in\overline{B(O,1800)}:\quad \mathbf p\ \in\ \operatorname{int}\Big(\operatorname{conv}\big(\mathcal S\cap B(\mathbf p,\,R_{\min})\big)\Big)\ }$$

其中 $\mathcal S$ 为**检测点集合**，$R_{\min}=1000$ m 为接收半径最坏值。

**命题（充分性）**：若 LSC 成立，则对**任意** $D_s$，源 $(\mathbf p,D_s)$ 必在某检测点被检出。

**证明**：固定 $\mathbf p$，记 $\mathcal S_{\mathbf p}=\mathcal S\cap B(\mathbf p,R_{\min})$，其凸包含 $\mathbf p$ 于内部。**反设**源在所有 $\mathbf q\in\mathcal S_{\mathbf p}$ 处均不可见。可见性要求 $\mathbf q\in\Omega(D_s)$，即 $\Omega(D_s)$ 是过 $\mathbf p$ 的**闭半平面**。故每个 $\mathbf q\in\mathcal S_{\mathbf p}$ 都落在其互补开半平面 $H^{-}$ 内 ⇒ $\mathcal S_{\mathbf p}\subseteq H^{-}$ ⇒ $\operatorname{conv}(\mathcal S_{\mathbf p})\subseteq \overline{H^{-}}$（凸集包含于闭包），而 $\mathbf p\in H^{-}$（因 $H^{-}$ 过 $\mathbf p$）⇒ 与 $\mathbf p\in\operatorname{int}\operatorname{conv}(\mathcal S_{\mathbf p})$ 矛盾（内部点不可能落在半平面的边界侧且被整个凸包「压」在开半平面内 —— 更严格地：$H^{-}$ 是开的且 $\mathbf p$ 在其边界上，$\operatorname{int}\operatorname{conv}(\mathcal S_{\mathbf p})$ 含 $\mathbf p$ 的一个邻域，该邻域必越出 $H^{-}$）。矛盾 ⇒ 至少一个 $\mathbf q$ 可见 ⇒ 检出。∎

**必要性（为何不能更弱）**：若 $\mathbf p\notin\operatorname{int}\operatorname{conv}(\mathcal S_{\mathbf p})$，由分离定理存在过 $\mathbf p$ 的闭半平面包含 $\mathcal S_{\mathbf p}$，取其反向的 $D_s$ 即得到一处**永不被探测**的源 ⇒ **在最坏情形 $R\equiv R_{\min}$ 下 LSC 是充要条件**；若允许 $R>R_{\min}$，则存在不满足 LSC 却因距离更近而被检出的点，故一般 $R$ 下 LSC 只保证「$\text{LSC}\Rightarrow$ 不漏检」（充分性）。

**与 MQ-20「双半平面复访覆盖」的关系**：LSC 是该建议的**严格一般化**。仅取两个相对点 $q_1,q_2$ 且 $\mathbf p$ 严格位于线段内部时，$\operatorname{conv}\{q_1,q_2\}$ 是一维线段，其内部为线段开段 —— 对**连续**的 $\mathbf p$ 只能覆盖零测集。故**必须用至少 3 个检测点构成含 $\mathbf p$ 的二维邻域**，这正是「复访」要在**方位维度上环绕**而非「对两点」的原因。

**可执行设计（两同心环方案，供 S4 数值校验）**：

| 环 | 半径 | 站位数 | 作用 |
| --- | --- | --- | --- |
| 内环 | $r_{\text{in}}\approx700$ m | 6（30° 交错） | 覆盖近心区 $\mathbf p$（$\lvert\mathbf p\rvert$ 小） |
| 外环 | $r_{\text{out}}\approx1900$ m | 6（与内环交错 30°） | 覆盖近边区 $\mathbf p$（$\lvert\mathbf p\rvert\approx1800$），须落在区域**外**才能「环绕」边缘点 |

**S4 必做的数值校验（关闭 B-01 的硬条件）**：在 $\overline{B(O,1800)}$ 上取 $\ge 2\times10^4$ 个网格点（极坐标 $\Delta r=10$ m、$\Delta\theta=3°$，共 $180\times120+1=21601$ 点），对每点检查 LSC（即检查 $\operatorname{conv}(\mathcal S\cap B(\mathbf p,1000))$ 是否含 $\mathbf p$ 于内部 —— 用凸包 + 点在内判定，或等价地用「无过 $\mathbf p$ 的分离半平面」判定）；**报告未通过点的比例与分布**，并据此微调 $r_{\text{in}},r_{\text{out}}$、站位数与交错角。**若无法做到 0 未通过点，则按 MQ-10 下调措辞**：正文改写为「对 $99.\!x\%$ 的目标区域位置与任意朝向可保证探测」，并在 D4-03/D4-04 如实报告实测清除比例。

**代价（虚拟时间）**：两环周长 $2\pi(700+1900)\approx16.3$ km $=3267$ s；12 站位扫描 $12\times119=1428$ s ⇒ **阶段 I' ≈ 4.7×10³ s**，仍仅占 360000 s 的 1.3%。**代价增量（相对问题 3）≈ +2.5×10³ s，是问题 4 为「不漏源」付出的可量化代价。**

**S4 数值结论（否决两环、采纳三环）**：上述两同心环 12 站位方案在 $\Delta r=10$ m、$\Delta\theta=3°$ 细网格（21601 点）上**未通过** LSC —— 未通过 11625 点（53.82%），根因是外环处 $\operatorname{conv}(\mathcal S\cap B(\mathbf p,1000))$ 退化为近似一维（环上点近共线），$\mathbf p$ 落入凸包边界而非内部。S4 改用**三环 46 站位**（细网格 **0 未通过**）：内/中/外环取 $r\approx600/1200/1900$ m 并角向交错，使每个 $\mathbf p$ 的 $R_{\min}$ 邻域内至少含 3 个非共线站位。据此 §6.3 的「下调措辞」约束解除，问题 4 可写「**确保不漏源**」。证据见 `code/src/q4_search.py`、`code/src/lsc.py` 及注册表 V65/V66。

### 4.3 主动感知策略（与 LSC 互补，用于省时间的启发式路径）

LSC 给出**最坏情形保证**，但很贵。实践策略应采用 **「LSC 保证 + 观测驱动的提前剪枝」** 双层结构：

1. 按问题 3 的 7 站位方案先做一次全域扫描（≈2181 s）—— 已能检出**所有落在覆盖角内**的源；
2. 对「已扫描但 `no_signal`」的频道，**不做「无源」结论**，而把该频道的观测序列作为对 $D_s$ 的约束；对可疑频道按 §4.1 做**方位差 ≥170° 的复访**；
3. 仅当复访仍全部 `no_signal`，才升级为「暂定无源」；
4. **若演练测试真值（Q16）显示定向源占比高**，则对剩余可疑频道启动**外环复访**（LSC 补全），否则可提前退出。
5. 判据 $\to$ 退出条件：令 $\mathcal U$ 为未清除且非「暂定无源」的频道集合。当 $\mathcal U=\varnothing$ 或 $t_v$ 触及上界时退出；**退出前须记录「未消除的怀疑集合」**，不得静默遗漏。

### 4.4 结果 schema / 验证（D4-02 / D4-03）

沿用 §3.5 的字段，追加：`n_signal_true`（演练显示的真值总数，**标注来源 = 演练测试**，Q16）、`n_false_negative`（`no_signal` 但实测有源的频道数）、`ls_check_pass_rate`（LSC 数值校验通过率）、`revisit_count`（复访次数）。**验证**：① 与「已知布局 + 已知 $D_s$ 的构造算例」比对三分支判别的正确率（须 100%）；② 随机 $D_s$ 下的漏检率蒙特卡洛（固定种子 ≥100 次）；③ LSC 网格校验报告（见 §4.2）。

---

## 5. 全局：分问依赖与交接

### 5.1 依赖（承 `problem_brief.md` §7）

```
问题1 (D = ∩楔形, d, R*=d/2 判据)          ← 地基：输出「定位区域 + 直径 + 覆盖判据」
   ├── 问题2 (第二点 B, J_diam/J_area, C_ε)  ← 消费 d 作为度量
   └── 问题3 (三段式: 覆盖探测 → 交会定位 → 清除巡游)
          └── 问题4 (= 问题3 + 覆盖角三分支 + LSC 不漏源判据)
```

- **复用件**：`q1_diameter`（半平面交 + 旋转卡壳 + Welzl）被问题 2/3/4 反复调用，须实现为**纯函数库**。
- **唯一增量件**：问题 4 的 `LSC` 校验器与 `no_signal` 三分支判别器。

### 5.2 交 `math-code` 的实现清单（S4 入口）

| 优先级 | 模块 | 对应本文件 | 硬约束 |
| --- | --- | --- | --- |
| P0 | `q1_diameter.py`：半平面交 + 旋转卡壳 + Welzl | §1.2–1.3 | 退化分支全覆盖（空交/无界/平行） |
| P0 | 现实时间守卫 | §3.4 | 读 `remaining_real_duration_s`，禁假定 1200 |
| P0 | `q3_search.py`：三段式主循环 | §3.2–3.4 | 移动必须挂载于 `/measure`/`/clear`；`c_m` 与 `c_t` 分离变量（Q13） |
| P0 | `q4_search.py`：三分支判别 + LSC 校验 | §4.1–4.2 | 不得把 `no_signal` 等价于「无源」 |
| P1 | `q2_second_point.py`：$B$ 扫描 + $\mathcal{C}_\varepsilon$ 等值线输出 | §2.3–2.4 | 主辅度量**双报告** |

### 5.3 假设清单

完整假设见 **`artifacts/handoff/assumptions.md`（A01–A22）**，其中**必须写进论文「模型假设」章的 6 条**：A03（时间口径 Q14）、A05（源距离区间）、A08（$\delta$ 有界且单点不可平均）、A13（$R_{\min}=1000$ 最坏设计）、A16（LSC 为最坏情形保证、实战用启发式）、A19（演练真值仅演练用）。

---

## 6. 边界声明与本轮未完成项

### 6.1 已完成

- 问题 1：定位区域定义、直径算法（$O(n\log n)$）、覆盖性充要条件与反例（MQ-11/MQ-12 ✅）。
- 问题 2：效果度量（主直径/辅面积、最坏情形聚合）、三种候选策略、$\mathcal{C}_\varepsilon$ 的可计算口径与灵敏度方案（MQ-13/MQ-14 ✅）。
- 问题 3：代价模型逐项拆解、三段式策略、完备性命题与证明（7 站位，$\rho^{*}=1122.9$ m）、虚拟时间/请求次数双上界、现实守卫规则（MQ-15/16/17 ✅）。
- 问题 4：三分支判别与可辨识性条件（MQ-18/19 ✅）；**P0 B-01 给出充要判据 LSC + 证明 + 可执行设计与校验方案（MQ-20 ✅ 判据层面）**。

### 6.2 本轮**未**完成（不得在正文中当作已定论）

| 项 | 原因 | 归属 |
| --- | --- | --- |
| LSC 的**数值校验通过率** | 需程序执行，S3 为纸面建模 | `math-code`（S4），**B-01 的实际关闭点** |
| $\rho$ 最坏情形单峰性、$B$ 的二维扫描 | 同上 | S4 |
| $\varepsilon_0$ 的标定值 | 依赖实测 $J$ 分布 | S4（`candidateOnly`） |
| 任何**具体数值结果**（$t_v$、清除比例、$R$ 估计） | `rl4`：无 `run_record`/`result_registry` 的数字不得进正文 | S4–S5 |
| 7 站位/两环的**实测巡游时间** | 需模拟器演练 | S4（演练测试） |

### 6.3 措辞约束（MQ-10 · `rl4` · `rl12`）

- 问题 3 可写「**确保**全部清除」（§3.3 已有覆盖证明）；问题 4 在 **LSC 校验通过率 = 100% 之前**，正文**只能**写「在 LSC 判据成立的区域上确保探测，实测清除比例见 D4-03」，**不得**直接写「确保全部清除」。
- 本文件全部数值（2181 s、4.7×10³ s、$\rho^{*}=1122.9$ m、$d_{\text{gate}}=40$ m）均为**建模推论值**，须由 S4 复算落 `run_record` 后方可进正文。

-

---

## 7. S4 数值回写

下表 5 项（S3 初审 P1）已在 S4 用**可复现数值**就地闭合；证据由 `code/pipeline.py` 落入 `run_record.csv` / `numerical_diagnostics.csv` / `result_registry.csv`，并在 `math_verification.csv` 的 V54–V75 留痕（V08/V09/V10/V16/V41 已原地更新为已闭合，V65 已重述为「基线设计被正确否决」）。

| 发现 | 位置 | S4 闭合方式 | 证据（脚本 / 注册表） |
| --- | --- | --- | --- |
| V08 解析近似适用范围 | §2.4 | 显式限定 $\beta\to90°$；给出 $\beta=90/45/33.7°$ 的反例 | `R02_q2_second_point`；V59 |
| V09 门限判据推导 | §3.2 | 弃用 $d\le2r_{\text{clr}}$，改用 $R^{*}\le r_{\text{clr}}$（精确）/ $d\le\sqrt3 r_{\text{clr}}$（充分） | `R03_q3_search::gate_criterion_report`；V73/V74 |
| V10 两站无法达标 | §3.2 | $\rho=1500$ 两站 $R^{*}\approx37.0$ m；4 站环绕 $r=600$ ⇒ $R^{*}\approx14.6$ m；补「逼近」环节 | 同上；V74 |
| V16 阶段 II 时间界量纲 | §3.4 | 重写为 $16\times[2(\tau_m+\tau_s)+2\tau_{\text{move}}(100\,\text{m})]=832$ s | `R03_q3_search` t_v 审计 |
| V41 问题3措辞 | §3.3 | 改为「可测 ⇒ 可逼近 ⇒ 可直清」，不再依赖 $d\le40$ | `R03_q3_search` 演练 `clear_ratio=1.0`；V75 |

> 其余 S3 已声明的持续项（§6.2 的 $\rho$ 单峰性、$\varepsilon_0$ 标定、具体数值）均已由 S4 落 `run_record`；LSC 判据的数值通过率已在 `R04_q4_search` 落记录（基线两环不满足、推荐三环 46 站位 100% 通过），据此 §6.3 的措辞约束可解除。

---

*本文件由 `math-model`（S3）生成；全部命题均给出证明或反例，全部数值均标注「须 S4 复算」。本文件未修改 hub 锁定的 `hub_state.json` 之外任何范围的裁定值，8 项裁定（Q2–Q5、Q7、Q14–Q16）已逐条消费。§7 为 S4 数值回写。*
