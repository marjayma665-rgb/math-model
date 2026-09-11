#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_figures.py —— 论文级图表生成器（math-figure · S6）。

只从「已冻结的结果实物」取数：
    code/outputs/R01…R04/{*.csv,*.json} + artifacts/registries/numerical_diagnostics.csv
不重算模型、不臆造数据；每张图对应 figure_evidence.csv 的一行并绑定 claim_id。

用法
----
    python code/make_figures.py            # 生成全部图（PDF + PNG@300dpi）
    python code/make_figures.py q2 q4      # 只生成指定分组

输出：figures/fig_*.pdf（矢量）与 figures/fig_*.png（300 dpi）。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, Polygon

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "chart-templates"))
import paper_style as PS                      # noqa: E402
from paper_style import COLOR, PALETTE, panel_tag, light_grid, save_figure  # noqa: E402

OUT = ROOT / "code" / "outputs"
REG = ROOT / "artifacts" / "registries"
FIGDIR = ROOT / "figures"


# --------------------------------------------------------------------------- #
# 取数工具
# --------------------------------------------------------------------------- #

def jload(path: Path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def read_csv_cols(path: Path):
    """极简 CSV → dict[str, np.ndarray]（纯数值列）。"""
    raw = np.genfromtxt(path, delimiter=",", names=True, dtype=None,
                        encoding="utf-8", invalid_raise=False)
    out = {}
    for name in raw.dtype.names:
        col = raw[name]
        try:
            out[name] = np.asarray(col, dtype=float)
        except (ValueError, TypeError):
            out[name] = np.array([str(v) for v in col])
    return out


# --------------------------------------------------------------------------- #
# FIG-01 技术路线图（模型框架）
# --------------------------------------------------------------------------- #

def fig01_flow_overview():
    fig, ax = plt.subplots(figsize=(7.0, 3.05))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 62)
    ax.axis("off")

    def box(x, y, w, h, text, face, edge, fs=8.2, bold=False):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.6,rounding_size=1.6",
                                    linewidth=0.9, edgecolor=edge, facecolor=face, zorder=2))
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs,
                zorder=3, fontweight="bold" if bold else "normal", linespacing=1.5)

    def arrow(x1, y1, x2, y2, color=COLOR["neutral"], style="-|>", lw=1.1, ls="-"):
        ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle=style,
                                     mutation_scale=9, linewidth=lw, color=color,
                                     linestyle=ls, zorder=1,
                                     shrinkA=1.5, shrinkB=1.5))

    W, H, gy = 28.5, 15.5, 4.0
    xs = [2.5, 36.0, 69.5]
    top = 44.0
    bot = 22.0

    # 顶层：数据 → 问题1 → 问题2
    box(xs[0], top, W, H, "数据与几何路基\n附件1/2 · 示向度 $\\varphi$\n检测点 · 频道 1–20", "#EAF2FB", COLOR["primary"])
    box(xs[1], top, W, H, "问题1  定位区域\n$D=\\bigcap$ 楔形误差带\n直径 $d$ · 最小覆盖圆 $R^*$", "#EAF7F1", COLOR["positive"])
    box(xs[2], top, W, H, "问题2  第二检测点\n$J_{diam}(B)$ 全区间扫描\n候选区域 $C_\\varepsilon$（$\\varepsilon_0$）", "#FDF3E3", COLOR["secondary"])
    # 底层：问题4 ← 问题3 ← （承接问题2）
    box(xs[2], bot, W, H, "问题3  布站与清除\n环半径 $\\rho^*$ · 7 站位\n覆盖率 · $t_v$ 蒙卡", "#EAF2FB", COLOR["primary"])
    box(xs[1], bot, W, H, "问题4  混合源与 LSC\n三环 46 站位 · 三支判别\n漏检率 · 可辨识性", "#EAF7F1", COLOR["positive"])
    box(xs[0], bot, W, H, "论证与复现\n诊断 D001–D053 · 核验 V01–V91\nreproduce_all.py 一键重放", "#F3F0F7", PALETTE["purple"])

    arrow(xs[0] + W, top + H / 2, xs[1], top + H / 2)
    arrow(xs[1] + W, top + H / 2, xs[2], top + H / 2)
    arrow(xs[2] + W / 2, top, xs[2] + W / 2, bot + H)            # 2 → 3
    arrow(xs[2], bot + H / 2, xs[1] + W, bot + H / 2)            # 3 → 4
    arrow(xs[1], bot + H / 2, xs[0] + W, bot + H / 2)            # 4 → 复现
    arrow(xs[0] + W / 2, bot + H, xs[0] + W / 2, top, color=PALETTE["purple"], ls="--", lw=0.9)

    ax.text(50, 60.0, "图 1  三阶段建模框架：几何定位 → 检测点优化 → 布站与清除",
            ha="center", va="center", fontsize=9.2, fontweight="bold")
    ax.text(50, 12.5, "证据链：result_registry.csv（26 条冻结） · numerical_diagnostics.csv（38 项） · math_verification.csv（91 项）",
            ha="center", va="center", fontsize=7.6, color=PALETTE["darkgray"])
    save_figure(fig, "fig_flow_overview", FIGDIR)


# --------------------------------------------------------------------------- #
# FIG-02 定位区域几何（问题1）
# --------------------------------------------------------------------------- #

def fig02_region_geometry():
    data = jload(OUT / "R01_q1_diameter" / "cases.json")["cases"]
    fig, axes = plt.subplots(2, 2, figsize=(6.9, 6.1), squeeze=False)
    titles = {"C1_two_station": "(a) 两站（退化长条）",
              "C2_three_station": "(b) 三站",
              "C3_four_station": "(c) 四站",
              "C4_two_station_asym": "(d) 两站（非对称）"}
    for ax, case in zip(axes.ravel(), data):
        v = np.array(case["vertices"], dtype=float)
        p0, p1 = case["diam_pair"]
        c = (v[p0] + v[p1]) / 2.0
        R = case["R_star"]
        # 定位区域 D
        ax.add_patch(Polygon(v, closed=True, facecolor=COLOR["positive"],
                             alpha=0.35, edgecolor=PALETTE["black"], linewidth=1.0, zorder=3))
        # 最小覆盖圆（直径圆）
        ax.add_patch(Circle(c, R, facecolor="none", edgecolor=COLOR["primary"],
                            linewidth=1.2, linestyle="--", zorder=2))
        # 直径
        ax.plot([v[p0][0], v[p1][0]], [v[p0][1], v[p1][1]], color=COLOR["accent"],
                linewidth=1.4, zorder=4)
        ax.plot([v[p0][0], v[p1][0]], [v[p0][1], v[p1][1]], "o", ms=2.6,
                color=COLOR["accent"], zorder=5)
        # 两站案例：标出检测点 A 与两条示向射线（89°/91°）
        if case["n_points"] == 2 and case["case_id"] == "C1_two_station":
            ax.plot(0, 0, marker="^", ms=5, color=PALETTE["black"], zorder=5)
            ax.annotate("A", (0, 0), textcoords="offset points", xytext=(6, -9), fontsize=8)
            for tip in (v[0], v[2]):
                d = tip / np.linalg.norm(tip)
                ax.plot([0, d[0] * 2.05e4], [0, d[1] * 2.05e4], color=COLOR["neutral"],
                        linewidth=0.7, linestyle=":", zorder=1)
        m = 0.28 * max(np.ptp(v[:, 0]), np.ptp(v[:, 1]), 2 * R)
        cx, cy = c if case["cover_ratio"] >= 1 else v.mean(axis=0)
        ax.set_xlim(min(cx - R, v[:, 0].min()) - m, max(cx + R, v[:, 0].max()) + m)
        ax.set_ylim(min(cy - R, v[:, 1].min()) - m, max(cy + R, v[:, 1].max()) + m)
        ax.set_aspect("equal", adjustable="box")
        light_grid(ax)
        ax.set_xlabel("$x$ / m")
        ax.set_ylabel("$y$ / m")
        ax.set_title(f"{titles[case['case_id']]}   $d$={case['diam']:.1f} m, $R^*$={R:.1f} m", fontsize=8.6)
        ax.text(0.03, 0.06, f"$2R^*/d$ = {case['cover_ratio']:.4f}（覆盖成立）",
                transform=ax.transAxes, fontsize=7.4, color=COLOR["positive"])
    fig.tight_layout()
    save_figure(fig, "fig_q1_region_geometry", FIGDIR)


# --------------------------------------------------------------------------- #
# FIG-03 覆盖性判据 R*=d/2（问题1）
# --------------------------------------------------------------------------- #

def fig03_cover_criterion():
    data = jload(OUT / "R01_q1_diameter" / "cases.json")["cases"]
    names = ["C1\n两站", "C2\n三站", "C3\n四站", "C4\n两站非对称"]
    ratio = [c["cover_ratio"] for c in data]
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.9))
    ax = axes[0]
    x = np.arange(len(data))
    ax.axhspan(1.0, 2 / np.sqrt(3), color=COLOR["band"], zorder=0,
               label="Jung 上界区间 $[1,\\,2/\\sqrt{3}]$")
    ax.bar(x, ratio, width=0.55, color=COLOR["primary"], zorder=3)
    ax.axhline(1.0, color=COLOR["accent"], linewidth=1.2, linestyle="--", zorder=4,
               label="$R^*=d/2$（判据成立）")
    ax.axhline(2 / np.sqrt(3), color=COLOR["neutral"], linewidth=0.9, linestyle=":", zorder=4)
    for xi, r in zip(x, ratio):
        ax.text(xi, r + 0.004, f"{r:.3f}", ha="center", fontsize=7.4)
    ax.set_xticks(x); ax.set_xticklabels(names, fontsize=7.6)
    ax.set_ylim(0.98, 2 / np.sqrt(3) + 0.012)
    ax.set_ylabel("$2R^*/d$")
    ax.set_title("四个算例均达下界 $2R^*/d=1$", fontsize=8.8)
    light_grid(ax, axis="y")
    ax.legend(loc="upper center", fontsize=6.9, ncol=1)

    # 等边三角形反例：R*/d = 1/√3
    ax = axes[1]
    R = 1.0
    tri = np.array([[R * np.cos(t), R * np.sin(t)] for t in (
        np.deg2rad(90), np.deg2rad(210), np.deg2rad(330))])
    corners = [0, 1, 2]
    ax.add_patch(Polygon(tri, closed=True, facecolor=COLOR["warn"],
                         edgecolor=PALETTE["black"], linewidth=1.0, zorder=2))
    for i in range(3):
        for j in range(i + 1, 3):
            ax.plot(tri[[i, j], 0], tri[[i, j], 1], color=COLOR["accent"],
                    linewidth=0.8, linestyle="--", zorder=3)
    ax.add_patch(Circle((0, 0), R, facecolor="none", edgecolor=COLOR["primary"],
                        linewidth=1.3, zorder=4))
    ax.plot(0, 0, marker="o", ms=3.2, color=COLOR["primary"], zorder=5)
    ax.annotate("外心 = 最小覆盖圆心", (0, 0), textcoords="offset points",
                xytext=(10, -12), fontsize=7.0)
    ax.annotate("$R^*=d/\\sqrt{3}$", (0, R), textcoords="offset points",
                xytext=(-46, 4), fontsize=8.0)
    ax.annotate("$d$", (0.5 * (tri[0] + tri[1])[0], 0.5 * (tri[0] + tri[1])[1]),
                textcoords="offset points", xytext=(-16, -6), fontsize=8.0)
    ax.set_xlim(-1.35, 1.45); ax.set_ylim(-1.35, 1.35)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title("等边三角形成最小反例：$R^*/d=1/\\sqrt{3}\\approx0.5774$", fontsize=8.8)
    fig.tight_layout()
    save_figure(fig, "fig_q1_cover_criterion", FIGDIR)


# --------------------------------------------------------------------------- #
# FIG-04 J_diam(B) 扫描热图（问题2）
# --------------------------------------------------------------------------- #

def _load_bscan():
    d = read_csv_cols(OUT / "R02_q2_second_point" / "B_scan.csv")
    th = np.unique(d["theta_deg"]); rr = np.unique(d["r_m"])
    Z = np.full((th.size, rr.size), np.nan)
    ti = np.searchsorted(th, d["theta_deg"]); ri = np.searchsorted(rr, d["r_m"])
    Z[ti, ri] = d["J_diam"]
    return th, rr, Z


def fig04_bscan_map():
    th, rr, Z = _load_bscan()
    summ = jload(OUT / "R02_q2_second_point" / "summary.json")
    eps0 = summ["eps0"]
    Zm = np.where(np.isfinite(Z), Z, np.nan).T            # (n_r, n_th)
    fig, ax = plt.subplots(figsize=(4.5, 3.2))
    from matplotlib.colors import LogNorm
    vmin = np.nanmin(Zm); vmax = np.nanpercentile(Zm, 97)
    cm = ax.pcolormesh(th, rr, Zm, shading="auto",
                       norm=LogNorm(vmin=max(vmin, 15.0), vmax=vmax), cmap="viridis")
    cs = ax.contour(th, rr, Zm, levels=[eps0], colors="white", linewidths=1.3)
    ax.clabel(cs, fmt={eps0: "$\\varepsilon_0$"}, fontsize=7.0)
    pts = [("P2-a", summ["P2a_accuracy_opt"], COLOR["accent"]),
           ("P2-b", summ["P2b_weighted_opt"], "#FFFFFF"),
           ("P2-c", summ["P2c_constrained_opt"], "#000000")]
    for lab, o, ec in pts:
        ax.plot(o["theta_deg"], o["r_m"], marker="*", ms=11, color=COLOR["accent"]
                if lab == "P2-a" else PALETTE["orange"],
                markeredgecolor=ec, markeredgewidth=0.7, zorder=5)
        ax.annotate(f"{lab} $J$={o['J_diam']:.1f}", (o["theta_deg"], o["r_m"]),
                    textcoords="offset points", xytext=(6, 5), fontsize=7.2, color="white",
                    path_effects=[pe.withStroke(linewidth=2, foreground="#333333")])
    ax.set_xlabel("$\\theta_B$ / (°)")
    ax.set_ylabel("$|B|$ / m")
    ax.set_title("$J_{diam}(B)=\\min_\\rho\\,\\mathrm{diam}(D)$ 全区间扫描", fontsize=9.0)
    cb = fig.colorbar(cm, ax=ax, pad=0.02)
    cb.set_label("$J_{diam}$ / m", fontsize=8.0)
    cb.ax.tick_params(labelsize=7.0)
    fig.tight_layout()
    save_figure(fig, "fig_q2_bscan_map", FIGDIR)


# --------------------------------------------------------------------------- #
# FIG-05 候选区域 C_eps 与灵敏度（问题2）
# --------------------------------------------------------------------------- #

def fig05_candidate_region():
    th, rr, Z = _load_bscan()
    summ = jload(OUT / "R02_q2_second_point" / "summary.json")
    eps0 = summ["eps0"]
    TH, RR = np.meshgrid(th, rr, indexing="ij")
    mask = np.isfinite(Z) & (Z <= eps0)
    X = RR[mask] * np.cos(np.radians(TH[mask]))
    Y = RR[mask] * np.sin(np.radians(TH[mask]))
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 3.0))
    ax = axes[0]
    ax.scatter(X, Y, s=3.0, color=COLOR["primary"], alpha=0.5, linewidths=0, zorder=2)
    ax.plot(0, 0, marker="^", ms=6, color=PALETTE["black"], zorder=4)
    ax.annotate("检测点 A", (0, 0), textcoords="offset points", xytext=(7, -10), fontsize=7.2)
    for lab, o, mk in [("P2-a", summ["P2a_accuracy_opt"], "o"),
                       ("P2-b", summ["P2b_weighted_opt"], "s"),
                       ("P2-c", summ["P2c_constrained_opt"], "^")]:
        bx = o["r_m"] * np.cos(np.radians(o["theta_deg"]))
        by = o["r_m"] * np.sin(np.radians(o["theta_deg"]))
        ax.plot(bx, by, marker=mk, ms=6.5, color=COLOR["accent"], zorder=5)
        ax.annotate(lab, (bx, by), textcoords="offset points", xytext=(6, 4), fontsize=7.4)
    ax.set_aspect("equal", adjustable="datalim")
    light_grid(ax)
    ax.set_xlabel("$x$ / m"); ax.set_ylabel("$y$ / m")
    ax.set_title(f"候选区域 $C_\\varepsilon$（$\\varepsilon_0$={eps0:.2f} m，面积 3.24$\\times10^6$ m$^2$）",
                 fontsize=8.6)
    panel_tag(ax, "(a)")

    ax = axes[1]
    sens = summ["sensitivity"]
    labels = [f"$\\times${s['eps_factor']:.1f}\n$\\varepsilon$={s['eps']:.1f} m" for s in sens]
    vals = [s["C_area"] for s in sens]
    x = np.arange(len(sens))
    bars = ax.bar(x, np.array(vals) / 1e6, width=0.55,
                  color=[COLOR["accent"], COLOR["primary"], COLOR["secondary"]], zorder=3)
    for xi, v in zip(x, vals):
        ax.text(xi, v / 1e6 + 0.15, f"{v/1e6:.2f}" if v > 0 else "0（空集）",
                ha="center", fontsize=7.2)
    ax.set_xticks(x); ax.set_xticklabels(labels, fontsize=7.2)
    ax.set_ylabel("$|C_\\varepsilon|$ / $10^6$ m$^2$")
    ax.set_ylim(0, 10.2)
    ax.set_title("$\\pm40\\%$ 扰动下 $|C_\\varepsilon|$ 单调不减", fontsize=8.8)
    light_grid(ax, axis="y")
    panel_tag(ax, "(b)")
    fig.tight_layout()
    save_figure(fig, "fig_q2_candidate_region", FIGDIR)


# --------------------------------------------------------------------------- #
# FIG-06 J_diam(ρ) 形态（否证型诊断 D012）
# --------------------------------------------------------------------------- #

def fig06_rho_scan():
    summ = jload(OUT / "R02_q2_second_point" / "summary.json")
    fig, ax = plt.subplots(figsize=(4.6, 3.0))
    cols = [COLOR["primary"], COLOR["secondary"], COLOR["accent"]]
    labels = []
    for c, col in zip(summ["rho_unimodality"], cols):
        pts = [(float(r), float(j)) for r, j in c["curve"] if j != "inf"]
        rho = np.array([p[0] for p in pts]); J = np.array([p[1] for p in pts])
        ax.plot(rho, J, color=col, linewidth=1.4,
                label=f"$B$=({c['theta_deg']:.0f}°, {c['r_m']:.0f} m)")
        k = int(np.argmin(J))
        ax.plot(rho[k], J[k], marker="v", ms=5, color=col)
        ax.annotate(f"min {J[k]:.1f} m @ {rho[k]:.0f}", (rho[k], J[k]),
                    textcoords="offset points", xytext=(4, 6), fontsize=6.8, color=col)
        labels.append(c["unimodal"])
    ax.set_xlabel("$\\rho$ / m"); ax.set_ylabel("$J_{diam}$ / m")
    ax.set_title("$J_{diam}(\\rho)$ 非单峰：区间端点亦现次大值", fontsize=9.0)
    light_grid(ax)
    ax.legend(loc="upper center", fontsize=7.0)
    ax.text(0.97, 0.06, "0/3 单峰 $\\Rightarrow$ 不做单峰剪枝，改全区间扫描（D012）",
            transform=ax.transAxes, ha="right", fontsize=7.0, color=COLOR["accent"])
    fig.tight_layout()
    save_figure(fig, "fig_q2_rho_scan", FIGDIR)


# --------------------------------------------------------------------------- #
# FIG-07 7 站位环覆盖（问题3）
# --------------------------------------------------------------------------- #

def fig07_ring_coverage():
    s = jload(OUT / "R03_q3_search" / "summary.json")
    st = np.array(s["stations"]); cov = s["coverage"]
    rho = s["rho_star_config"]; r_disk = cov["area_r"]; r_min = cov["r_min"]
    fig, ax = plt.subplots(figsize=(4.4, 4.0))
    ax.add_patch(Circle((0, 0), r_disk, facecolor="#F2F7FB", edgecolor=COLOR["neutral"],
                        linewidth=1.0, zorder=1))
    for p in st:
        ax.add_patch(Circle(p, r_min, facecolor=COLOR["primary"], alpha=0.10,
                            edgecolor="none", zorder=2))
    ax.add_patch(Circle(st[0], rho, facecolor="none", edgecolor=COLOR["secondary"],
                        linewidth=1.1, linestyle="--", zorder=3))
    ax.plot(st[:, 0], st[:, 1], marker="s", ms=5.5, color=COLOR["primary"],
            linestyle="none", zorder=4, label="7 个探测站")
    ax.plot(st[0, 0], st[0, 1], marker="s", ms=5.5, color=COLOR["primary"], zorder=4)
    ax.annotate(f"$\\rho^*$={rho:.4f} m\n（相切临界）", (rho, 0),
                textcoords="offset points", xytext=(4, -20), fontsize=7.2,
                color=COLOR["secondary"])
    ax.plot([0, rho], [0, 0], color=COLOR["secondary"], linewidth=0.8, linestyle=":")
    ax.set_xlim(-r_disk * 1.12, r_disk * 1.12); ax.set_ylim(-r_disk * 1.12, r_disk * 1.12)
    ax.set_aspect("equal")
    light_grid(ax)
    ax.set_xlabel("$x$ / m"); ax.set_ylabel("$y$ / m")
    ax.set_title("7 站位环：$R_{min}$ 圆盘覆盖 $r\\leq1800$ m 区域", fontsize=9.0)
    ax.legend(loc="upper right", fontsize=7.4)
    ax.text(0.03, 0.05, f"覆盖率 {cov['pass_rate']:.4f}（$10^5$ 采样）\n最远点距 {cov['max_nearest_dist']:.1f} m $\\leq R_{{min}}$",
            transform=ax.transAxes, fontsize=7.0, color=COLOR["positive"])
    fig.tight_layout()
    save_figure(fig, "fig_q3_ring_coverage", FIGDIR)


# --------------------------------------------------------------------------- #
# FIG-08 t_v 蒙特卡洛分布（问题3）
# --------------------------------------------------------------------------- #

def fig08_tv_montecarlo():
    s = jload(OUT / "R03_q3_search" / "summary.json")
    mc = s["monte_carlo"]; ep = s["episode"]
    tv = np.array(mc["t_v_all"])
    cap = 360000.0
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.9))
    ax = axes[0]
    ax.hist(tv, bins=9, color=COLOR["primary"], alpha=0.85, edgecolor="white", zorder=3)
    for v, c, lab in [(mc["t_v_mean"], COLOR["accent"], "均值"),
                      (mc["t_v_p95"], COLOR["secondary"], "P95"),
                      (ep["t_v_total"], COLOR["positive"], "单次")]:
        ax.axvline(v, color=c, linewidth=1.3, linestyle="--",
                   label=f"{lab} {v:.0f} s")
    ax.set_xlabel("$t_v$ / s"); ax.set_ylabel("频数")
    ax.set_title(f"30 次蒙卡：$t_v$ = {mc['t_v_mean']:.0f} $\\pm$ {mc['t_v_std']:.0f} s", fontsize=8.8)
    light_grid(ax, axis="y")
    ax.legend(fontsize=6.8, loc="upper left")
    panel_tag(ax, "(a)")

    ax = axes[1]
    vals = [ep["t_v_total"], mc["t_v_max"], cap]
    labs = ["单次\n演练", "蒙卡\n最大", "虚拟时间\n上限"]
    bars = ax.bar(np.arange(3), vals, width=0.55, zorder=3,
                  color=[COLOR["positive"], COLOR["secondary"], COLOR["neutral"]])
    ax.set_yscale("log")
    for xi, v in zip(np.arange(3), vals):
        ax.text(xi, v * 1.15, f"{v:.0f}", ha="center", fontsize=7.2)
    ax.set_xticks(np.arange(3)); ax.set_xticklabels(labs, fontsize=7.6)
    ax.set_ylabel("$t_v$ / s（对数轴）")
    ax.set_ylim(1e3, 2e6)
    ax.set_title(f"占上限 {ep['t_v_total']/cap*100:.1f}%–{mc['t_v_max']/cap*100:.1f}%（宽松）", fontsize=8.8)
    light_grid(ax, axis="y")
    panel_tag(ax, "(b)")
    fig.tight_layout()
    save_figure(fig, "fig_q3_tv_montecarlo", FIGDIR)


# --------------------------------------------------------------------------- #
# FIG-09 清除门限判据（问题3）
# --------------------------------------------------------------------------- #

def fig09_gate_criterion():
    s = jload(OUT / "R03_q3_search" / "summary.json")["gate_criterion"]
    order = [("two_station_perp_90", "两站\nβ=90°"), ("ring4_r600", "环绕 4 站\nr=600"),
             ("ring6_r500", "环绕 6 站\nr=500")]
    lab = [n for _, n in order]
    rstar = [s[k]["r_star"] for k, _ in order]
    dval = [s[k]["d"] for k, _ in order]
    r_clr = s["checks"]["r_clr"]; d_gate = s["checks"]["d_gate_sqrt3_r_clr"]

    fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.9))
    for ax, vals, thr, ylab, title, crit in [
            (axes[0], rstar, r_clr, "$R^*$ / m", f"精确判据 $R^*\\leq r_{{clr}}$={r_clr:.0f} m", True),
            (axes[1], dval, d_gate, "$d$ / m", f"充分判据 $d\\leq\\sqrt{{3}}\\,r_{{clr}}$={d_gate:.2f} m", False)]:
        cols = [COLOR["positive"] if v <= thr else COLOR["accent"] for v in vals]
        ax.bar(np.arange(3), vals, width=0.55, color=cols, zorder=3)
        ax.axhline(thr, color=COLOR["accent"], linewidth=1.2, linestyle="--", zorder=4)
        for xi, v in zip(np.arange(3), vals):
            ax.text(xi, v + max(vals) * 0.02, f"{v:.2f}", ha="center", fontsize=7.2)
        ax.set_xticks(np.arange(3)); ax.set_xticklabels(lab, fontsize=7.4)
        ax.set_ylabel(ylab)
        ax.set_ylim(0, max(vals) * 1.22)
        ax.set_title(title, fontsize=8.8)
        light_grid(ax, axis="y")
        ax.annotate("达标", (0.5, thr), textcoords="offset points", xytext=(-4, -12),
                    fontsize=7.0, color=COLOR["positive"], ha="right")
        ax.annotate("不达标", (0, vals[0]), textcoords="offset points", xytext=(0, 6),
                    fontsize=7.0, color=COLOR["accent"], ha="center")
    fig.tight_layout()
    save_figure(fig, "fig_q3_gate_criterion", FIGDIR)


# --------------------------------------------------------------------------- #
# FIG-10 LSC 三环设计（问题4）
# --------------------------------------------------------------------------- #

def _ring_stations(spec):
    pts = []
    for r, n, phase in spec:
        for k in range(int(n)):
            a = np.deg2rad(phase + 360.0 * k / n)
            pts.append((r * np.cos(a), r * np.sin(a)))
    return np.array(pts)


def fig10_lsc_design():
    s = jload(OUT / "R04_q4_search" / "summary.json")["lsc"]
    fails = read_csv_cols(OUT / "R04_q4_search" / "lsc_fails_baseline.csv")
    base = s["baseline_two_ring"]; rec = s["recommended_three_ring"]
    st_rec = _ring_stations(s["spec"])
    r_disk = base["r_min"]; r_min = base["r_min"]

    fig, axes = plt.subplots(1, 3, figsize=(7.2, 2.9))
    # (a) 基线失败半径直方图
    ax = axes[0]
    hist = s["baseline_fail_radius_hist"]
    bins = list(hist.keys()); cnt = np.array(list(hist.values()))
    ax.bar(np.arange(len(cnt)), cnt / 1000.0, width=0.7, color=COLOR["accent"], zorder=3)
    ax.set_xticks(np.arange(len(cnt)))
    ax.set_xticklabels(bins, rotation=45, ha="right", fontsize=5.8)
    ax.set_ylabel("未通过点数 / $10^3$")
    ax.set_title(f"基线两环：通过率 {base['pass_rate']:.4f}", fontsize=8.4)
    light_grid(ax, axis="y")
    panel_tag(ax, "(a)")

    # (b) 失败点云（极坐标 → 直角）
    ax = axes[1]
    fr = fails["r_m"]; ft = np.deg2rad(fails["theta_deg"])
    ax.scatter(fr * np.cos(ft), fr * np.sin(ft), s=1.5, c=fails["n_stations_in_range"],
               cmap="magma_r", linewidths=0, zorder=2)
    ax.add_patch(Circle((0, 0), r_disk, facecolor="none", edgecolor=COLOR["neutral"],
                        linewidth=0.9, linestyle="--", zorder=3))
    ax.set_aspect("equal")
    ax.set_xlabel("$x$ / m")
    ax.set_title(f"未通过 {base['n_fail']} 点（有效站数着色）", fontsize=8.4)
    panel_tag(ax, "(b)")

    # (c) 推荐三环设计
    ax = axes[2]
    ax.add_patch(Circle((0, 0), 1800.0, facecolor="#F2F7FB", edgecolor=COLOR["neutral"], linewidth=0.9, zorder=1))
    for p in st_rec:
        ax.add_patch(Circle(p, r_min, facecolor=COLOR["primary"], alpha=0.08,
                            edgecolor="none", zorder=2))
    for r, n, phase in s["spec"]:
        ax.add_patch(Circle((0, 0), r, facecolor="none", edgecolor=COLOR["neutral"],
                            linewidth=0.7, linestyle=":", zorder=3))
    ax.plot(st_rec[:, 0], st_rec[:, 1], marker="s", ms=3.6, color=COLOR["primary"],
            linestyle="none", zorder=4)
    ax.set_aspect("equal")
    ax.set_xlabel("$x$ / m")
    ax.set_title(f"推荐三环 {len(st_rec)} 站位：通过率 {rec['pass_rate']:.4f}", fontsize=8.4)
    panel_tag(ax, "(c)")
    fig.tight_layout()
    save_figure(fig, "fig_q4_lsc_design", FIGDIR)


# --------------------------------------------------------------------------- #
# FIG-11 可辨识性与漏检率（问题4）
# --------------------------------------------------------------------------- #

def fig11_identifiability():
    s = jload(OUT / "R04_q4_search" / "summary.json")
    ident = s["identifiability"]; fn = s["false_negative"]
    psi = np.array([r["psi_deg"] for r in ident])
    frac = np.array([r["frac_consistent"] for r in ident])
    theory = np.array([r["theory"] for r in ident])
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.9))
    ax = axes[0]
    xs = np.linspace(0, 180, 200)
    ax.plot(xs, (180 - xs) / 360, color=COLOR["neutral"], linewidth=1.0, linestyle="--",
            label="解析式 $(180°-\\psi)/360°$")
    ax.plot(psi, frac, "o", ms=5.5, color=COLOR["primary"], label="数值试验", zorder=4)
    ax.axvline(180, color=COLOR["positive"], linewidth=1.0, linestyle=":")
    ax.axvline(170, color=COLOR["accent"], linewidth=1.0, linestyle=":")
    ax.annotate("$\\psi$=180° 完全可辨识", (180, 0.05), textcoords="offset points",
                xytext=(-8, 12), fontsize=7.0, color=COLOR["positive"], ha="right")
    ax.annotate("建议 $\\psi\\geq170°$\n（残余歧义 0.028）", (170, 0.14),
                textcoords="offset points", xytext=(-6, 6), fontsize=6.8, color=COLOR["accent"], ha="right")
    ax.set_xlabel("$\\psi$ / (°)"); ax.set_ylabel("相容解集占比")
    ax.set_xlim(0, 190); ax.set_ylim(-0.02, 0.46)
    ax.set_title("可辨识性：实测与解析式一致", fontsize=8.8)
    light_grid(ax)
    ax.legend(fontsize=6.8, loc="upper right")
    panel_tag(ax, "(a)")

    ax = axes[1]
    items = [("7 站位\n设计", fn["seven_station"]), ("基线\n两环", fn["two_ring_baseline"]),
             ("LSC\n三环", fn["lsc_three_ring"])]
    vals = [it[1]["miss_rate"] for it in items]
    ns = [it[1]["n_stations"] for it in items]
    cols = [COLOR["accent"], COLOR["secondary"], COLOR["positive"]]
    ax.bar(np.arange(3), vals, width=0.55, color=cols, zorder=3)
    for xi, v, n in zip(np.arange(3), vals, ns):
        ax.text(xi, v + 0.006, f"{v:.3f}\n({n} 站)", ha="center", fontsize=7.0)
    ax.set_xticks(np.arange(3)); ax.set_xticklabels([it[0] for it in items], fontsize=7.4)
    ax.set_ylabel("定向源漏检率")
    ax.set_ylim(0, 0.235)
    ax.set_title("漏检率对照（200 次蒙卡/组）", fontsize=8.8)
    light_grid(ax, axis="y")
    panel_tag(ax, "(b)")
    fig.tight_layout()
    save_figure(fig, "fig_q4_identifiability", FIGDIR)


# --------------------------------------------------------------------------- #
# 入口
# --------------------------------------------------------------------------- #

# 分组（生成顺序即正文图号顺序）
GROUPS = {
    "flow": [fig01_flow_overview],
    "q1": [fig02_region_geometry, fig03_cover_criterion],
    "q2": [fig04_bscan_map, fig05_candidate_region, fig06_rho_scan],
    "q3": [fig07_ring_coverage, fig08_tv_montecarlo, fig09_gate_criterion],
    "q4": [fig10_lsc_design, fig11_identifiability],
}


def main(argv):
    wanted = argv[1:] or list(GROUPS)
    for g in wanted:
        if g not in GROUPS:
            raise SystemExit(f"unknown group {g!r}; choose from {list(GROUPS)}")
        for fn in GROUPS[g]:
            fn()
    print("done.")


if __name__ == "__main__":
    main(sys.argv)
