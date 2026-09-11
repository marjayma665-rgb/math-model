#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""q3_search.py —— 问题3：全向源的自动搜索、定位与清除（三段式主循环）。

对应 model_handoff.md §3.1–§3.5（P0 实现件）。功能：
* 阶段 I 覆盖式扫描：7 站位（原点 + 环半径 ρ*=1122.9 m，60° 均布）× 20 频道；
  覆盖率以 10⁵ 点数值复算（§3.5 ③，应 100%）；
* 阶段 II 交会定位：按频道聚合示向度 → D、d；``d>d_gate=40 m`` 时按 §2 追加检测点；
* 阶段 III 清除巡游：最近邻 + 2-opt 排序后逐源 ``/clear``，``near`` 直清兜底；
* 虚拟时间**审计**：由指令序列逐项复算 t_v 并与模拟器返回值比对（§3.1 逐项拆解）；
* 现实时间守卫（B-02，guard.py）：``remaining_real_duration_s`` 驱动降级；
* 蒙特卡洛基准：≥30 次固定种子重复，报告 t_v 分布（MQ-07）；
* 单源算例：交会 d ↔ 解析两点度量（偏差 <1%）。

输出：code/outputs/R03_q3_search/*.json|csv
"""
from __future__ import annotations

import argparse
import math
import random
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config as C                      # noqa: E402
import geom as G                        # noqa: E402
import util                             # noqa: E402
from guard import RealTimeGuard, VirtualGuard          # noqa: E402
from robot import LocalTransport, RobotClient          # noqa: E402
from scenario import random_scenario                   # noqa: E402
from simulator import Arena                            # noqa: E402

RUN_ID = "R03_q3_search"
D_GATE = 40.0
EXTRA_OFFSET = 425.0        # §2 第二点推荐距离（P2-b 最优 r）
DRIVE_STEP = 20.0           # 驱近步长
MAX_DRIVE_STEPS = 60


# --------------------------------------------------------------------------- #
# 站位与覆盖
# --------------------------------------------------------------------------- #
def plan_stations(rho=C.STATION_RHO, n_ring=6, rot_deg=0.0):
    st = [(0.0, 0.0)]
    for k in range(n_ring):
        th = math.radians(rot_deg + 360.0 * k / n_ring)
        st.append((rho * math.cos(th), rho * math.sin(th)))
    return st


def coverage_verify(stations, n=100_000, seed=C.SEED, r_min=C.R_MIN, area_r=C.AREA_RADIUS):
    rng = np.random.default_rng(seed)
    r = area_r * np.sqrt(rng.random(n))
    th = rng.uniform(0.0, 2.0 * np.pi, n)
    P = np.column_stack([r * np.cos(th), r * np.sin(th)])
    S = np.asarray(stations, dtype=float)
    d = np.sqrt(((P[:, None, :] - S[None, :, :]) ** 2).sum(-1)).min(axis=1)
    fail = d > r_min
    return {"n": int(n), "r_min": r_min, "area_r": area_r,
            "pass_rate": float(1.0 - fail.mean()), "n_fail": int(fail.sum()),
            "max_nearest_dist": float(d.max()), "passed": bool(fail.sum() == 0)}


def rho_star_solve(area_r=C.AREA_RADIUS, r_min=C.R_MIN, half_deg=30.0):
    """解 1800²+ρ²-2·1800·ρ·cos30° = R_min² 的小根。"""
    ca = math.cos(math.radians(half_deg))
    b = 2.0 * area_r * ca
    c = area_r ** 2 - r_min ** 2
    disc = b * b - 4.0 * c
    return (b - math.sqrt(disc)) / 2.0


def gate_criterion_report(rho_max=C.RHO_MAX, r_clr=C.CLEAR_R, delta=C.DELTA_DEG, seed=C.SEED):
    """§3.2 清除门限判据的 S4 数值复核（对应 P1：V09 / V10 / V41）。

    **正确判据**：源必落在 ``D ⊆ MEC(center, R*)`` 内，故「在定位点直接 ``/clear``
    必成功」的充要条件是 ``R* ≤ r_clr``；由 Jung 定理给出**保守充分**条件
    ``d ≤ √3·r_clr``（≈34.64 m）。旧稿的 ``d ≤ 2·r_clr`` 把 ``R* = d/2`` 当作恒等，
    仅在 ``D`` 退化为线段时成立，**已弃用**。

    数值复核（ρ=ρ_max 处）：
    * 两站交会（β=90°）的 ``R*`` 恒 ``> r_clr``（下界 ≈ ρδ_rad≈26.2 m）⇒ **两站不足**；
    * 至少 3 个检测点、且**环绕**于源附近较小半径（逼近后 ≤600 m）方可使 ``R* ≤ r_clr``；
    * 校验 Jung 界 ``R* ≤ d/√3``（等价 ``d ≥ √3·R*``）。
    """
    S = (rho_max, 0.0)

    def measure(stations):
        obs = [((px, py), math.degrees(math.atan2(S[1] - py, S[0] - px)) % 360.0)
               for px, py in stations]
        res = G.region_from_bearings([p for p, _ in obs], [f for _, f in obs], delta=delta)
        if res["is_empty"] or not res["is_bounded"]:
            return None
        d, _ = G.diameter_pair(res["D"])
        _c, r_star = G.mec_center(res["D"], random.Random(seed))
        return d, r_star

    def ring(radius, n, rot=0.0):
        return [(rho_max + radius * math.cos(math.radians(rot + 360.0 * k / n)),
                 radius * math.sin(math.radians(rot + 360.0 * k / n))) for k in range(n)]

    cases = {
        "two_station_perp_90": [(0.0, 0.0), (rho_max, -rho_max)],
        "ring4_r600": ring(600.0, 4),
        "ring6_r500": ring(500.0, 6),
    }
    rep = {}
    for name, st in cases.items():
        m = measure(st)
        rep[name] = ({"d": None, "r_star": None, "r_star_le_r_clr": False} if m is None
                     else {"d": m[0], "r_star": m[1],
                           "r_star_le_r_clr": bool(m[1] <= r_clr)})
    d_gate = math.sqrt(3.0) * r_clr
    rep["checks"] = {
        "d_gate_sqrt3_r_clr": d_gate,
        "r_clr": r_clr,
        "two_station_insufficient": not rep["two_station_perp_90"]["r_star_le_r_clr"],
        "surrounding_stations_sufficient": rep["ring4_r600"]["r_star_le_r_clr"],
        "jung_bound_holds": all(
            v["d"] is None or v["d"] + 1e-9 >= math.sqrt(3.0) * v["r_star"]
            for k, v in rep.items() if k != "checks"),
    }
    ck = rep["checks"]
    rep["passed"] = bool(ck["two_station_insufficient"] and ck["surrounding_stations_sufficient"]
                         and ck["jung_bound_holds"])
    return rep


# --------------------------------------------------------------------------- #
# 虚拟时间审计（逐项复算 §3.1）
# --------------------------------------------------------------------------- #
def audit_virtual_time(trace, speed=C.V_SPEED, meas=5.0, switch=1.0, loc=3.0, clr=2.0):
    t = 0.0
    pos = (0.0, 0.0)
    cm = 1
    for entry in trace:
        kind = entry[0]
        if kind == "measure":
            _, (x, y), ch, out = entry
            t += math.hypot(x - pos[0], y - pos[1]) / speed
            t += switch if ch != cm else 0.0
            t += meas
            pos, cm = (x, y), ch
        elif kind == "clear":
            _, (x, y), ch, out = entry
            t += math.hypot(x - pos[0], y - pos[1]) / speed
            t += (loc + clr) if out.get("clear_result") == "success" else loc
            pos = (x, y)
    return t


# --------------------------------------------------------------------------- #
# 定位
# --------------------------------------------------------------------------- #
def solve_region(obs, delta=C.DELTA_DEG):
    """由 (点, 示向度) 列表求 D、直径 d、估计位置（MEC 圆心）与搜捕半径 R*。"""
    pts = [o[0] for o in obs]
    phis = [o[1] for o in obs]
    res = G.region_from_bearings(pts, phis, delta=delta)
    if res["is_empty"] or not res["is_bounded"]:
        return res, float("inf"), None, float("inf")
    poly = res["D"]
    d, _ = G.diameter_pair(poly)
    ctr, r_star = G.mec_center(poly, random.Random(0))
    return res, d, ctr, r_star


def tsp_order(points, start=(0.0, 0.0)):
    """最近邻 + 2-opt（返回下标序）。"""
    n = len(points)
    if n <= 1:
        return list(range(n))
    pts = [tuple(p) for p in points]
    unvisited = set(range(n))
    cur = start
    order = []
    while unvisited:
        nxt = min(unvisited, key=lambda i: math.dist(cur, pts[i]))
        order.append(nxt)
        unvisited.discard(nxt)
        cur = pts[nxt]

    def length(seq):
        tot = math.dist(start, pts[seq[0]])
        for a, b in zip(seq, seq[1:]):
            tot += math.dist(pts[a], pts[b])
        return tot

    improved = True
    while improved:
        improved = False
        for i in range(n - 1):
            for j in range(i + 1, n):
                seq = order[:i] + order[i:j + 1][::-1] + order[j + 1:]
                if length(seq) < length(order) - 1e-9:
                    order = seq
                    improved = True
    return order


def clear_source(rc, channel, center, r_search, max_steps=MAX_DRIVE_STEPS):
    """在已知 ``center``（D 的 MEC 圆心）附近清除该频道源（返回 (ok, steps)）。

    **关键事实**：``/clear`` 只要求距离 ≤20 m（**不受定向源覆盖角限制**），
    而源必落在 ``center`` 的 ``r_search = R*`` 邻域内（源 ∈ D ⊆ MEC）。
    故策略为：

    1. 先在 ``center`` 直清（``r_search ≤ 20`` 时必成）；
    2. 否则用 ``/measure`` 取示向度、几何递减步长逼近，沿途尝试 ``/clear``；
    3. 仍失败（定向源背向盲区、measure 恒 ``no_signal``）→ 在中心邻域做
       **步距 12 m 的螺旋** ``/clear`` 扫描（半径覆盖 ``r_search+12``）；
    4. 仍失败则放弃并计入 ``fail_channels``。
    """
    c0 = (float(center[0]), float(center[1]))
    tries = 0
    cl = rc.clear(c0[0], c0[1], channel)
    tries += 1
    if cl.get("clear_result") == "success":
        return True, tries

    cur, step = c0, max(5.0, min(r_search if math.isfinite(r_search) else 40.0, 40.0))
    for _ in range(max_steps):
        r = rc.measure(cur[0], cur[1], channel)
        if r.get("measure_result") != "direction":
            break
        th = math.radians(float(r["svd_deg"]))
        cur = (cur[0] + step * math.cos(th), cur[1] + step * math.sin(th))
        cl = rc.clear(cur[0], cur[1], channel)
        tries += 1
        if cl.get("clear_result") == "success":
            return True, tries
        step = max(1.0, step * 0.7)

    r_max = (r_search if math.isfinite(r_search) else 40.0) + 12.0
    k = 1
    while 12.0 * k <= min(r_max, 48.0):
        rr, n = 12.0 * k, 6 * k
        for j in range(n):
            a = 2.0 * math.pi * j / n
            p = (c0[0] + rr * math.cos(a), c0[1] + rr * math.sin(a))
            cl = rc.clear(p[0], p[1], channel)
            tries += 1
            if cl.get("clear_result") == "success":
                return True, tries
        k += 1
    return False, tries


# --------------------------------------------------------------------------- #
# 单次演练
# --------------------------------------------------------------------------- #
def run_episode(sources, seed=C.SEED, stations=None, remaining_real=None,
                max_extra=2, degrade_at=None, verbose=False):
    arena = Arena(sources, seed=seed)
    rc = RobotClient(LocalTransport(arena), "team")
    ent = rc.enter()
    budget = remaining_real if remaining_real is not None else ent.get("remaining_real_duration_s", 1200)
    guard = RealTimeGuard(budget)
    vguard = VirtualGuard(ent.get("max_virtual_duration_s", 360000.0))
    stations = stations or plan_stations()
    trace_before = len(arena.trace)

    obs = {c: [] for c in range(1, 21)}
    near_pos = {}
    degraded = False

    # ---- 阶段 I：覆盖式扫描 ---- #
    n_meas = 0
    for pi, p in enumerate(stations):
        avg_real = guard.elapsed() / max(1, n_meas)
        est_real = avg_real * 20.0 * (len(stations) - pi)
        est_virt = 119.0 * (len(stations) - pi)
        if guard.check(est_loop_s=est_real, tag=f"station{pi}") or vguard.need_degrade(rc.virtual_time_s, est_virt) \
                or (degrade_at is not None and pi >= degrade_at):
            degraded = True
            break
        for c in range(1, 21):
            r = rc.measure(p[0], p[1], c)
            n_meas += 1
            mr = r.get("measure_result")
            if mr == "direction":
                obs[c].append((p, float(r["svd_deg"])))
            elif mr == "near":
                near_pos[c] = p

    # ---- 阶段 II：交会定位（含第二点追加） ---- #
    targets = {}
    r_search = {}
    locate_info = {}
    for c in range(1, 21):
        if c in near_pos:
            targets[c] = near_pos[c]
            r_search[c] = 0.0
            locate_info[c] = {"d": 0.0, "n_obs": 0, "n_extra": -1, "source": "near",
                              "r_star": 0.0}
            continue
        O = obs[c]
        if not O:
            continue
        adds = 0
        res, d, ctr, r_star = solve_region(O)
        while (not math.isfinite(d) or d > D_GATE) and adds < max_extra and not degraded:
            base, phi = O[-1]
            ang = math.radians(phi + 90.0)
            q = (base[0] + EXTRA_OFFSET * math.cos(ang), base[1] + EXTRA_OFFSET * math.sin(ang))
            r = rc.measure(q[0], q[1], c)
            mr = r.get("measure_result")
            if mr == "direction":
                O.append((q, float(r["svd_deg"])))
            elif mr == "near":
                targets[c] = q
                r_search[c] = 0.0
                locate_info[c] = {"d": 0.0, "n_obs": len(O), "n_extra": adds + 1,
                                  "source": "near", "r_star": 0.0}
                break
            else:
                break
            adds += 1
            res, d, ctr, r_star = solve_region(O)
        if c not in targets:
            targets[c] = ctr if ctr is not None else O[0][0]
            r_search[c] = r_star if math.isfinite(r_star) else 600.0
            locate_info[c] = {"d": d if math.isfinite(d) else None, "n_obs": len(O),
                              "n_extra": adds, "source": "intersection",
                              "r_star": r_star if math.isfinite(r_star) else None}

    # ---- 阶段 III：清除巡游 ---- #
    tgt_ids = sorted(targets)
    order = tsp_order([targets[c] for c in tgt_ids])
    seq = [tgt_ids[i] for i in order]
    if degraded:      # 降级：就近优先，不再追求最优巡游
        seq.sort(key=lambda c: math.dist((0.0, 0.0), targets[c]))
    cleared_channels = []
    fail_channels = []
    for ci, c in enumerate(seq):
        # 若阶段 I/II 中该频道已被近距直清，跳过
        s = arena._by_channel(c)
        if s is not None and s.cleared:
            cleared_channels.append(c)
            continue
        avg_real = guard.elapsed() / max(1, n_meas)
        if guard.check(est_loop_s=avg_real * 4.0 * (len(seq) - ci), tag=f"clear{c}"):
            degraded = True
        ok, steps = clear_source(rc, c, targets[c], r_search.get(c, 40.0))
        (cleared_channels if ok else fail_channels).append(c)

    rc.exit()
    trace = arena.trace[trace_before:]
    vt_audit = audit_virtual_time(trace)
    vt_sim = arena.vt
    n_cleared = arena.n_cleared()
    detected = sorted({c for c in range(1, 21) if obs[c]}) + sorted(near_pos)
    return {
        "seed": seed, "n_sources": len(sources), "degraded": degraded,
        "n_cleared": n_cleared, "clear_ratio": n_cleared / max(1, len(sources)),
        "t_v_total": vt_sim, "t_v_audit": vt_audit, "audit_abs_diff": abs(vt_sim - vt_audit),
        "t_v_avg": vt_sim / max(1, n_cleared),
        "n_requests": len(trace), "t_real_program_s": guard.elapsed(),
        "guard": guard.summary(),
        "cleared_channels": cleared_channels, "fail_channels": fail_channels,
        "detected_channels": sorted(set(detected)),
        "n_stations": len(stations),
        "locate_info": {str(k): v for k, v in locate_info.items()},
        "trace": trace,
    }


# --------------------------------------------------------------------------- #
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="问题3：三段式搜索/定位/清除")
    ap.add_argument("--seed", type=int, default=C.SEED)
    ap.add_argument("--n", type=int, default=16)
    ap.add_argument("--repeats", type=int, default=30)
    ap.add_argument("--cov-points", type=int, default=100_000)
    args = ap.parse_args(argv)
    C.SEED = args.seed
    out = util.outdir(RUN_ID)
    summary = {"seed": args.seed, "n_sources": args.n, "repeats": args.repeats}

    # ---- 站位与覆盖 ---- #
    rho_star = rho_star_solve()
    stations = plan_stations()
    cov = coverage_verify(stations, n=args.cov_points, seed=args.seed)
    summary["rho_star"] = rho_star
    summary["rho_star_config"] = C.STATION_RHO
    summary["stations"] = [[float(x), float(y)] for x, y in stations]
    summary["coverage"] = cov
    print(f"[{RUN_ID}] ρ*={rho_star:.4f} m（配置 {C.STATION_RHO}）  覆盖率={cov['pass_rate']:.6f}  "
          f"未覆盖点={cov['n_fail']}  最远最近距离={cov['max_nearest_dist']:.3f} m")

    # ---- 单源解析比对 ---- #
    srcs1 = random_scenario(1, args.seed + 1)
    src = srcs1[0]
    A = (0.0, 0.0)
    B = (stations[3][0], stations[3][1])
    f1 = math.degrees(math.atan2(src.y - A[1], src.x - A[0])) % 360.0
    f2 = math.degrees(math.atan2(src.y - B[1], src.x - B[0])) % 360.0
    res_hpi, d_hpi, _, _ = solve_region([(A, f1), (B, f2)])
    d_ana = G.two_wedge_metrics(A, f1, B, f2)[0]
    rel = abs(d_hpi - d_ana) / d_ana if math.isfinite(d_ana) and d_ana > 0 else float("nan")
    analytic = {"source": [src.x, src.y], "A": list(A), "B": list(B),
                "d_hpi": d_hpi, "d_analytic": d_ana, "rel_err": rel,
                "threshold": 0.01, "passed": bool(rel < 0.01)}
    summary["analytic_two_station"] = analytic
    print(f"[{RUN_ID}] 单源算例 d_hpi={d_hpi:.6f} d_analytic={d_ana:.6f} rel={rel:.2e} "
          f"{'PASS' if analytic['passed'] else 'FAIL'}")

    # ---- 清除门限判据复核（V09/V10/V41） ---- #
    gate = gate_criterion_report()
    summary["gate_criterion"] = gate
    g2 = gate["two_station_perp_90"]
    g4 = gate["ring4_r600"]
    print(f"[{RUN_ID}] 清除门限判据：d_gate=√3·r_clr={gate['checks']['d_gate_sqrt3_r_clr']:.3f} m；"
          f"两站 R*={g2['r_star']:.3f}（{'达标' if g2['r_star_le_r_clr'] else '不足'}）；"
          f"环4@600 R*={g4['r_star']:.3f}（{'达标' if g4['r_star_le_r_clr'] else '不足'}）"
          f"  {'PASS' if gate['passed'] else 'FAIL'}")

    # ---- 单次完整演练 ---- #
    sources = random_scenario(args.n, args.seed + 100)
    ep = run_episode(sources, seed=args.seed, stations=stations)
    summary["episode"] = {k: v for k, v in ep.items() if k != "trace"}
    util.write_csv(out / "episode_trace.csv",
                   ["step", "kind", "x", "y", "channel", "result"],
                   [{"step": i,
                     "kind": t[0],
                     "x": util.fmt(t[1][0], 3) if t[1] else "",
                     "y": util.fmt(t[1][1], 3) if t[1] else "",
                     "channel": t[2] if t[2] is not None else "",
                     "result": (t[3].get("measure_result") or t[3].get("clear_result")
                                or t[3].get("exit_reason") or "")}
                    for i, t in enumerate(ep["trace"])])
    print(f"[{RUN_ID}] 单次演练：清除 {ep['n_cleared']}/{ep['n_sources']}  t_v={ep['t_v_total']:.1f} s  "
          f"审计差={ep['audit_abs_diff']:.3e}  请求={ep['n_requests']}  t_real={ep['t_real_program_s']:.3f} s  "
          f"降级={ep['degraded']}")

    # ---- 现实守卫降级演示（B-02） ---- #
    ep_deg = run_episode(sources, seed=args.seed, stations=stations, degrade_at=2)
    summary["guard_demo"] = {k: v for k, v in ep_deg.items() if k != "trace"}
    summary["guard_demo"]["triggered"] = bool(ep_deg["degraded"])
    summary["guard_demo"]["n_cleared_partial_lt_full"] = bool(ep_deg["n_cleared"] < ep["n_cleared"])
    print(f"[{RUN_ID}] 守卫演示：扫描 2 站位后强制降级 ⇒ 降级={ep_deg['degraded']}  "
          f"清除 {ep_deg['n_cleared']}/{ep_deg['n_sources']}（< 满预算 {ep['n_cleared']}）")

    # ---- 蒙特卡洛基准 ---- #
    rng = random.Random(args.seed)
    tv, cr, req = [], [], []
    for k in range(args.repeats):
        s = random_scenario(args.n, args.seed + 1000 + k)
        e = run_episode(s, seed=args.seed + k, stations=stations)
        tv.append(e["t_v_total"])
        cr.append(e["clear_ratio"])
        req.append(e["n_requests"])
    tv_arr = np.array(tv)
    mc = {"repeats": args.repeats, "n_sources": args.n,
          "t_v_mean": float(tv_arr.mean()), "t_v_std": float(tv_arr.std(ddof=1)),
          "t_v_min": float(tv_arr.min()), "t_v_max": float(tv_arr.max()),
          "t_v_p50": float(np.percentile(tv_arr, 50)), "t_v_p95": float(np.percentile(tv_arr, 95)),
          "clear_ratio_mean": float(np.mean(cr)), "requests_mean": float(np.mean(req)),
          "t_v_all": [float(x) for x in tv_arr]}
    summary["monte_carlo"] = mc
    print(f"[{RUN_ID}] 蒙卡 {args.repeats} 次：t_v 均值={mc['t_v_mean']:.1f} ± {mc['t_v_std']:.1f} s  "
          f"P95={mc['t_v_p95']:.1f} s  清除率={mc['clear_ratio_mean']:.4f}")

    util.save_json(RUN_ID, "summary.json", summary)
    ok = (cov["passed"] and analytic["passed"] and gate["passed"]
          and ep["audit_abs_diff"] < 1e-6 and ep["clear_ratio"] == 1.0
          and ep_deg["degraded"] and ep_deg["n_cleared"] < ep["n_cleared"]
          and mc["clear_ratio_mean"] >= 0.999)
    print(f"[{RUN_ID}] {'全部通过' if ok else '存在未通过项'}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
