#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""paper_style.py —— 论文级图表统一样式库（math-figure · S6）。

用途
----
把「论文级图表」的排版口径集中到一处，供 `code/make_figures.py` 等绘图脚本复用，
避免各图字号/线宽/配色/边距各自为政（对应 `figures/README.md` 的「视觉检查」规则）。

硬性口径（figures/README.md）
---------------------------
* 分辨率：正文图 ≥300 dpi；矢量图优先（本库默认同时导出 PDF 矢量 + PNG 300 dpi）。
* 字号：图内字号 ≥ 正文的 80%（本库基线 10.5 pt，正文按五号≈10.5 pt 对齐）。
* 坐标轴：含单位；刻度朝内、四边封闭（中文期刊常见版式）。
* 配色：Okabe–Ito 色盲友好色板，保证黑白打印仍可区分（配合线型/标记区分）。
* 匿名：库内不含任何学校/姓名/队号信息。

约定
----
* 中文用无衬线（微软雅黑 → SimHei 回退），数学式用 STIX（贴近 Times）。
* `save_figure()` 统一写 PDF + PNG，PNG 固定 300 dpi。
"""
from __future__ import annotations

import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")                      # 无显示环境（服务器/CI）安全
import matplotlib.pyplot as plt            # noqa: E402
from matplotlib import rcParams            # noqa: E402

# --------------------------------------------------------------------------- #
# 常量
# --------------------------------------------------------------------------- #

DPI = 300                                   # 论文图最低分辨率
BASE_FONTSIZE = 10.5                        # 与正文五号对齐
WORKSPACE_ROOT = Path(__file__).resolve().parents[1]
FIGURE_DIR = WORKSPACE_ROOT / "figures"

# Okabe–Ito 色盲友好色板（前 8 色为经典集合）
PALETTE = {
    "blue":   "#0072B2",
    "orange": "#E69F00",
    "green":  "#009E73",
    "red":    "#D55E00",
    "purple": "#CC79A7",
    "sky":    "#56B4E9",
    "yellow": "#F0E442",
    "black":  "#000000",
    "gray":   "#7F7F7F",
    "darkgray": "#4D4D4D",
}
# 顺序取色（多序列图直接 cycle）
CYCLE = [PALETTE["blue"], PALETTE["orange"], PALETTE["green"],
         PALETTE["red"], PALETTE["purple"], PALETTE["sky"],
         PALETTE["gray"], PALETTE["darkgray"]]
MARKERS = ["o", "s", "^", "D", "v", "P", "X", "*"]
LINESTYLES = ["-", "--", "-.", ":"]

# 约定配色语义（全图统一，避免同色多义）
COLOR = {
    "primary":   PALETTE["blue"],      # 主结果 / 推荐设计
    "secondary": PALETTE["orange"],    # 对照结果
    "accent":    PALETTE["red"],       # 关键阈值 / 否证 / 不达标
    "positive":  PALETTE["green"],     # 通过 / 达标 / 覆盖
    "neutral":   PALETTE["gray"],      # 基线 / 弱化
    "band":      "#DCE9F5",            # 可行带填充
    "warn":      "#FBE5D6",            # 危险区填充
}

# 图幅预设（英寸）：单栏 3.4，双栏 7.0（A4 双栏论文常用）
FIGSIZE = {
    "single":   (3.40, 2.60),
    "single_sq": (3.40, 3.10),
    "double":   (7.00, 2.90),
    "double_tall": (7.00, 3.60),
    "panorama": (7.00, 2.30),
}


# --------------------------------------------------------------------------- #
# 样式
# --------------------------------------------------------------------------- #

def apply_paper_style(base_fontsize: float = BASE_FONTSIZE) -> None:
    """把论文级 rcParams 一次性写入；重复调用安全。"""
    rcParams.update({
        # 字体：中文无衬线 + 数学 STIX
        "font.family": "sans-serif",
        "font.sans-serif": ["Microsoft YaHei", "SimHei", "DejaVu Sans"],
        "font.size": base_fontsize,
        "mathtext.fontset": "stix",
        "mathtext.default": "regular",
        "axes.unicode_minus": False,

        # 分辨率与导出
        "figure.dpi": DPI,
        "savefig.dpi": DPI,
        "figure.facecolor": "white",
        "savefig.facecolor": "white",
        "savefig.bbox": "tight",
        "savefig.pad_inches": 0.02,

        # 字号层级
        "axes.titlesize": base_fontsize + 0.5,
        "axes.labelsize": base_fontsize,
        "xtick.labelsize": base_fontsize - 1.0,
        "ytick.labelsize": base_fontsize - 1.0,
        "legend.fontsize": base_fontsize - 1.5,
        "legend.title_fontsize": base_fontsize - 1.0,

        # 轴线与刻度（四边封闭、刻度朝内）
        "axes.linewidth": 0.8,
        "axes.edgecolor": PALETTE["black"],
        "axes.labelcolor": PALETTE["black"],
        "axes.titlepad": 4.0,
        "axes.grid": False,
        "xtick.direction": "in",
        "ytick.direction": "in",
        "xtick.top": True,
        "ytick.right": True,
        "xtick.major.width": 0.8,
        "ytick.major.width": 0.8,
        "xtick.major.size": 3.0,
        "ytick.major.size": 3.0,
        "xtick.minor.size": 1.6,
        "ytick.minor.size": 1.6,
        "lines.linewidth": 1.3,
        "lines.markersize": 4.5,
        "lines.solid_capstyle": "round",

        # 图例
        "legend.frameon": False,
        "legend.handlelength": 1.8,
        "legend.handletextpad": 0.6,
        "legend.borderaxespad": 0.3,
        "legend.labelspacing": 0.35,

        # 网格（默认关闭；light_grid() 打开时用浅灰）
        "grid.color": "#DDDDDD",
        "grid.linewidth": 0.6,
        "grid.alpha": 0.9,
    })


def new_figure(kind: str = "single", nrows: int = 1, ncols: int = 1,
               **kwargs):
    """按图幅预设建图，返回 ``(fig, axes)``；单子图直接返回单个 Axes。

    ``kind`` ∈ FIGSIZE 键（single / double / …）。比例为双栏时宽度 7.0 in。
    """
    if kind not in FIGSIZE:
        raise KeyError(f"unknown figure kind {kind!r}; choose from {list(FIGSIZE)}")
    figsize = FIGSIZE[kind]
    squeeze = (nrows == 1 and ncols == 1)
    fig, axes = plt.subplots(nrows, ncols, figsize=figsize, squeeze=False,
                             **kwargs)
    fig = fig
    if squeeze:
        return fig, axes[0][0]
    return fig, axes


def panel_tag(ax, tag: str, *, loc: str = "upper left",
              dx: float = 0.02, dy: float = 0.03) -> None:
    """左上角加 (a)/(b) 子图标签（论文通用）。"""
    xy = {"upper left": (dx, 1 - dy), "upper right": (1 - dx, 1 - dy),
          "lower left": (dx, dy), "lower right": (1 - dx, dy)}[loc]
    ax.text(xy[0], xy[1], tag, transform=ax.transAxes,
            ha="left" if "left" in loc else "right",
            va="top" if "upper" in loc else "bottom",
            fontsize=rcParams["font.size"], fontweight="bold")


def light_grid(ax, axis: str = "both") -> None:
    """浅灰虚线网格置于数据下层。"""
    ax.grid(True, axis=axis, linestyle=":", color="#BBBBBB",
            linewidth=0.5, alpha=0.8)
    ax.set_axisbelow(True)


def subtitle(ax, text: str) -> None:
    """在坐标区左上加最小化的小字结论条（避免占用标题位）。"""
    ax.text(0.03, 0.96, text, transform=ax.transAxes, ha="left", va="top",
            fontsize=rcParams["font.size"] - 1.5, color=PALETTE["darkgray"])


def save_figure(fig, name: str, outdir: Path | str | None = None,
                formats=("pdf", "png"), verbose: bool = True):
    """导出图：默认同时写 ``<name>.pdf``（矢量）与 ``<name>.png``（300 dpi）。

    返回写入的文件路径列表。
    """
    outdir = Path(outdir) if outdir is not None else FIGURE_DIR
    outdir.mkdir(parents=True, exist_ok=True)
    written = []
    with warnings.catch_warnings():
        # 缺字形（rare CJK 变体）只提示、不阻断
        warnings.simplefilter("default")
        for ext in formats:
            path = outdir / f"{name}.{ext}"
            fig.savefig(path, dpi=DPI, bbox_inches="tight", pad_inches=0.02,
                        facecolor="white")
            written.append(path)
            if verbose:
                print(f"[figure] wrote {path.relative_to(WORKSPACE_ROOT)}")
    plt.close(fig)
    return written


# 导入即应用一次，绘图脚本无需重复调用
apply_paper_style()
