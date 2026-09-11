#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""q2_second_point.py —— 问题2：第二检测点策略与候选区域。

对应 model_handoff.md §2.1–§2.5（P1 实现件）。功能：
1. 第一检测点 A=(0,0)，源 S=ρ(cosφ₁,sinφ₁)，ρ∈[5,1500] 最坏情形聚合：
   J_diam(B)=max_ρ diam D(B,ρ)（主）、J_area(B)=max_ρ area D(B,ρ)（辅）；
2. B 二维极坐标网格扫描（θ 步长 1°，|B| 步长 25 m，|B| ≤ ρ_max+R_max=3000 m）；
3. ρ 51 点扫描验证 J(ρ) 单峰性（**不得只取端点**）；
4. 三策略择优：P2-a 纯精度 / P2-b 精度-成本加权（等效移动距离）/ P2-c 约束式；
5. ε₀ 标定（C_ε 内可行 ∧ C_ε 外平均 J 劣化 ≥20%）与 ±40% 灵敏度；
6. C_ε 等值折线坐标表（CSV）与面积；
7. 验证：解析两点度量 ↔ 通用半平面交（精确）；↔ 蒙特卡洛撒点构造（容差 1e-2）。

输出：code/outputs/R02_q2_second_point/*.csv|json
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

RUN_ID = "R02_q2_second_point"


def bearing(P, Q):
    """P 处看 Q 的方位角（°）。"""
    return math.degrees(math.atan2(Q[1] - P[1], Q[0] - P[0])) % 360.0


def worst_case_metrics(A, phi1, B, rho_grid, delta=C.DELTA_DEG, want_curve=False):
    """J_diam / J_area = max_ρ 度量；返回 (Jd, Ja, argmax_rho, n_valid, curve)。

    * 某 ρ 使交无界 ⇒ 定位失败 ⇒ ``J = ∞``（该 B 不可用）；
    * 交为空在「以真值示向度构造」下不会发生（两楔形必同含真源 S）。
    """
    c1, s1 = math.cos(math.radians(phi1)), math.sin(math.radians(phi1))
    jd = -1.0
    ja = -1.0
    argmax = None
    n_valid = 0
    unbounded = False
    curve = []
    Bx, By = B
    for rho in rho_grid:
        sx, sy = rho * c1, rho * s1
        phi2 = bearing((Bx, By), (sx, sy))
        d, a, n, bounded = G.two_wedge_metrics(A, phi1, B, phi2, delta)
        if not bounded:
            unbounded = True
        elif math.isfinite(d):
            n_valid += 1
            if d > jd:
                jd, argmax = d, rho
            if a > ja:
                ja = a
        if want_curve:
            curve.append((rho, d if bounded else float("inf"), a, n))
    if unbounded or jd < 0:
        jd = float("inf")
    if unbounded or ja < 0:
        ja = float("inf")
    if want_curve:
        return jd, ja, argmax, n_valid, curve
    return jd, ja, argmax, n_valid


def is_unimodal(vals, tol=1e-9):
    """弱单峰：存在 k 使 vals 在 [0,k] 非降、[k,n) 非增。"""
    a = np.asarray(vals, dtype=float)
    if a.size == 0 or not np.all(np.isfinite(a)):
        return False
    k = int(np.nanargmax(a))
    return bool(np.all(np.diff(a[:k + 1]) >= -tol) and np.all(np.diff(a[k:]) <= tol))


def scan_B(A, phi1, rho_grid, theta_step=1.0, r_step=25.0, r_max=3000.0, delta=C.DELTA_DEG):
    """B 极坐标网格扫描，返回 (grid_rows, Jd_array, Ja_array)。"""
    thetas = np.arange(0.0, 360.0, theta_step)
    rs = np.arange(r_step, r_max + 1e-9, r_step)
    rows = []
    n_theta, n_r = len(thetas), len(rs)
    Jd = np.full((n_theta, n_r), np.inf)
    Ja = np.full((n_theta, n_r), np.inf)
    for i, th in enumerate(thetas):
        c, s = math.cos(math.radians(th)), math.sin(math.radians(th))
        for j, r in enumerate(rs):
            B = (r * c, r * s)
            jd, ja, amax, nv = worst_case_metrics(A, phi1, B, rho_grid, delta)
            Jd[i, j], Ja[i, j] = jd, ja
            rows.append((float(th), float(r), B[0], B[1], jd, ja, amax, nv))
    return rows, Jd, Ja, thetas, rs


def calibrate_eps0(Jd_valid, cov_floor=0.10):
    """ε₀ 标定（model_handoff §2.4）。

    取**最小**的 ε，使 (a) C_ε 覆盖不少于 ``cov_floor`` 的有效网格（「有可行解」），
    且 (b) C_ε 外的平均 J ≥ 1.2·ε（劣化 ≥20%）。

    *为何需要覆盖下界*：J 分布重尾（P2 网格上 J 从 ~78 m 跨到 ~1.4×10⁵ m），
    仅按「C_ε 非空」会让 ε→J_min 退化；覆盖下界是原原则的必要补全。
    """
    v = np.sort(Jd_valid[np.isfinite(Jd_valid)])
    n = v.size
    if n == 0:
        return None
    if n < 4:
        return float(np.median(v))
    cum = np.cumsum(v)
    total = cum[-1]
    for k in range(n):
        if (k + 1) / n < cov_floor:
            continue
        comp_n = n - (k + 1)
        if comp_n <= 0:
            break
        mean_out = (total - cum[k]) / comp_n
        if mean_out >= 1.2 * v[k]:
            return float(v[k])
    return float(np.median(v))


def c_eps_contour(A, phi1, rho_grid, eps, theta_step=1.0, r_max=3000.0, r_step=25.0,
                  delta=C.DELTA_DEG):
    """C_ε 的等值折线：沿每条 θ 射线二分求 J(B)=ε 的半径（≤ 时取 r_max 或 0）。"""
    pts = []
    thetas = np.arange(0.0, 360.0, theta_step)
    for th in thetas:
        c, s = math.cos(math.radians(th)), math.sin(math.radians(th))

        def jd_at(r):
            B = (r * c, r * s)
            return worst_case_metrics(A, phi1, B, rho_grid, delta)[0]

        lo, hi = 1.0, r_max
        jlo, jhi = jd_at(lo), jd_at(hi)
        if jhi <= eps:
            pts.append((th, hi, hi * c, hi * s))
            continue
        if jlo > eps:
            pts.append((th, lo, lo * c, lo * s))
            continue
        for _ in range(40):
            mid = 0.5 * (lo + hi)
            if jd_at(mid) <= eps:
                lo = mid
            else:
                hi = mid
        r = 0.5 * (lo + hi)
        pts.append((th, r, r * c, r * s))
    return pts


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="问题2：第二检测点策略与候选区域")
    ap.add_argument("--seed", type=int, default=C.SEED)
    ap.add_argument("--phi1", type=float, default=90.0)
    ap.add_argument("--theta-step", type=float, default=1.0)
    ap.add_argument("--r-step", type=float, default=25.0)
    ap.add_argument("--fast", action="store_true", help="粗网格快速模式")
    args = ap.parse_args(argv)
    C.SEED = args.seed

    A = (0.0, 0.0)
    phi1 = args.phi1
    tstep = 2.0 if args.fast else args.theta_step
    rstep = 50.0 if args.fast else args.r_step
    rho_grid = np.linspace(C.RHO_MIN, C.RHO_MAX, C.RHO_GRID)

    print(f"[{RUN_ID}] B 网格扫描 θ步长={tstep}° r步长={rstep} m ...")
    rows, Jd, Ja, thetas, rs = scan_B(A, phi1, rho_grid, tstep, rstep, delta=C.DELTA_DEG)
    util.write_csv(util.outdir(RUN_ID) / "B_scan.csv",
                   ["theta_deg", "r_m", "Bx", "By", "J_diam", "J_area", "argmax_rho", "n_valid_rho"],
                   [{"theta_deg": util.fmt(r[0], 3), "r_m": util.fmt(r[1], 3),
                     "Bx": util.fmt(r[2], 6), "By": util.fmt(r[3], 6),
                     "J_diam": util.fmt(r[4], 6), "J_area": util.fmt(r[5], 6),
                     "argmax_rho": util.fmt(r[6], 3) if r[6] is not None else "",
                     "n_valid_rho": r[7]} for r in rows])

    # ---- 三策略 ---- #
    finite = np.isfinite(Jd)
    idx = np.unravel_index(np.argmin(np.where(finite, Jd, np.inf)), Jd.shape)
    i_a, j_a = int(idx[0]), int(idx[1])
    Jd_min = float(Jd[i_a, j_a])
    B_a = (float(thetas[i_a]), float(rs[j_a]))

    obj_b = np.where(finite, Jd + rs[None, :], np.inf)      # 等效移动距离（m）
    idx_b = np.unravel_index(np.argmin(obj_b), obj_b.shape)
    i_b, j_b = int(idx_b[0]), int(idx_b[1])
    B_b = (float(thetas[i_b]), float(rs[j_b]))

    Ja_min = float(np.min(np.where(np.isfinite(Ja), Ja, np.inf)))
    idx_amin = np.unravel_index(np.argmin(np.where(np.isfinite(Ja), Ja, np.inf)), Ja.shape)
    B_amin = (float(thetas[idx_amin[0]]), float(rs[idx_amin[1]]))

    # ---- ε₀ 标定 ---- #
    eps0 = calibrate_eps0(Jd[finite])
    inside0 = finite & (Jd <= eps0)
    area_cell = math.radians(tstep) * rstep * (rs + rstep / 2.0)   # 每格面积 ≈ dθ·r·dr
    area_grid = np.broadcast_to(area_cell[None, :], Jd.shape)
    area_C = float(np.sum(area_grid[inside0])) if eps0 else 0.0

    # P2-c：|B| 最小 s.t. J ≤ ε₀
    jc = np.where(inside0, rs[None, :], np.inf)
    idx_c = np.unravel_index(np.argmin(jc), jc.shape)
    B_c = (float(thetas[idx_c[0]]), float(rs[idx_c[1]]))

    # ---- 灵敏度 ±40% ---- #
    sens = []
    for f in (0.6, 1.0, 1.4):
        eps = eps0 * f
        ins = finite & (Jd <= eps)
        ar = float(np.sum(area_grid[ins]))
        jc2 = np.where(ins, rs[None, :], np.inf)
        ix = np.unravel_index(np.argmin(jc2), jc2.shape)
        sens.append({"eps_factor": f, "eps": eps, "C_area": ar,
                     "B_opt_r": float(rs[ix[1]]), "B_opt_theta": float(thetas[ix[0]])})

    # ---- ρ 单峰性 ---- #
    n_r = len(rs)
    uni = []
    picks = (i_a * n_r + j_a, i_b * n_r + j_b, idx_c[0] * n_r + idx_c[1])
    for (th, r, Bx, By, *_) in [rows[p] for p in picks]:
        B = (Bx, By)
        jd, ja, amax, nv, curve = worst_case_metrics(A, phi1, B, rho_grid, C.DELTA_DEG, want_curve=True)
        vals = [c[1] for c in curve]
        finite_vals = [v for v in vals if math.isfinite(v)]
        uni.append({"theta_deg": th, "r_m": r, "argmax_rho": amax, "diam_at_rho_max": jd,
                    "n_unbounded_rho": sum(1 for v in vals if not math.isfinite(v)),
                    "diam_at_rho_min": finite_vals[0] if finite_vals else None,
                    "unimodal": is_unimodal(finite_vals),
                    "curve": [(float(c[0]), util.fmt(c[1], 6)) for c in curve]})
    util.write_csv(util.outdir(RUN_ID) / "rho_unimodality.csv",
                   ["theta_deg", "r_m", "rho", "diam"],
                   [{"theta_deg": u["theta_deg"], "r_m": u["r_m"], "rho": r, "diam": d}
                    for u in uni for r, d in u["curve"]])

    # ---- C_ε 等值线 ---- #
    contour = c_eps_contour(A, phi1, rho_grid, eps0, tstep, 3000.0, rstep)
    util.write_csv(util.outdir(RUN_ID) / "C_eps_contour.csv",
                   ["theta_deg", "r_m", "x", "y"],
                   [{"theta_deg": util.fmt(p[0], 3), "r_m": util.fmt(p[1], 6),
                     "x": util.fmt(p[2], 6), "y": util.fmt(p[3], 6)} for p in contour])

    # ---- 验证 ---- #
    rng = random.Random(args.seed)
    ver = []
    # ① 解析两点度量 ↔ 通用半平面交（精确）
    max_rel = 0.0
    for _ in range(200):
        th = rng.uniform(0, 360)
        r = rng.uniform(50, 3000)
        Bx, By = r * math.cos(math.radians(th)), r * math.sin(math.radians(th))
        rho = rng.uniform(C.RHO_MIN, C.RHO_MAX)
        S = (rho * math.cos(math.radians(phi1)), rho * math.sin(math.radians(phi1)))
        p2 = bearing((Bx, By), S)
        da = G.two_wedge_metrics(A, phi1, (Bx, By), p2)[0]
        res = G.region_two_wedges(A, phi1, (Bx, By), p2)
        if math.isfinite(res["diam"]) and math.isfinite(da) and da > 0:
            max_rel = max(max_rel, abs(da - res["diam"]) / da)
    ver.append({"item": "analytic_vs_hpi", "n": 200, "max_rel_err": max_rel,
                "threshold": 1e-9, "passed": bool(max_rel < 1e-9)})
    # ② 解析 ↔ 蒙特卡洛撒点构造 D 后求 diam（容差 1e-2）
    mc_rel = 0.0
    for _ in range(30):
        th = rng.uniform(0, 360)
        r = rng.uniform(200, 2500)
        Bx, By = r * math.cos(math.radians(th)), r * math.sin(math.radians(th))
        rho = rng.uniform(400, C.RHO_MAX)
        S = (rho * math.cos(math.radians(phi1)), rho * math.sin(math.radians(phi1)))
        p2 = bearing((Bx, By), S)
        da, _, _, _, pts = G.two_wedge_metrics(A, phi1, (Bx, By), p2, want_vertices=True)
        if not math.isfinite(da) or len(pts) < 3:
            continue
        lo = np.min(np.array(pts), axis=0)
        hi = np.max(np.array(pts), axis=0)
        P = np.random.default_rng(args.seed).uniform(lo, hi, size=(1_000_000, 2))
        # 向量化楔形判定
        dl = math.radians(C.DELTA_DEG)
        ok = np.ones(len(P), bool)
        for (px, py), ang in (((0.0, 0.0), phi1), ((Bx, By), p2)):
            t = math.radians(ang)
            for sgn, aa in ((1.0, t - dl), (-1.0, t + dl)):
                ux, uy = math.cos(aa), math.sin(aa)
                cr = ux * (P[:, 1] - py) - uy * (P[:, 0] - px)
                ok &= (sgn * cr) >= 0
        if int(ok.sum()) >= 3:
            hull = G.convex_hull([tuple(p) for p in P[ok]])
            dmc = G.diameter_bruteforce(hull)
            mc_rel = max(mc_rel, abs(dmc - da) / da)
    ver.append({"item": "analytic_vs_montecarlo", "n": 30, "max_rel_err": mc_rel,
                "threshold": 1e-2, "passed": bool(mc_rel < 1e-2)})

    # ---- 汇总 ---- #
    summary = {
        "seed": args.seed, "phi1": phi1, "grid": {"theta_step": tstep, "r_step": rstep},
        "rho_grid": {"n": int(len(rho_grid)), "min": float(rho_grid[0]), "max": float(rho_grid[-1])},
        "P2a_accuracy_opt": {"theta_deg": B_a[0], "r_m": B_a[1], "J_diam": Jd_min,
                             "B_xy": [B_a[1] * math.cos(math.radians(B_a[0])),
                                      B_a[1] * math.sin(math.radians(B_a[0]))]},
        "P2b_weighted_opt": {"theta_deg": B_b[0], "r_m": B_b[1],
                             "J_diam": float(Jd[i_b, j_b]),
                             "obj_equiv_m": float(Jd[i_b, j_b] + B_b[1]),
                             "tau_move_s": B_b[1] / C.V_SPEED},
        "P2c_constrained_opt": {"theta_deg": B_c[0], "r_m": B_c[1],
                                "J_diam": float(Jd[idx_c[0], idx_c[1]]),
                                "tau_move_s": B_c[1] / C.V_SPEED},
        "J_area_min": {"theta_deg": B_amin[0], "r_m": B_amin[1], "J_area": Ja_min,
                       "conflict_with_diam": bool(B_amin != B_a)},
        "eps0": eps0, "C_eps_area": area_C,
        "sensitivity": sens,
        "rho_unimodality": uni,
        "verification": ver,
    }
    util.save_json(RUN_ID, "summary.json", summary)

    print(f"[{RUN_ID}] J_diam 最优 B: θ={B_a[0]:.1f}° r={B_a[1]:.1f} m  J_diam={Jd_min:.3f} m")
    print(f"[{RUN_ID}] P2-b 最优      : θ={B_b[0]:.1f}° r={B_b[1]:.1f} m  τ_move={B_b[1]/5:.1f} s")
    print(f"[{RUN_ID}] ε₀={eps0:.3f} m  |C_ε|={area_C:.3e} m²  单峰={[u['unimodal'] for u in uni]}")
    for v in ver:
        print(f"  {v['item']:24s} {'PASS' if v['passed'] else 'FAIL'}  (max_rel_err={v['max_rel_err']:.2e})")
    ok = all(v["passed"] for v in ver)
    print(f"[{RUN_ID}] {'全部通过' if ok else '存在未通过项'}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
