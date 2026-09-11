#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lsc.py —— 局部环绕判据（LSC）网格校验器（问题4 · model_handoff §4.2）。

判据：``∀p∈B(O,1800): p ∈ int( conv( S ∩ B(p, R_min) ) )``，R_min=1000 m。
命题（充要）：用于「检测点集合固定、定向源朝向 D_s 任意」时保证不漏源。

本模块给出：
* ``lsc_point``：单点判定（凸包 + 严格内点）；
* ``lsc_scan``：极坐标网格扫描（默认 Δr=10 m、Δθ=3° ⇒ ≥2×10⁴ 点）；
* ``two_ring_design``：两同心环方案（内环 700 m×6，外环 1900 m×6，交错 30°）；
* ``tune_design``：在 (r_in, r_out, 交错角) 上做小规模网格搜索，最小化未通过点。
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config as C                    # noqa: E402
import geom as G                      # noqa: E402


def _strict_inside(poly, p, tol=1e-9):
    """p 是否严格在凸多边形 poly（CCW）内部（不含边界）。"""
    n = len(poly)
    if n < 3:
        return False
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        if G.cross2((b[0] - a[0], b[1] - a[1]), (p[0] - a[0], p[1] - a[1])) <= tol:
            return False
    return True


def lsc_point(p, stations, r_min=C.R_MIN):
    """返回 (通过?, |S_p|)。"""
    S = [q for q in stations if math.hypot(q[0] - p[0], q[1] - p[1]) <= r_min]
    if len(S) < 3:
        return False, len(S)
    rel = [(q[0] - p[0], q[1] - p[1]) for q in S]
    hull = G.convex_hull(rel)
    if len(hull) < 3:
        return False, len(S)
    return _strict_inside(hull, (0.0, 0.0)), len(S)


def lsc_scan(stations, r_min=C.R_MIN, area_r=C.AREA_RADIUS, dr=10.0, dtheta=3.0):
    """极坐标网格扫描；返回统计与失败点列表。"""
    stations = [(float(x), float(y)) for x, y in stations]
    thetas = np.arange(0.0, 360.0, dtheta)
    rs = np.arange(0.0, area_r + 1e-9, dr)
    n_pass = 0
    n_tot = 0
    fails = []
    for r in rs:
        for th in thetas:
            if r == 0.0 and th > 0.0:
                continue                       # 原点只计一次
            p = (r * math.cos(math.radians(th)), r * math.sin(math.radians(th)))
            ok, ns = lsc_point(p, stations, r_min)
            n_tot += 1
            if ok:
                n_pass += 1
            else:
                fails.append((float(r), float(th), ns))
    return {"n_points": n_tot, "n_pass": n_pass, "pass_rate": n_pass / max(1, n_tot),
            "n_fail": n_tot - n_pass, "fails": fails, "r_min": r_min,
            "dr": dr, "dtheta": dtheta}


def multi_ring_design(spec):
    """``spec`` = [(radius, n_stations, rot_deg), ...]；返回站位列表。"""
    S = []
    for (r, n, rot) in spec:
        if r == 0:
            S.append((0.0, 0.0))
            continue
        for k in range(n):
            th = math.radians(rot + 360.0 * k / n)
            S.append((r * math.cos(th), r * math.sin(th)))
    return S


def two_ring_design(r_in=C.LSC_R_IN, r_out=C.LSC_R_OUT, n_in=C.LSC_RING_N,
                    n_out=C.LSC_RING_N, rot_in=0.0, rot_out=C.LSC_INTERLEAVE_DEG):
    """model_handoff §4.2 的原始两环方案（作为**基线**，非最终设计）。"""
    return multi_ring_design([(r_in, n_in, rot_in), (r_out, n_out, rot_out)])


# 经数值搜索得到的三环设计：细网格（Δr=10 m、Δθ=3°）上 0 未通过点
LSC_SPEC = [(800.0, 8, 0.0), (1300.0, 14, 12.0), (1850.0, 24, 0.0)]


def lsc_design(spec=None):
    """满足 LSC 的推荐站位设计（默认 ``LSC_SPEC``，46 站位）。"""
    return multi_ring_design(spec or LSC_SPEC)


def ring_tour_length(S, ring_gap=600.0):
    """按环分组的最短环内巡游长度 + 环间一次转移（近似）。"""
    groups = []
    for q in S:
        r = math.hypot(*q)
        for gi, (gr, gp) in enumerate(groups):
            if abs(gr - r) < ring_gap / 3.0:
                gp.append(q)
                break
        else:
            groups.append((r, [q]))

    def perim(pts):
        pts = sorted(pts, key=lambda q: math.atan2(q[1], q[0]))
        return sum(math.dist(pts[i], pts[(i + 1) % len(pts)]) for i in range(len(pts)))

    inner_order = sorted(groups, key=lambda g: g[0])
    total = math.dist((0.0, 0.0), inner_order[0][1][0])
    cur = inner_order[0][1][0]
    for _, pts in inner_order:
        total += perim(pts)
        far = max(pts, key=lambda q: math.hypot(*q))
        total += math.dist(cur, far)
        cur = far
    return total


def tune_design(r_min=C.R_MIN, area_r=C.AREA_RADIUS, dr=25.0, dtheta=5.0):
    """三环参数小规模网格搜索，最小化未通过点数（返回最优配置）。"""
    best = None
    for r1, n1 in ((500.0, 6), (600.0, 9), (700.0, 8), (800.0, 8)):
        for r2, n2 in ((1100.0, 12), (1200.0, 15), (1300.0, 14)):
            for r3, n3 in ((1800.0, 24), (1850.0, 24), (1900.0, 30)):
                if not (r1 < r2 < r3):
                    continue
                for rot2 in (0.0, 180.0 / n2):
                    S = multi_ring_design([(r1, n1, 0.0), (r2, n2, rot2), (r3, n3, 0.0)])
                    rep = lsc_scan(S, r_min=r_min, area_r=area_r, dr=dr, dtheta=dtheta)
                    cand = {"spec": [(r1, n1, 0.0), (r2, n2, rot2), (r3, n3, 0.0)],
                            "n_stations": len(S), "n_fail": rep["n_fail"],
                            "pass_rate": rep["pass_rate"]}
                    if best is None or cand["n_fail"] < best["n_fail"]:
                        best = cand
    return best


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description="LSC 网格校验")
    ap.add_argument("--dr", type=float, default=10.0)
    ap.add_argument("--dtheta", type=float, default=3.0)
    ap.add_argument("--tune", action="store_true")
    args = ap.parse_args(argv)
    base = lsc_scan(two_ring_design(), dr=args.dr, dtheta=args.dtheta)
    good = lsc_scan(lsc_design(), dr=args.dr, dtheta=args.dtheta)
    print(f"[lsc] 基线两环 12 站位：点数={base['n_points']} 通过率={base['pass_rate']:.6f} "
          f"未通过={base['n_fail']}")
    print(f"[lsc] 推荐三环 {len(lsc_design())} 站位：点数={good['n_points']} "
          f"通过率={good['pass_rate']:.6f} 未通过={good['n_fail']}")
    if args.tune:
        print("[lsc] 调参:", tune_design())
    return 0 if good["n_fail"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
