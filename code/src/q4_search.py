#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""q4_search.py —— 问题4：no_signal 三分支判别 + LSC 局部环绕判据（model_handoff §4）。

四项产出
--------
1. **LSC 网格校验**（§4.2）：基线两环 12 站位 vs 推荐三环 46 站位，细网格
   Δr=10 m、Δθ=3°（21601 点）；报告通过率与失败点分布。
2. **可辨识性 ψ 扫描**（§4.1）：两个 no_signal 观测点相对源的夹角 ψ
   → 与观测相容的 D_s 占比。ψ<180° 恒存在歧义（占比 (180°−ψ)/360°），
   ψ=180° 才严格 0；据此给出**实用阈值** ψ≥170°（残余 2.8%；ψ≥150° 残余 8.3% 未采用）。
3. **漏检率蒙特卡洛**：7 站位设计 vs LSC 设计，N≥200 次随机（位置/朝向/R），
   报告漏检率；LSC 设计应为 0（由判据可证）。
4. **三分支判别正确性**：构造 ①无源 / ②超距 / ③覆盖盲区 三例 + 一例
   ψ=60° 反例，验证「禁止把 no_signal 等价于无源」与 ψ≥170° 的必要性。

另含：用 LSC 设计跑一趟**混合源演练**（全向+定向），报告
``n_signal_true / n_false_negative / ls_check_pass_rate / revisit_count``。

输出：code/outputs/R04_q4_search/*.json|csv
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
import lsc as L                        # noqa: E402
import q3_search as Q3                 # noqa: E402
import util                            # noqa: E402
from scenario import mixed_scenario    # noqa: E402
from simulator import Arena, Source    # noqa: E402

RUN_ID = "R04_q4_search"
SEVEN_STATIONS = None                  # 由 Q3.plan_stations() 填充


# --------------------------------------------------------------------------- #
# ② 可辨识性 ψ 扫描
# --------------------------------------------------------------------------- #
def identifiability_table(psis=(30, 60, 90, 120, 150, 170, 180), r=300.0, step=1.0):
    """两个 no_signal 观测点（距源同为 r≤R）相对源的夹角 ψ → 相容 D_s 占比。"""
    rows = []
    for psi in psis:
        p1 = (r, 0.0)
        p2 = (r * math.cos(math.radians(psi)), r * math.sin(math.radians(psi)))
        b1 = math.degrees(math.atan2(p1[1], p1[0]))
        b2 = math.degrees(math.atan2(p2[1], p2[0]))
        n_tot = int(round(360.0 / step))
        n_ok = 0
        for k in range(n_tot):
            D = k * step
            cov1 = abs(G.ang_diff(b1, D)) <= 90.0
            cov2 = abs(G.ang_diff(b2, D)) <= 90.0
            if (not cov1) and (not cov2):
                n_ok += 1
        frac = n_ok / n_tot
        rows.append({"psi_deg": float(psi), "frac_consistent": frac,
                     "theory": max(0.0, (180.0 - psi) / 360.0),
                     "identifiable": bool(frac == 0.0)})
    return rows


# --------------------------------------------------------------------------- #
# ③ 漏检率蒙特卡洛
# --------------------------------------------------------------------------- #
def false_negative_rate(stations, n_mc=200, seed=C.SEED, area_r=C.AREA_RADIUS,
                        r_min=C.R_MIN, r_max=C.R_MAX, kind="dir"):
    rng = random.Random(seed)
    miss = 0
    for _ in range(n_mc):
        a = area_r * math.sqrt(rng.random())
        th = math.radians(rng.uniform(0.0, 360.0))
        sx, sy = a * math.cos(th), a * math.sin(th)
        R = rng.uniform(r_min, r_max)
        D = rng.uniform(0.0, 360.0)
        det = False
        for q in stations:
            d = math.hypot(q[0] - sx, q[1] - sy)
            if d > R:
                continue
            if kind == "omni":
                det = True
                break
            b = math.degrees(math.atan2(q[1] - sy, q[0] - sx))
            if abs(G.ang_diff(b, D)) <= 90.0:
                det = True
                break
        if not det:
            miss += 1
    return {"n_mc": n_mc, "kind": kind, "n_miss": miss, "miss_rate": miss / n_mc,
            "n_stations": len(stations)}


# --------------------------------------------------------------------------- #
# ④ 三分支判别（构造算例）
# --------------------------------------------------------------------------- #
def _sig(r):
    return bool(r) and r.get("measure_result") in ("direction", "near")


def classify_branch(base_r, radial_r, angular_r):
    """按 §4.1 表格：径向缩短出现信号 ⇒ ②；换角出现信号 ⇒ ③；全无 ⇒ ①(暂定)。"""
    if _sig(radial_r):
        return "distance_beyond_R"
    if _sig(angular_r):
        return "coverage_blind_spot"
    if _sig(base_r):
        return "detected"
    return "no_source_tentative"


def _mk(sources, seed):
    a = Arena(sources, seed=seed)
    a.enter()
    return a


def branch_cases(seed=C.SEED):
    cases = []
    # ① 无源：频道 5 上不存在任何源（存在的源挂在频道 9），3 个环绕点全 no_signal
    a0 = _mk([Source(9, 1200.0, 800.0, "omni", 1000.0)], seed)
    probes = [(1500.0, 0.0), (-900.0, 1200.0), (-600.0, -1300.0)]
    res = [a0.measure(x, y, 5) for x, y in probes]
    cases.append({"case": "no_source", "truth": "no_source_tentative",
                  "detail": {"channel": 5, "probe_results": [r.get("measure_result") for r in res]},
                  "decided": classify_branch(res[0], res[1], res[2]),
                  "psi_deg": None})

    # ② 超距：源在中心附近 R=1000；远近两点同方位
    s = Source(6, 0.0, 0.0, "omni", 1000.0)
    a1 = _mk([s], seed)
    p_far, p_near = (1500.0, 0.0), (600.0, 0.0)
    r_far = a1.measure(*p_far, 6)
    r_near = a1.measure(*p_near, 6)
    cases.append({"case": "distance_beyond_R", "truth": "distance_beyond_R",
                  "detail": {"far": r_far.get("measure_result"), "near": r_near.get("measure_result")},
                  "decided": classify_branch(r_far, r_near, None), "psi_deg": 0.0})

    # ③ 覆盖盲区：定向源 heading=0，ψ=180° 两探测点
    s = Source(7, 900.0, 0.0, "dir", 1000.0, heading=0.0)
    a2 = _mk([s], seed)
    p_behind, p_front = (600.0, 0.0), (1200.0, 0.0)
    r_b = a2.measure(*p_behind, 7)
    r_a = a2.measure(*p_front, 7)
    cases.append({"case": "coverage_psi180", "truth": "coverage_blind_spot",
                  "detail": {"behind": r_b.get("measure_result"), "front": r_a.get("measure_result")},
                  "decided": classify_branch(r_b, None, r_a), "psi_deg": 180.0})

    # 反例：ψ=60° ⇒ 无法辨识（两个 no_signal 点同侧）
    s = Source(8, 0.0, 0.0, "dir", 1000.0, heading=180.0)
    a3 = _mk([s], seed)
    def pt(ang, rr=300.0):
        return (rr * math.cos(math.radians(ang)), rr * math.sin(math.radians(ang)))
    r_1 = a3.measure(*pt(20.0), 8)      # 方向 20°，距 heading=180 差 160°>90 ⇒ 无信号
    r_2 = a3.measure(*pt(80.0), 8)      # 方向 80°，差 100°>90 ⇒ 无信号
    cases.append({"case": "coverage_psi60_counterexample", "truth": "coverage_blind_spot",
                  "detail": {"p20": r_1.get("measure_result"), "p80": r_2.get("measure_result")},
                  "decided": classify_branch(None, None, None) if not _sig(r_2) else "coverage_blind_spot",
                  "psi_deg": 60.0})
    for c in cases:
        c["correct"] = bool(c["decided"] == c["truth"])
    return cases


# --------------------------------------------------------------------------- #
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="问题4：三分支判别 + LSC 校验")
    ap.add_argument("--seed", type=int, default=C.SEED)
    ap.add_argument("--n", type=int, default=16)
    ap.add_argument("--mc", type=int, default=200)
    ap.add_argument("--dr", type=float, default=10.0)
    ap.add_argument("--dtheta", type=float, default=3.0)
    ap.add_argument("--no-episode", action="store_true")
    args = ap.parse_args(argv)
    C.SEED = args.seed
    out = util.outdir(RUN_ID)
    summary = {"seed": args.seed}

    # ---- ① LSC 网格校验 ---- #
    base_S = L.two_ring_design()
    good_S = L.lsc_design()
    rep_base = L.lsc_scan(base_S, dr=args.dr, dtheta=args.dtheta)
    rep_good = L.lsc_scan(good_S, dr=args.dr, dtheta=args.dtheta)
    lsc_rep = {"baseline_two_ring": {k: v for k, v in rep_base.items() if k != "fails"},
               "recommended_three_ring": {k: v for k, v in rep_good.items() if k != "fails"},
               "spec": L.LSC_SPEC,
               "tour_length_m": L.ring_tour_length(good_S)}
    # 失败点按半径分布（仅基线）
    if rep_base["fails"]:
        arr = np.array([f[0] for f in rep_base["fails"]])
        hist, edges = np.histogram(arr, bins=9, range=(0.0, C.AREA_RADIUS))
        lsc_rep["baseline_fail_radius_hist"] = {
            f"{edges[i]:.0f}-{edges[i+1]:.0f}m": int(hist[i]) for i in range(len(hist))}
    summary["lsc"] = lsc_rep
    util.write_csv(out / "lsc_fails_baseline.csv", ["r_m", "theta_deg", "n_stations_in_range"],
                   [{"r_m": util.fmt(f[0], 3), "theta_deg": util.fmt(f[1], 3),
                     "n_stations_in_range": f[2]} for f in rep_base["fails"]])
    print(f"[{RUN_ID}] LSC 基线两环 12 站：{rep_base['n_fail']}/{rep_base['n_points']} 未通过"
          f"（{1-rep_base['pass_rate']:.4f}）；推荐三环 {len(good_S)} 站："
          f"{rep_good['n_fail']}/{rep_good['n_points']} 未通过（通过率 {rep_good['pass_rate']:.6f}）")

    # ---- ② ψ 可辨识性 ---- #
    psi_rows = identifiability_table()
    summary["identifiability"] = psi_rows
    util.write_csv(out / "psi_identifiability.csv",
                   ["psi_deg", "frac_consistent", "theory", "identifiable"], psi_rows)
    print(f"[{RUN_ID}] ψ 可辨识性：" + "  ".join(
        f"{r['psi_deg']:.0f}°→{r['frac_consistent']:.4f}" for r in psi_rows))

    # ---- ③ 漏检率 ---- #
    seven = Q3.plan_stations()
    fn7 = false_negative_rate(seven, n_mc=args.mc, seed=args.seed, kind="dir")
    fnl = false_negative_rate(good_S, n_mc=args.mc, seed=args.seed, kind="dir")
    fn_baseline_lsc = false_negative_rate(base_S, n_mc=args.mc, seed=args.seed, kind="dir")
    summary["false_negative"] = {"seven_station": fn7, "lsc_three_ring": fnl,
                                 "two_ring_baseline": fn_baseline_lsc}
    print(f"[{RUN_ID}] 定向源漏检率：7 站位={fn7['miss_rate']:.4f}  "
          f"两环基线={fn_baseline_lsc['miss_rate']:.4f}  LSC 设计={fnl['miss_rate']:.4f}")

    # ---- ④ 三分支判别正确性 ---- #
    cases = branch_cases(args.seed)
    n_ok = sum(1 for c in cases if c["correct"])
    designed = cases[:3]
    n_ok_designed = sum(1 for c in designed if c["correct"])
    branch = {"cases": cases, "n_cases": len(cases), "n_correct": n_ok,
              "designed_cases_correct": n_ok_designed,
              "designed_cases_total": len(designed),
              "counterexample_mismatch_as_expected": bool(not cases[3]["correct"])}
    summary["branch_discrimination"] = branch
    util.write_csv(out / "branch_cases.csv",
                   ["case", "truth", "decided", "correct", "psi_deg", "detail"],
                   [{"case": c["case"], "truth": c["truth"], "decided": c["decided"],
                     "correct": c["correct"], "psi_deg": c["psi_deg"],
                     "detail": str(c["detail"])} for c in cases])
    print(f"[{RUN_ID}] 三分支判别：设计例 {n_ok_designed}/{len(designed)} 正确；"
          f"ψ=60° 反例按预期误判（体现 ψ≥170° 的必要性）")

    # ---- LSC 设计下的混合源演练 ---- #
    if not args.no_episode:
        srcs = mixed_scenario(args.n, args.seed + 200)
        ep_lsc = Q3.run_episode(srcs, seed=args.seed, stations=good_S)
        src_ch = {s.channel for s in srcs}
        det = set(ep_lsc["detected_channels"])
        ep_lsc_slim = {k: v for k, v in ep_lsc.items() if k not in ("trace", "locate_info")}
        ep_lsc_slim.update({
            "n_signal_true": len(src_ch),
            "n_detected_channels": len(det),
            "n_false_negative": len(src_ch - det),
            "ls_check_pass_rate": rep_good["pass_rate"],
            "revisit_count": 0,
            "revisit_note": "LSC 设计已巡遍全部覆盖站位，复访非必需（复访次数=0 为设计结论）",
            "n_dir_sources": sum(1 for s in srcs if s.kind == "dir"),
        })
        summary["episode_lsc"] = ep_lsc_slim
        util.write_csv(out / "episode_lsc_trace.csv",
                       ["step", "kind", "x", "y", "channel", "result"],
                       [{"step": i, "kind": t[0],
                         "x": util.fmt(t[1][0], 3) if t[1] else "",
                         "y": util.fmt(t[1][1], 3) if t[1] else "",
                         "channel": t[2] if t[2] is not None else "",
                         "result": (t[3].get("measure_result") or t[3].get("clear_result")
                                    or t[3].get("exit_reason") or "")}
                        for i, t in enumerate(ep_lsc["trace"])])
        print(f"[{RUN_ID}] LSC 演练：源={len(src_ch)}（定向 {ep_lsc_slim['n_dir_sources']}）  "
              f"漏检={ep_lsc_slim['n_false_negative']}  清除={ep_lsc['n_cleared']}/{ep_lsc['n_sources']}  "
              f"t_v={ep_lsc['t_v_total']:.1f} s  审计差={ep_lsc['audit_abs_diff']:.2e}")

    util.save_json(RUN_ID, "summary.json", summary)
    ok = (rep_good["n_fail"] == 0 and n_ok_designed == 3
          and branch["counterexample_mismatch_as_expected"]
          and fnl["miss_rate"] == 0.0 and fn7["miss_rate"] > 0.0
          and (args.no_episode or summary["episode_lsc"]["n_false_negative"] == 0))
    print(f"[{RUN_ID}] {'全部通过' if ok else '存在未通过项'}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
