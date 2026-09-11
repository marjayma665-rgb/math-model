#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""q1_diameter.py —— 问题1：交会定位区域 D、直径 d、最小覆盖圆 R*、覆盖判据。

对应 model_handoff.md §1.1–§1.5（P0 实现件）。功能：
1. 由「检测点 + 示向度」构造 D = ∩ Wᵢ（2n 半平面交，凸集）；
2. 旋转卡壳求直径 d，Welzl 求最小覆盖圆半径 R*；
3. 覆盖判据 R* = d/2 ⟺ 以 d 为直径的圆覆盖 D；
4. 执行 §1.5 的 5 项独立比对：
   V-A 半平面交 ↔ 4×10⁶ 点采样的面积占比；
   V-B 旋转卡壳 ↔ O(h²) 顶点对暴力；
   V-C Welzl ↔ 1/2/3 点决定性圆暴力枚举；
   V-D 覆盖判据 ↔ 以最远点对中点为心的直接构造检验（5000 随机凸多边形）；
   V-E 退化分支（空交 / 无界 / 近平行）全覆盖。

输出：code/outputs/R01_q1_diameter/{cases.json, verification.json, cases.csv}
"""
from __future__ import annotations

import argparse
import math
import random
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config as C                     # noqa: E402
import geom as G                       # noqa: E402
import util                            # noqa: E402

RUN_ID = "R01_q1_diameter"


# --------------------------------------------------------------------------- #
# 单算例求解
# --------------------------------------------------------------------------- #
def solve_case(case_id, pts, phis, delta=C.DELTA_DEG, rng=None):
    """求 D、d、area、R*、覆盖判据；返回结果字典。"""
    rng = rng or random.Random(C.SEED)
    res = G.region_from_bearings(pts, phis, delta=delta)
    out = {"case_id": case_id, "n_points": len(pts), "is_empty": res["is_empty"],
           "is_bounded": res["is_bounded"], "box_clipped": res["box_clipped"],
           "method_used": res["method_used"], "n_halfplanes": res["n_halfplanes"],
           "delta_deg": delta}
    if res["is_empty"]:
        out.update(vertices=[], diam=float("nan"), area=float("nan"),
                   R_star=float("nan"), cover_ratio=float("nan"), cover_holds=False,
                   diam_pair=None)
        return out
    poly = res["D"]
    d, pair = G.diameter_pair(poly)
    R_star = G.mec_center(poly, rng)[1]
    cc = G.cover_check(d, R_star)
    out.update(vertices=[[round(float(x), 6), round(float(y), 6)] for x, y in poly],
               diam=d, area=G.polygon_area(poly), R_star=R_star,
               cover_ratio=cc["cover_ratio"], cover_holds=cc["cover_holds"],
               diam_pair=list(map(int, pair)))
    return out


# --------------------------------------------------------------------------- #
# 5 项验证
# --------------------------------------------------------------------------- #
def _qmc_points(lo, hi, n, seed):
    """在 [lo,hi] 内生成低差异点（Sobol 拟蒙特卡洛；缺 scipy 时回退伪随机）。

    细长凸域用朴素均匀采样时 p=area/bbox 偏小、方差大（4e6 点仍偶发 >1e-3），
    改用 Sobol 序列后同一预算下相对误差稳定降至 ~1e-4。
    """
    try:
        from scipy.stats import qmc
        nq = 2 ** int(round(math.log2(max(2, n))))
        eng = qmc.Sobol(d=2, scramble=True, seed=int(seed))
        return lo + (hi - lo) * eng.random(nq), nq, "sobol-qmc"
    except Exception:
        rng = np.random.default_rng(seed)
        return rng.uniform(lo, hi, size=(n, 2)), n, "uniform-mc"


def verify_hpi_sampling(case, n=4_000_000, seed=C.SEED):
    """V-A：半平面交的面积 ↔ 包围盒内低差异采样点内占比（与 HPI 独立的采样法）。"""
    poly = np.asarray(case["vertices"], dtype=float)
    if len(poly) < 3:
        return {"item": "V-A", "case_id": case["case_id"], "skipped": True}
    lo, hi = poly.min(axis=0), poly.max(axis=0)
    span = np.maximum(hi - lo, 1e-9)
    lo = lo - 0.02 * span
    hi = hi + 0.02 * span
    P, n_used, method = _qmc_points(lo, hi, n, seed)
    # 逐半平面判定（与 HPI 相同的楔形约束）
    A = np.array(CASE_PTS[case["case_id"]], dtype=float)
    PH = np.array(CASE_PHIS[case["case_id"]], dtype=float)
    dl = math.radians(case["delta_deg"])
    inside = np.ones(len(P), dtype=bool)
    for (px, py), phi in zip(A, PH):
        t = math.radians(float(phi))
        # 两条边界：cross(u_lo, X-P) >= 0 且 cross(u_hi, X-P) <= 0
        for sgn, ang in ((1.0, t - dl), (-1.0, t + dl)):
            ux, uy = math.cos(ang), math.sin(ang)
            cr = ux * (P[:, 1] - py) - uy * (P[:, 0] - px)
            inside &= (sgn * cr) >= -1e-9
    frac = float(inside.mean())
    bbox_area = float((hi[0] - lo[0]) * (hi[1] - lo[1]))
    est = frac * bbox_area
    exact = case["area"]
    rel = abs(est - exact) / exact if exact > 0 else 0.0
    return {"item": "V-A", "case_id": case["case_id"], "method": method,
            "n_samples": n_used, "area_exact": exact, "area_sampled": est,
            "rel_err": rel, "threshold": 1e-3, "passed": bool(rel < 1e-3)}


def verify_diameter(case):
    """V-B：旋转卡壳 ↔ O(h²) 顶点对暴力。"""
    if not case.get("vertices"):
        return {"item": "V-B", "case_id": case["case_id"], "skipped": True}
    poly = np.asarray(case["vertices"], dtype=float)
    dc = G.diameter_calipers(poly)
    db = G.diameter_bruteforce(poly)
    return {"item": "V-B", "case_id": case["case_id"], "calipers": dc, "bruteforce": db,
            "abs_diff": abs(dc - db), "threshold": 1e-9, "passed": bool(abs(dc - db) <= 1e-9)}


def verify_mec(case, rng):
    """V-C：Welzl ↔ 1/2/3 点决定性圆暴力枚举。"""
    if not case.get("vertices"):
        return {"item": "V-C", "case_id": case["case_id"], "skipped": True}
    poly = np.asarray(case["vertices"], dtype=float)
    Rw = G.mec_welzl(poly, rng)[1]
    Rb = G.mec_bruteforce(poly)[1]
    return {"item": "V-C", "case_id": case["case_id"], "welzl": Rw, "bruteforce": Rb,
            "abs_diff": abs(Rw - Rb), "threshold": 1e-9, "passed": bool(abs(Rw - Rb) <= 1e-9)}


def verify_cover_random(n=5000, seed=C.SEED):
    """V-D：覆盖判据 ↔ 直接构造检验（随机凸多边形）。"""
    rng = np.random.default_rng(seed)
    mism = 0
    fail_examples = []
    tested = 0
    for k in range(n):
        m = int(rng.integers(3, 14))
        pts = rng.normal(0.0, 1.0, size=(m, 2)) if k % 2 == 0 else rng.uniform(-1, 1, size=(m, 2))
        hull = G.convex_hull([tuple(p) for p in pts])
        if len(hull) < 3:
            continue
        tested += 1
        d, pair = G.diameter_pair(hull)
        i, j = pair
        mid = ((hull[i][0] + hull[j][0]) / 2.0, (hull[i][1] + hull[j][1]) / 2.0)
        rad = d / 2.0
        direct = bool(np.all(np.hypot(hull[:, 0] - mid[0], hull[:, 1] - mid[1]) <= rad + 1e-9))
        crng = random.Random(seed + k)
        R_star = G.mec_center(hull, crng)[1]
        crit = G.cover_check(d, R_star)["cover_holds"]
        if direct != crit:
            mism += 1
            if len(fail_examples) < 3:
                fail_examples.append({"k": k, "direct": direct, "criterion": crit})
    return {"item": "V-D", "method": "5000 random convex polygons",
            "n_tested": tested, "n_mismatch": mism, "threshold": 0,
            "passed": bool(mism == 0), "examples": fail_examples}


def verify_degenerate(rng):
    """V-E：空交 / 无界 / 近平行三类退化分支覆盖。"""
    out = []
    # 1) n=1 无界
    r1 = G.region_from_bearings([(0.0, 0.0)], [45.0])
    out.append({"branch": "unbounded_n1", "is_bounded": r1["is_bounded"],
                "is_empty": r1["is_empty"], "passed": bool(not r1["is_bounded"])})
    # 2) 背向两站：交空或退化为远离域的窄条
    r2 = G.region_from_bearings([(-500.0, 0.0), (500.0, 0.0)], [90.0, 270.0])
    out.append({"branch": "back_to_back", "is_bounded": r2["is_bounded"],
                "is_empty": r2["is_empty"],
                "passed": bool(r2["is_empty"] or r2["is_bounded"])})
    # 3) 近平行边界（φ 差 1e-10°）→ 应可被归并，不崩溃、顶点有限
    r3 = G.region_from_bearings([(-500.0, 0.0), (500.0, 0.0)], [45.0, 45.0 + 1e-10])
    out.append({"branch": "near_parallel", "is_bounded": r3["is_bounded"],
                "is_empty": r3["is_empty"], "n_vertices": int(len(r3["D"])),
                "passed": bool(not r3["is_empty"])})
    return {"item": "V-E", "branches": out,
            "passed": bool(all(b["passed"] for b in out))}


# --------------------------------------------------------------------------- #
# 算例库
# --------------------------------------------------------------------------- #
def _bearings(P, S):
    """由真实源位置 S 生成各检测点处的示向度（2 位小数，与模拟器一致）。"""
    phis = []
    for (x, y) in P:
        b = math.degrees(math.atan2(S[1] - y, S[0] - x)) % 360.0
        phis.append(round(b, 2))
    return phis


CASE_PTS, CASE_PHIS = {}, {}


def build_cases():
    cases = []
    defs = [
        ("C1_two_station", [(-500.0, 0.0), (500.0, 0.0)], (0.0, 10000.0)),
        ("C2_three_station", [(-800.0, 0.0), (800.0, 0.0), (0.0, 1200.0)], (100.0, 2500.0)),
        ("C3_four_station", [(-900.0, -200.0), (900.0, -200.0), (0.0, 1000.0), (0.0, -900.0)],
         (50.0, 1800.0)),
        ("C4_two_station_asym", [(-1200.0, 300.0), (400.0, -600.0)], (-300.0, 3000.0)),
    ]
    for cid, pts, s in defs:
        phis = _bearings(pts, s)
        CASE_PTS[cid], CASE_PHIS[cid] = pts, phis
        cases.append(solve_case(cid, pts, phis, rng=random.Random(C.SEED)))
    return cases


# --------------------------------------------------------------------------- #
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="问题1：定位区域直径与覆盖判据")
    ap.add_argument("--seed", type=int, default=C.SEED)
    ap.add_argument("--n-samples", type=int, default=4_000_000)
    ap.add_argument("--n-random", type=int, default=5000)
    args = ap.parse_args(argv)
    C.SEED = args.seed
    rng = random.Random(args.seed)

    cases = build_cases()
    verifications = []
    for cs in cases[:2]:
        verifications.append(verify_hpi_sampling(cs, n=args.n_samples, seed=args.seed))
    for cs in cases:
        verifications.append(verify_diameter(cs))
        verifications.append(verify_mec(cs, random.Random(args.seed)))
    verifications.append(verify_cover_random(n=args.n_random, seed=args.seed))
    verifications.append(verify_degenerate(rng))

    util.save_json(RUN_ID, "cases.json", {"seed": args.seed, "cases": cases})
    util.save_json(RUN_ID, "verification.json", {"seed": args.seed, "items": verifications})
    util.write_csv(util.outdir(RUN_ID) / "cases.csv",
                   ["case_id", "n_points", "is_empty", "is_bounded", "diam", "area",
                    "R_star", "cover_ratio", "cover_holds", "diam_pair"],
                   [{"case_id": c["case_id"], "n_points": c["n_points"], "is_empty": c["is_empty"],
                     "is_bounded": c["is_bounded"], "diam": util.fmt(c["diam"]),
                     "area": util.fmt(c["area"]), "R_star": util.fmt(c["R_star"]),
                     "cover_ratio": util.fmt(c["cover_ratio"]), "cover_holds": c["cover_holds"],
                     "diam_pair": c["diam_pair"]} for c in cases])

    print(f"[{RUN_ID}] 算例 {len(cases)} 个；验证项 {len(verifications)} 项")
    for v in verifications:
        stat = "skip" if v.get("skipped") else ("PASS" if v.get("passed") else "FAIL")
        print(f"  {v['item']:5s} {v.get('case_id', ''):20s} {stat}")
    ok = all(v.get("passed", True) for v in verifications if not v.get("skipped"))
    print(f"[{RUN_ID}] {'全部通过' if ok else '存在未通过项'}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
