#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""poc_geometry.py —— PoC：几何内核三重独立实现互校（问题1/2 的数值基石）。

四组对照
--------
1. **定位区域 D**：O(n log n) 半平面交（deque） ↔ 解析四顶点法
   （``two_wedge_metrics``） ↔ O(n²) 暴力半平面交（对偶枚举）；三者直径一致；
2. **直径 d**：旋转卡壳（revolving calipers） ↔ O(n²) 暴力点对；
3. **最小覆盖圆 R***：Welzl 期望线性 ↔ O(n³) 暴力枚举（1/2/3 点决定性圆）；
4. **覆盖判据 / 退化**：等边三角形 R*/d=1/√3；单站（n=1）判无界；
   包围盒截断后必有界。
"""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import geom as G                       # noqa: E402

TOL = 1e-9
REL = 1e-9


def _feasible_case(rng, box=2000.0):
    """构造**必然可行**的两站算例：先取真源 S，再由 S 反算两条示向度。"""
    A = (rng.uniform(-box, box), rng.uniform(-box, box))
    B = (rng.uniform(-box, box), rng.uniform(-box, box))
    while math.dist(A, B) < 50.0:
        B = (rng.uniform(-box, box), rng.uniform(-box, box))
    S = (rng.uniform(-box, box), rng.uniform(-box, box))
    f1 = math.degrees(math.atan2(S[1] - A[1], S[0] - A[0]))
    f2 = math.degrees(math.atan2(S[1] - B[1], S[0] - B[0]))
    return A, f1, B, f2, S


def main() -> int:
    rng = random.Random(20260910)
    checks = []

    def ck(name, cond, detail=""):
        checks.append((name, bool(cond), detail))

    # ---- 1. D 的三种实现 ---- #
    n = 300
    worst_dd = 0.0
    worst_hb = 0.0
    n_feas = 0
    for _ in range(n):
        A, f1, B, f2, S = _feasible_case(rng)
        d_ana, a_ana, k_ana, bounded = G.two_wedge_metrics(A, f1, B, f2)
        res = G.region_from_bearings([A, B], [f1, f2])
        if res["is_empty"] or not res["is_bounded"]:
            continue
        n_feas += 1
        poly = res["D"]
        d_hpi, _ = G.diameter_pair(poly)
        d_ana_now, _, _, b2 = G.two_wedge_metrics(A, f1, B, f2)
        worst_dd = max(worst_dd, abs(d_hpi - d_ana_now) / max(1.0, d_ana_now))
        # 暴力半平面交：与 deque 版的直径对照
        hp = G.wedge_halfplanes(A, f1) + G.wedge_halfplanes(B, f2)
        v2 = G.hpi_bruteforce(hp)
        if len(v2) >= 3:
            d_bf, _ = G.diameter_pair(v2)
            worst_hb = max(worst_hb, abs(d_hpi - d_bf) / max(1.0, d_hpi))
    ck(f"HPI(deque) ↔ 解析四顶点：直径最大相对差 {worst_dd:.2e}", worst_dd < REL)
    ck(f"HPI(deque) ↔ HPI(暴力 O(n²))：直径最大相对差 {worst_hb:.2e}", worst_hb < 1e-7,
       f"可行算例 {n_feas}/{n}")

    # 真源包含性单独统计（100%）
    n_in = 0
    n_eval = 0
    dbg = []
    for _ in range(200):
        A, f1, B, f2, S = _feasible_case(rng)
        res = G.region_from_bearings([A, B], [f1, f2])
        if res["is_empty"] or not res["is_bounded"]:
            continue
        n_eval += 1
        if G.point_in_poly_strict(S, res["D"]):
            n_in += 1
        elif len(dbg) < 2:
            poly = res["D"]
            nn = len(poly)
            crosses = [G.cross2((poly[(i + 1) % nn][0] - poly[i][0], poly[(i + 1) % nn][1] - poly[i][1]),
                                (S[0] - poly[i][0], S[1] - poly[i][1])) for i in range(nn)]
            dbg.append({"AB": math.dist(A, B), "AS": math.dist(A, S), "BS": math.dist(B, S),
                        "n_vertex": nn, "min_cross": min(crosses),
                        "scale": max(abs(c) for q in poly for c in q),
                        "area": G.polygon_area(poly)})
    ck(f"真源 S ∈ int(D)：{n_in}/{n_eval}", n_in == n_eval,
       ("失败样例: " + repr(dbg)) if dbg else "")

    # ---- 2. 直径：卡壳 ↔ 暴力 ---- #
    worst_diam = 0.0
    for _ in range(200):
        pts = [(rng.uniform(-1000, 1000), rng.uniform(-1000, 1000)) for _ in range(rng.randint(3, 40))]
        poly = G.convex_hull(pts)
        if len(poly) < 3:
            continue
        d1 = G.diameter_calipers(poly)
        d2 = G.diameter_bruteforce(poly)
        worst_diam = max(worst_diam, abs(d1 - d2) / max(1.0, d2))
    ck(f"旋转卡壳 ↔ 暴力直径：最大相对差 {worst_diam:.2e}", worst_diam < 1e-9)

    # ---- 3. MEC：Welzl ↔ 暴力 ---- #
    worst_mec = 0.0
    for _ in range(200):
        pts = [(rng.uniform(-500, 500), rng.uniform(-500, 500)) for _ in range(rng.randint(1, 12))]
        (c1, r1) = G.mec_bruteforce(pts)
        (c2, r2) = G.mec_welzl(pts, random.Random(rng.randint(0, 10 ** 6)))
        worst_mec = max(worst_mec, abs(r1 - r2) / max(1.0, r1))
    ck(f"Welzl ↔ 暴力最小覆盖圆：半径最大相对差 {worst_mec:.2e}", worst_mec < 1e-9)

    # ---- 4. 覆盖判据 / 退化 ---- #
    eq = [(0.0, 0.0), (10.0, 0.0), (5.0, 5.0 * math.sqrt(3.0))]
    d_eq = G.diameter_bruteforce(G.convex_hull(eq))
    (_, r_eq) = G.mec_bruteforce(eq)
    ratio = r_eq / d_eq
    cc_eq = G.cover_check(d_eq, r_eq)
    ck(f"等边三角形 R*/d=1/√3={ratio:.6f}", abs(ratio - 1 / math.sqrt(3)) < 1e-12)
    ck("反例：等边三角形 cover_ratio=2/√3>1 ⇒ 覆盖判据**不成立**",
       abs(cc_eq["cover_ratio"] - 2 / math.sqrt(3)) < 1e-12 and cc_eq["cover_holds"] is False)

    two = [(0.0, 0.0), (10.0, 0.0)]
    (_, r_two) = G.mec_bruteforce(two)
    cc_two = G.cover_check(10.0, r_two)
    ck("正例：两点集 R*=d/2 ⇒ cover_ratio=1 且成立",
       abs(cc_two["cover_ratio"] - 1.0) < 1e-12 and cc_two["cover_holds"] is True)

    r1 = G.region_from_bearings([(0.0, 0.0)], [0.0])
    ck("n=1 单站：判无界", (not r1["is_bounded"]))

    r_box = G.region_from_bearings([(0.0, 0.0)], [0.0], box=1000.0)
    ck("包围盒仅为数值工件：单站被 clip 但仍判**无界**（不谎报有界）",
       bool(r_box["box_clipped"]) and r_box["is_bounded"] is False)

    # 两站同心夹逼 ⇒ 由楔形自身有界（box 不参与）
    A2, f1b, B2, f2b, _ = _feasible_case(rng)
    r_two_st = G.region_from_bearings([A2, B2], [f1b, f2b], box=2000.0)
    ck("两站：楔形自身有界（bounded_dir=True）", r_two_st["is_bounded"] is True)

    n_ok = sum(1 for _, ok, _ in checks if ok)
    for name, ok, detail in checks:
        print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + (f"   ({detail})" if detail else ""))
    print(f"[poc_geometry] {n_ok}/{len(checks)} 通过")
    return 0 if n_ok == len(checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())
