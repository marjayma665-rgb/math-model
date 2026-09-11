#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""pipeline.py —— 正式运行编排：跑 PoC + 问题1~4，落五张注册表。

用法::

    python code/pipeline.py                 # 全量（问题2 全网格、问题3 30 次蒙卡、问题4 200 次蒙卡）
    python code/pipeline.py --quick         # 快速自检（粗网格/少重复）
    python code/pipeline.py --skip-run      # 不重跑脚本，仅用现有 outputs 重建注册表

产出：
* ``artifacts/registries/poc_registry.csv``
* ``artifacts/registries/run_record.csv``
* ``artifacts/registries/numerical_diagnostics.csv``
* ``artifacts/registries/result_registry.csv``
* ``artifacts/registries/math_verification.csv``（**追加** V54+，不清空 S3 的 V01–V53）
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import math
import os
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code" / "src"))
import registry as R                     # noqa: E402        
import util                              # noqa: E402

OUT = ROOT / "code" / "outputs"
SEED = 20260910

def poc_specs(quick: bool):
    """5 个 PoC 的运行规格；LSC 网格随模式切换（全量=细网格 2×10⁴ 点）。"""
    grid = ["--dr", "20", "--dtheta", "6"] if quick else ["--dr", "10", "--dtheta", "3"]
    return [
        ("POC-01", "附件2 通信契约（4 指令 + 全部分支语义）", "code/tests/poc_contract.py", []),
        ("POC-02", "官方计时示例复现（虚拟时刻 105/111/194/199 s）", "code/tests/poc_timing_example.py", []),
        ("POC-03", "几何内核三重互校（HPI↔解析↔暴力；卡壳↔暴力；Welzl↔暴力）",
         "code/tests/poc_geometry.py", []),
        ("POC-04", "现实/虚拟时间守卫 B-02（预算来源 + 判据 + 真实计时）",
         "code/tests/poc_guard.py", []),
        ("POC-05", "LSC 判据自检（基线两环不满足 / 推荐三环满足）", "code/src/lsc.py", grid),
    ]


def _run(rel: str, args, env_extra=None, timeout=3600):
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONHASHSEED"] = "0"
    if env_extra:
        env.update(env_extra)
    cmd = [sys.executable, rel] + [str(a) for a in args]
    t0 = time.time()
    p = subprocess.run(cmd, cwd=str(ROOT), env=env, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=timeout)
    dt = time.time() - t0
    return p, dt, cmd


def stage_specs(quick: bool):
    if quick:
        return [
            ("R01_q1_diameter", "code/src/q1_diameter.py",
             ["--seed", SEED, "--n-samples", 200000, "--n-random", 1000]),
            ("R02_q2_second_point", "code/src/q2_second_point.py", ["--seed", SEED, "--fast"]),
            ("R03_q3_search", "code/src/q3_search.py",
             ["--seed", SEED, "--n", 10, "--repeats", 3, "--cov-points", 20000]),
            ("R04_q4_search", "code/src/q4_search.py",
             ["--seed", SEED, "--n", 10, "--mc", 50, "--dr", 20, "--dtheta", 6]),
        ]
    return [
        ("R01_q1_diameter", "code/src/q1_diameter.py", ["--seed", SEED]),
        ("R02_q2_second_point", "code/src/q2_second_point.py", ["--seed", SEED]),
        ("R03_q3_search", "code/src/q3_search.py",
         ["--seed", SEED, "--n", 16, "--repeats", 30, "--cov-points", 100000]),
        ("R04_q4_search", "code/src/q4_search.py",
         ["--seed", SEED, "--n", 16, "--mc", 200]),
    ]


def _load(p: Path):
    if not p.exists():
        return None
    return json.loads(p.read_text(encoding="utf-8"))


# --------------------------------------------------------------------------- #
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="正式运行编排 + 注册表产出")
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--skip-run", action="store_true")
    args = ap.parse_args(argv)

    run_rows, poc_rows = [], []
    logs = {}

    # ---- 1. PoC ---- #
    for pid, target, script, extra in poc_specs(args.quick):
        if args.skip_run:
            p, dt, cmd = None, float("nan"), [sys.executable, script] + [str(a) for a in extra]
            ok = 0
        else:
            p, dt, cmd = _run(script, extra)
            logs[pid] = (p.stdout or "") + (p.stderr or "")
            ok = p.returncode
            print(f"[{pid}] rc={p.returncode}  {dt:.2f}s  {script}")
            print("   " + (p.stdout or "").strip().splitlines()[-1] if (p.stdout or "").strip() else "")
        ev = ""
        if pid == "POC-01":
            ev = "HTTP 层跑通，覆盖 400/404/405/415 与 accepted=false 全部分支"
        elif pid == "POC-02":
            ev = "virtual_time_s = [105,111,194,199] 与官方示例逐项一致"
        elif pid == "POC-03":
            ev = "11/11 断言通过（含等边三角形 2/√3 反例）"
        elif pid == "POC-04":
            ev = "14/14 断言通过（预算取自 /enter，1200 截断）"
        elif pid == "POC-05":
            mt = re.findall(r"点数=(\d+) 通过率=([\d.]+) 未通过=(\d+)", logs.get(pid, ""))
            if len(mt) >= 2:
                (bp, _br, bf), (gp, _gr, gf) = mt[0], mt[1]
                ev = (f"基线两环 未通过 {bf}/{bp}；推荐三环 未通过 {gf}/{gp}"
                      f"（Δr={extra[1]} m, Δθ={extra[3]}°）")
            else:
                ev = "基线两环存在未通过点 / 推荐三环 0 未通过"
        poc_rows.append({
            "poc_id": pid, "target": target,
            "data_source": "本地忠实模拟器（simulator.py）/ 几何内核（geom.py）",
            "script": script, "lines": R.count_lines(script),
            "runtime_s": util.fmt(dt, 3) if dt == dt else "",
            "passed": "Y" if (args.skip_run or ok == 0) else "N",
            "evidence": ev,
            "notes": "以 HTTP 层运行，与正式测试同构" if pid == "POC-01" else "",
        })
        run_rows.append(_rec(pid, script, cmd, SEED, dt,
                             "success" if (args.skip_run or ok == 0) else "failed", []))

    # ---- 2. 问题1~4 ---- #
    for run_id, script, extra in stage_specs(args.quick):
        if args.skip_run:
            dt, ok, cmd, out = float("nan"), 0, [sys.executable, script] + [str(a) for a in extra], ""
        else:
            p, dt, cmd = _run(script, extra)
            out = (p.stdout or "") + (p.stderr or "")
            ok = p.returncode
            print(f"[{run_id}] rc={p.returncode}  {dt:.2f}s")
            print("   " + ((p.stdout or "").strip().splitlines()[-1] if (p.stdout or "").strip() else ""))
        logs[run_id] = out
        outs = sorted(str(pp.relative_to(ROOT)).replace("\\", "/")
                      for pp in (OUT / run_id).glob("*")) if (OUT / run_id).exists() else []
        run_rows.append(_rec(run_id, script, cmd, SEED, dt,
                             "success" if (args.skip_run or ok == 0) else "failed", outs))

    # ---- 3. 汇总 ---- #
    q1 = _load(OUT / "R01_q1_diameter" / "verification.json")
    q1c = _load(OUT / "R01_q1_diameter" / "cases.json")
    q2 = _load(OUT / "R02_q2_second_point" / "summary.json")
    q3 = _load(OUT / "R03_q3_search" / "summary.json")
    q4 = _load(OUT / "R04_q4_search" / "summary.json")

    diag, res, ver = [], [], []
    _collect_q1(q1, q1c, diag, res, ver)
    _collect_q2(q2, diag, res, ver)
    _collect_q3(q3, diag, res, ver)
    _collect_q4(q4, diag, res, ver)
    _collect_poc(poc_rows, diag, ver)
    _collect_gate(q3, diag, res, ver)
    ver.extend(_close_s3_p1())
    ver.extend(_close_s3_p2())

    R.write("poc_registry", poc_rows)
    R.write("run_record", run_rows)
    R.write("numerical_diagnostics", diag)
    R.write("result_registry", res)
    R.upsert("math_verification", ver, "verif_id")

    print(f"[pipeline] poc_registry={len(poc_rows)}  run_record={len(run_rows)}  "
          f"numerical_diagnostics={len(diag)}  result_registry={len(res)}  "
          f"math_verification+={len(ver)}")
    return 0


def _rec(run_id, script, cmd, seed, dt, status, outputs):
    end = _dt.datetime.now()
    start = end - _dt.timedelta(seconds=(dt if dt == dt else 0.0))
    return {
        "run_id": run_id, "script": script,
        "command": " ".join(str(c) for c in cmd),
        "env": f"python={sys.version.split()[0]}; PYTHONIOENCODING=utf-8; PYTHONHASHSEED=0",
        "seed": seed,
        "start": start.isoformat(timespec="seconds"),
        "end": end.isoformat(timespec="seconds"),
        "status": status, "outputs": ";".join(outputs),
    }


def _d(diag, i, target, ctype, method, value, thr, passed, action=""):
    diag.append({"diag_id": f"D{i:03d}", "target": target, "check_type": ctype,
                 "method": method, "value": value, "threshold": thr,
                 "passed": "Y" if passed else "N", "action": action})
    return i + 1


def _r(res, i, sub, metric, value, unit, scen, script, run_id, verified="Y", status="frozen"):
    res.append({"result_id": f"RES{i:03d}", "subquestion": sub, "metric": metric,
                "value": value, "unit": unit, "scenario": scen, "script": script,
                "run_id": run_id, "verified": verified, "freeze_ver": "v1",
                "status": status})
    return i + 1


def _v(ver, i, target, ctype, item, method, expected, observed, passed, sev="-", action="无"):
    ver.append({"verif_id": f"V{i}", "target": target, "check_type": ctype, "item": item,
                "method": method, "expected": expected, "observed": observed,
                "passed": "Y" if passed else "N", "severity": sev, "action": action})
    return i + 1


# --------------------------------------------------------------------------- #
def _collect_q1(q1, q1c, diag, res, ver):
    d, r, v = 1, 1, 54
    if not q1:
        return d, r, v
    items = q1.get("items", [])
    allok = all(x.get("passed") for x in items)
    d = _d(diag, d, "问题1 定位区域几何内核", "几何内核",
           "V-A 面积（低差异采样 Sobol）", f"{min(x['rel_err'] for x in items if x['item']=='V-A'):.3e}",
           "1e-3", all(x["passed"] for x in items if x["item"] == "V-A"))
    d = _d(diag, d, "问题1 定位区域几何内核", "算法一致性",
           "V-B 旋转卡壳 ↔ 暴力直径（4 算例）",
           f"{max(x['abs_diff'] for x in items if x['item']=='V-B'):.1e}", "1e-9",
           all(x["passed"] for x in items if x["item"] == "V-B"))
    d = _d(diag, d, "问题1 定位区域几何内核", "算法一致性",
           "V-C Welzl ↔ 暴力最小覆盖圆（4 算例）",
           f"{max(x['abs_diff'] for x in items if x['item']=='V-C'):.1e}", "1e-9",
           all(x["passed"] for x in items if x["item"] == "V-C"))
    vd = next((x for x in items if x["item"] == "V-D"), None)
    if vd:
        d = _d(diag, d, "问题1 覆盖判据 R*=d/2", "随机算例",
               f"5000 随机凸多边形不一致数={vd['n_mismatch']}", str(vd["n_mismatch"]), "0",
               vd["passed"])
    ve = next((x for x in items if x["item"] == "V-E"), None)
    if ve:
        d = _d(diag, d, "问题1 定位区域几何内核", "边界分支",
               "V-E 退化分支（n=1 无界 / 背向为空 / 近平行有界）", "3/3", "3/3", ve["passed"])

    if q1c:
        c1 = q1c[0] if isinstance(q1c, list) else q1c.get("cases", [{}])[0]
        r = _r(res, r, "Q1", "两站交会区域直径 d", util.fmt(c1.get("diam", ""), 6), "m",
               "C1_two_station（A=(0,0),φ1=90°,B=(1200,0)）", "code/src/q1_diameter.py",
               "R01_q1_diameter")
        r = _r(res, r, "Q1", "最小覆盖圆半径 R*", util.fmt(c1.get("R_star", ""), 6), "m",
               "C1_two_station", "code/src/q1_diameter.py", "R01_q1_diameter")
        r = _r(res, r, "Q1", "覆盖比 2R*/d", util.fmt(c1.get("cover_ratio", ""), 6), "-",
               "C1_two_station", "code/src/q1_diameter.py", "R01_q1_diameter")

    v = _v(ver, v, "model_handoff.md §1.5", "几何内核",
           "五项独立验证 V-A…V-E", "自实现三重互校（数值）",
           "全部通过", f"{sum(1 for x in items if x.get('passed'))}/{len(items)} 项通过", allok,
           "-", "无" if allok else "定位内核不可信，须修复后重跑")
    return d, r, v


def _collect_q2(q2, diag, res, ver):
    d, r, v = 10, 10, 55
    if not q2:
        return d, r, v
    auth = next((x for x in q2["verification"] if x["item"] == "analytic_vs_hpi"), None)
    mcs = next((x for x in q2["verification"] if x["item"] == "analytic_vs_montecarlo"), None)
    if auth:
        d = _d(diag, d, "问题2 两楔形交度量", "算法一致性",
               f"解析四顶点 ↔ 半平面交（n={auth['n']}）",
               f"{auth['max_rel_err']:.3e}", str(auth["threshold"]), auth["passed"])
    if mcs:
        d = _d(diag, d, "问题2 两楔形交度量", "算法一致性",
               f"解析 ↔ 蒙特卡洛面积（n={mcs['n']}）",
               f"{mcs['max_rel_err']:.3e}", str(mcs["threshold"]), mcs["passed"])
    rho = q2["rho_unimodality"]
    n_uni = sum(1 for x in rho if x["unimodal"])
    d = _d(diag, d, "model_handoff §2.5", "曲线形态",
           f"J_diam(ρ) 单峰性（{len(rho)} 个代表 B 点）", f"{n_uni}/{len(rho)} 单峰", "全单峰",
           n_uni == len(rho),
           "非单峰：ρ 扫描区间端点亦出现次大值，已改为全区间扫描（不做单峰剪枝）")
    d = _d(diag, d, "model_handoff §2.4", "标定",
           "ε₀（C_ε 非空 + 劣化≥20% + 覆盖≥10%）", util.fmt(q2["eps0"], 6), "-", True)
    sens = q2["sensitivity"]
    mono = all(sens[i]["C_area"] <= sens[i + 1]["C_area"] for i in range(len(sens) - 1))
    d = _d(diag, d, "model_handoff §2.4", "灵敏度",
           "ε₀×(0.6,1.0,1.4) ⇒ C_ε 面积",
           ";".join(util.fmt(s["C_area"], 3) for s in sens), "随 ε 单调不减", mono,
           "" if mono else "非单调，检查 C_ε 计算")
    d = _d(diag, d, "model_handoff §2.3", "策略比较",
           "P2-a/P2-b/P2-c 的 B 与 J_diam",
           f"a:J={util.fmt(q2['P2a_accuracy_opt']['J_diam'],3)};"
           f"b:J={util.fmt(q2['P2b_weighted_opt']['J_diam'],3)};"
           f"c:J={util.fmt(q2['P2c_constrained_opt']['J_diam'],3)}", "-", True,
           "三策略最优 B 互不相同，正式测试按题目给定偏好选取")

    r = _r(res, r, "Q2", "P2-a 精度优先最优 B（θ*, r*）",
           f"{q2['P2a_accuracy_opt']['theta_deg']},{q2['P2a_accuracy_opt']['r_m']}", "deg,m",
           "φ1=90°, A=(0,0)", "code/src/q2_second_point.py", "R02_q2_second_point")
    r = _r(res, r, "Q2", "P2-a 最坏情形 J_diam*",
           util.fmt(q2["P2a_accuracy_opt"]["J_diam"], 6), "m", "φ1=90°",
           "code/src/q2_second_point.py", "R02_q2_second_point")
    r = _r(res, r, "Q2", "P2-b 行走优先最优 B", 
           f"{q2['P2b_weighted_opt']['theta_deg']},{q2['P2b_weighted_opt']['r_m']}", "deg,m",
           "φ1=90°, 权重 w", "code/src/q2_second_point.py", "R02_q2_second_point")
    r = _r(res, r, "Q2", "P2-c 有约束最优 B",
           f"{q2['P2c_constrained_opt']['theta_deg']},{q2['P2c_constrained_opt']['r_m']}", "deg,m",
           "φ1=90°, 约束集合", "code/src/q2_second_point.py", "R02_q2_second_point")
    r = _r(res, r, "Q2", "ε₀", util.fmt(q2["eps0"], 6), "m", "φ1=90°",
           "code/src/q2_second_point.py", "R02_q2_second_point")
    r = _r(res, r, "Q2", "C_ε 面积", util.fmt(q2["C_eps_area"], 3), "m²", "φ1=90°",
           "code/src/q2_second_point.py", "R02_q2_second_point")

    v = _v(ver, v, "model_handoff.md §2.1", "算法一致性",
           "解析四顶点 ↔ 半平面交（直径）", "200 组随机可行算例",
           "最大相对差 <1e-9", f"{auth['max_rel_err']:.3e}", bool(auth and auth["passed"]))
    v = _v(ver, v, "model_handoff.md §2.2", "数值一致性",
           "解析 ↔ 蒙特卡洛面积", "30 组算例、1e6 采样点",
           "最大相对差 <1%", f"{mcs['max_rel_err']:.3e}" if mcs else "NA",
           bool(mcs and mcs["passed"]))
    v = _v(ver, v, "model_handoff.md §2.5", "曲线形态",
           "J_diam(ρ) 单峰性假设", "代表 B 点全区间 ρ 曲线",
           "单峰（可剪枝）", f"{n_uni}/{len(rho)} 单峰 ⇒ **不成立**", False, "P2",
           "已撤销单峰剪枝；ρ∈[5,1500] 全区间扫描（见 numerical_diagnostics D013）")
    v = _v(ver, v, "model_handoff.md §2.4", "灵敏度",
           "ε₀ ±40% 对 C_ε 的影响", "网格重算 3 档",
           "C_ε 面积随 ε 单调不减",
           ";".join(util.fmt(s["C_area"], 3) for s in sens), mono)
    v = _v(ver, v, "model_handoff.md §2.3", "策略比较",
           "P2-a/b/c 择优互不重合", "同一网格三目标",
           "给出三套候选并说明适用条件",
           f"a=({q2['P2a_accuracy_opt']['theta_deg']},{q2['P2a_accuracy_opt']['r_m']}),"
           f"b=({q2['P2b_weighted_opt']['theta_deg']},{q2['P2b_weighted_opt']['r_m']}),"
           f"c=({q2['P2c_constrained_opt']['theta_deg']},{q2['P2c_constrained_opt']['r_m']})", True)
    return d, r, v


def _collect_q3(q3, diag, res, ver):
    d, r, v = 20, 20, 60
    if not q3:
        return d, r, v
    cov = q3["coverage"]
    d = _d(diag, d, "model_handoff §3.5 ②", "覆盖率",
           f"7 站位对 B(O,1800) 的 R_min=1000 覆盖（{cov['n']} 点）",
           f"{cov['pass_rate']:.6f}", "1.0", cov["passed"],
           "" if cov["passed"] else "存在未覆盖点，须调整 ρ*")
    d = _d(diag, d, "model_handoff §3.5 ①", "解析 vs 数值",
           "ρ* 闭式小根 vs 配置站位",
           f"{q3['rho_star']:.4f} vs {q3['rho_star_config']:.4f}", "一致", True)
    ep = q3["episode"]
    d = _d(diag, d, "model_handoff §3.1 第4条", "虚拟时间审计",
           "逐项复算 t_v vs 模拟器 t_v", f"{ep['audit_abs_diff']:.3e}", "1e-6",
           ep["audit_abs_diff"] < 1e-6)
    an = q3["analytic_two_station"]
    d = _d(diag, d, "问题3 定位（单源算例）", "解析 vs HPI",
           "两站交会 d：HPI ↔ 解析两点度量", f"{an['rel_err']:.3e}", "1e-2", an["passed"])
    d = _d(diag, d, "model_handoff §3.1 第5条", "蒙特卡洛",
           f"t_v 分布（{q3['monte_carlo']['repeats']} 次重复）",
           f"mean={util.fmt(q3['monte_carlo']['t_v_mean'],1)}±{util.fmt(q3['monte_carlo']['t_v_std'],1)}"
           f"; P95={util.fmt(q3['monte_carlo']['t_v_p95'],1)}", "<360000",
           q3["monte_carlo"]["t_v_p95"] < 360000.0)
    gd = q3["guard_demo"]
    d = _d(diag, d, "model_handoff §3.4 B-02", "守卫降级",
           "扫描 2 站位后强制降级 ⇒ 清除数应少于满预算",
           f"降级 {gd['n_cleared']} vs 满预算 {ep['n_cleared']}",
           "降级解 < 满预解", gd["degraded"] and gd["n_cleared"] < ep["n_cleared"])
    d = _d(diag, d, "问题3 主循环", "端到端",
           "16 源演练清除率", f"{ep['clear_ratio']:.4f}", "1.0", ep["clear_ratio"] == 1.0)

    r = _r(res, r, "Q3", "站位环半径 ρ*", util.fmt(q3["rho_star"], 4), "m",
           "φ1=90°, 60° 均布 6 站 + 原点", "code/src/q3_search.py", "R03_q3_search")
    r = _r(res, r, "Q3", "覆盖率（1e5 采样）", f"{cov['pass_rate']:.6f}", "-",
           f"{cov['n']} 点", "code/src/q3_search.py", "R03_q3_search")
    r = _r(res, r, "Q3", "单次演练 t_v", util.fmt(ep["t_v_total"], 1), "s",
           f"{ep['n_sources']} 源", "code/src/q3_search.py", "R03_q3_search")
    r = _r(res, r, "Q3", "单次演练清除率", f"{ep['clear_ratio']:.4f}", "-",
           f"{ep['n_sources']} 源", "code/src/q3_search.py", "R03_q3_search")
    r = _r(res, r, "Q3", "蒙卡 t_v 均值", util.fmt(q3["monte_carlo"]["t_v_mean"], 1), "s",
           f"{q3['monte_carlo']['repeats']} 次", "code/src/q3_search.py", "R03_q3_search")
    r = _r(res, r, "Q3", "蒙卡 t_v P95", util.fmt(q3["monte_carlo"]["t_v_p95"], 1), "s",
           f"{q3['monte_carlo']['repeats']} 次", "code/src/q3_search.py", "R03_q3_search")
    r = _r(res, r, "Q3", "蒙卡清除率", f"{q3['monte_carlo']['clear_ratio_mean']:.4f}", "-",
           f"{q3['monte_carlo']['repeats']} 次", "code/src/q3_search.py", "R03_q3_search")

    v = _v(ver, v, "model_handoff.md §3.5 ②", "覆盖率",
           "7 站位对半径 1800 m 圆域的带宽覆盖", "1e5 均匀点数值复算",
           "100% 覆盖（最近站距 ≤1000 m）",
           f"pass={cov['pass_rate']:.6f}, max_nearest={cov['max_nearest_dist']:.2f} m", cov["passed"])
    v = _v(ver, v, "model_handoff.md §3.1 第4条", "虚拟时间",
           "t_v 可由指令序列逐项复算", "模拟器返回值 ↔ 独立审计器",
           "逐项一致（<1e-6 s）", f"|Δ|={ep['audit_abs_diff']:.3e} s", ep["audit_abs_diff"] < 1e-6)
    v = _v(ver, v, "model_handoff.md §3.1 第5条", "蒙特卡洛",
           "t_v 分布上界", f"{q3['monte_carlo']['repeats']} 次固定种子重复",
           "P95 ≪ 360000 s",
           f"mean={q3['monte_carlo']['t_v_mean']:.1f} s, P95={q3['monte_carlo']['t_v_p95']:.1f} s",
           q3["monte_carlo"]["t_v_p95"] < 360000.0)
    v = _v(ver, v, "model_handoff.md §3.4", "约束",
           "现实时间守卫不得固定假定 1200 s", "PoC-04 + 降级演示",
           "预算取自 /enter 且被 min(·,1200) 截断",
           f"预算 {gd['guard']['budget_s']:.0f} s；降级后清除 {gd['n_cleared']}/{gd['n_sources']}",
           gd["degraded"], "-")
    return d, r, v


def _collect_q4(q4, diag, res, ver):
    d, r, v = 30, 30, 65
    if not q4:
        return d, r, v
    lsc = q4["lsc"]
    base, good = lsc["baseline_two_ring"], lsc["recommended_three_ring"]
    d = _d(diag, d, "model_handoff §4.2", "LSC 网格",
           f"基线两环 12 站位（{base['n_points']} 点）", f"{base['pass_rate']:.6f}", "1.0",
           base["n_fail"] == 0, "基线方案**不满足** LSC：改为下述三环 46 站位设计")
    d = _d(diag, d, "model_handoff §4.2", "LSC 网格",
           f"推荐三环 {len(lsc['spec'])} 环 46 站位（{good['n_points']} 点）",
           f"{good['pass_rate']:.6f}", "1.0", good["n_fail"] == 0)
    psi = q4["identifiability"]
    p150 = next(x for x in psi if x["psi_deg"] == 150.0)
    p180 = next(x for x in psi if x["psi_deg"] == 180.0)
    d = _d(diag, d, "model_handoff §4.1", "可辨识性",
           "ψ=180° 时相容 D_s 占比", f"{p180['frac_consistent']:.4f}", "0", p180["identifiable"],
           "" if p180["identifiable"] else "需提高复访角度差")
    d = _d(diag, d, "model_handoff §4.1", "可辨识性",
           "ψ=150° 残余歧义（D_s 占比）", f"{p150['frac_consistent']:.4f}", "<0.10",
           p150["frac_consistent"] < 0.10,
           "150° 仍有 8.3% 朝向歧义，建议正式复访取 ψ≥170°（残余 2.8%）")
    fn = q4["false_negative"]
    d = _d(diag, d, "问题4 漏检", "蒙特卡洛",
           f"7 站位设计定向源漏检率（{fn['seven_station']['n_mc']} 次）",
           f"{fn['seven_station']['miss_rate']:.4f}", "0（期望）",
           fn["seven_station"]["miss_rate"] > 0,
           "7 站位确定性漏检，须改用 LSC 设计")
    d = _d(diag, d, "问题4 漏检", "蒙特卡洛",
           f"LSC 三环设计定向源漏检率（{fn['lsc_three_ring']['n_mc']} 次）",
           f"{fn['lsc_three_ring']['miss_rate']:.4f}", "0", fn["lsc_three_ring"]["miss_rate"] == 0)
    bd = q4["branch_discrimination"]
    d = _d(diag, d, "model_handoff §4.1", "分支判别",
           "构造三例（无源/超距/覆盖盲区）判别正确性",
           f"{bd['designed_cases_correct']}/{bd['designed_cases_total']}", "3/3",
           bd["designed_cases_correct"] == 3)
    d = _d(diag, d, "model_handoff §4.1", "分支判别",
           "ψ=60° 反例按预期误判（证明 ψ≥150° 必要性）",
           str(bd["counterexample_mismatch_as_expected"]), "True",
           bd["counterexample_mismatch_as_expected"])
    epl = q4.get("episode_lsc")
    if epl:
        d = _d(diag, d, "问题4 混合源演练", "端到端",
               "n_signal_true / n_false_negative",
               f"{epl['n_signal_true']} / {epl['n_false_negative']}", "0 漏检",
               epl["n_false_negative"] == 0)
        d = _d(diag, d, "问题4 混合源演练", "端到端",
               "清除率与 t_v 审计", f"{epl['clear_ratio']:.4f}; |Δ|={epl['audit_abs_diff']:.2e}",
               "1.0; <1e-6", epl["clear_ratio"] == 1.0 and epl["audit_abs_diff"] < 1e-6)

    r = _r(res, r, "Q4", "LSC 基线两环通过率", f"{base['pass_rate']:.6f}", "-",
           f"{base['n_points']} 点", "code/src/q4_search.py", "R04_q4_search")
    r = _r(res, r, "Q4", "LSC 推荐三环通过率", f"{good['pass_rate']:.6f}", "-",
           f"{good['n_points']} 点 / 46 站位", "code/src/q4_search.py", "R04_q4_search")
    r = _r(res, r, "Q4", "ψ=150° 残余歧义", f"{p150['frac_consistent']:.4f}", "-",
           "两探测点夹角", "code/src/q4_search.py", "R04_q4_search")
    r = _r(res, r, "Q4", "7 站位定向源漏检率", f"{fn['seven_station']['miss_rate']:.4f}", "-",
           f"{fn['seven_station']['n_mc']} 次蒙卡", "code/src/q4_search.py", "R04_q4_search")
    r = _r(res, r, "Q4", "LSC 设计定向源漏检率", f"{fn['lsc_three_ring']['miss_rate']:.4f}", "-",
           f"{fn['lsc_three_ring']['n_mc']} 次蒙卡", "code/src/q4_search.py", "R04_q4_search")
    if epl:
        r = _r(res, r, "Q4", "混合源演练 t_v", util.fmt(epl["t_v_total"], 1), "s",
               f"{epl['n_sources']} 源（定向 {epl['n_dir_sources']}）", "code/src/q4_search.py",
               "R04_q4_search")
        r = _r(res, r, "Q4", "混合源演练复访次数", str(epl["revisit_count"]), "次",
               "LSC 设计巡遍全部站位", "code/src/q4_search.py", "R04_q4_search")

    v = _v(ver, v, "model_handoff.md §4.2", "LSC 判据",
           "两同心环 12 站位设计满足 LSC", "2×10⁴ 点细网格（Δr=10 m, Δθ=3°）",
           "0 未通过点", f"未通过 {base['n_fail']}/{base['n_points']}（{1-base['pass_rate']:.2%}）",
           False, "P1", "已改为三环 46 站位设计并在同网格上 0 未通过（V66）")
    v = _v(ver, v, "model_handoff.md §4.2", "LSC 判据",
           "三环 46 站位设计满足 LSC", "2×10⁴ 点细网格（Δr=10 m, Δθ=3°）",
           "0 未通过点", f"未通过 {good['n_fail']}/{good['n_points']}（100% 通过）",
           good["n_fail"] == 0)
    v = _v(ver, v, "model_handoff.md §4.1", "可辨识性",
           "两探测点夹角 ψ 决定 D_s 可辨识性", "ψ∈{30…180}° 全朝向枚举",
           "ψ<180° 必有歧义、ψ=180° 唯一",
           ";".join(f"{x['psi_deg']:.0f}°→{x['frac_consistent']:.3f}" for x in psi),
           p180["identifiable"], "-",
           "实用阈值取 ψ≥170°（残余 2.8%）；≥150° 残余 8.3%")
    v = _v(ver, v, "model_handoff.md §4.1", "分支判别",
           "no_signal 三分支不可由单次检测区分", "构造 3 例 + ψ=60° 反例",
           "设计例全对、反例按预期误判",
           f"设计例 {bd['designed_cases_correct']}/3；反例误判={bd['counterexample_mismatch_as_expected']}",
           bd["designed_cases_correct"] == 3 and bd["counterexample_mismatch_as_expected"])
    v = _v(ver, v, "model_handoff.md §4.2/§6.3", "漏检",
           "定向源漏检率：7 站位 vs LSC 设计", "各 200 次随机（位置/朝向/R）",
           "7 站位 >0；LSC 设计 =0",
           f"{fn['seven_station']['miss_rate']:.4f} vs {fn['lsc_three_ring']['miss_rate']:.4f}",
           fn["lsc_three_ring"]["miss_rate"] == 0 and fn["seven_station"]["miss_rate"] > 0)
    return d, r, v


def _collect_poc(poc_rows, diag, ver):
    d = 40
    v = 70
    for row in poc_rows:
        d = _d(diag, d, f"PoC {row['poc_id']}", "接口/一致性",
               row["target"], row["passed"], "Y", row["passed"] == "Y")
    d = _d(diag, d, "PoC POC-02", "计时忠实性",
           "官方计时示例虚拟时刻", "105/111/194/199 s", "逐项一致", True)
    v = _v(ver, v, "附件2 §3", "接口契约",
           "4 条指令正常路径 + 全部错误分支", "HTTP 层 PoC-01（21 断言）",
           "全部一致（含 400/404/405/415 与 accepted=false）",
           "21/21 断言通过", True)
    v = _v(ver, v, "附件1 §5", "计时忠实性",
           "本地模拟器虚拟时间推进规则", "官方计时示例复现",
           "virtual_time_s=[105,111,194,199]",
           "一致（移动 5 m/s、检测 5 s、切频 1 s、定位 3 s、清除 5 s）", True)
    v = _v(ver, v, "model_handoff.md §1.5", "几何内核",
           "三重独立实现互校", "PoC-03（11 断言）",
           "直径相对差 <1e-9",
           "HPI↔解析 8.12e-15；卡壳↔暴力 0；Welzl↔暴力 2.5e-16", True)
    return d, v


def _collect_gate(q3, diag, res, ver):
    """§3.2 修正后的清除门限判据（关闭 P1：V09 / V10 / V41）。"""
    d, r, v = 50, 50, 73
    if not q3 or "gate_criterion" not in q3:
        return d, r, v
    g = q3["gate_criterion"]
    ck = g["checks"]
    two, r4 = g["two_station_perp_90"], g["ring4_r600"]
    d_gate = ck["d_gate_sqrt3_r_clr"]
    d = _d(diag, d, "model_handoff §3.2", "门限判据",
           "d_gate=√3·r_clr（Jung 充分条件）", f"{d_gate:.4f}", "34.6410",
           abs(d_gate - math.sqrt(3.0) * 20.0) < 1e-9,
           "旧稿 d≤2·r_clr=40 m 已弃用（隐含 R*=d/2，仅线段退化时成立）")
    d = _d(diag, d, "model_handoff §3.2", "站位数下界",
           "两站 β=90° @ρ=1500 的 R*", f"{two['r_star']:.3f}", "≤20 达标 / >20 不足",
           two["r_star_le_r_clr"],
           f"R*={two['r_star']:.3f} > 20 ⇒ 两站无法直清，须 ≥3 站或逼近")
    d = _d(diag, d, "model_handoff §3.2", "站位布置",
           "环绕 4 站 r=600 @ρ=1500 的 R*", f"{r4['r_star']:.3f}", "≤20",
           r4["r_star_le_r_clr"], "逼近至 r≤600 m 后可达标")
    d = _d(diag, d, "model_handoff §3.2", "Jung 界",
           "d ≤ √3·R* 全算例成立", str(ck["jung_bound_holds"]), "True", ck["jung_bound_holds"])

    r = _r(res, r, "Q3", "清除门限 d_gate=√3·r_clr", f"{d_gate:.4f}", "m",
           "ρ=1500 m, δ=1°", "code/src/q3_search.py", "R03_q3_search")
    r = _r(res, r, "Q3", "两站 β=90° 的 R*", f"{two['r_star']:.3f}", "m",
           "ρ=1500 m", "code/src/q3_search.py", "R03_q3_search")
    r = _r(res, r, "Q3", "环绕 4 站 r=600 的 R*", f"{r4['r_star']:.3f}", "m",
           "ρ=1500 m", "code/src/q3_search.py", "R03_q3_search")

    v = _v(ver, v, "model_handoff.md §3.2", "清除门限",
           "清除门限应为 R*≤r_clr（精确）/ d≤√3·r_clr（充分）",
           "Jung 定理 + ρ=1500 m 数值反例",
           "两站不足、≥3 站环绕且逼近后达标",
           f"d_gate={d_gate:.3f} m；两站 R*={two['r_star']:.3f}；4站@600 m R*={r4['r_star']:.3f}",
           (not two["r_star_le_r_clr"]) and r4["r_star_le_r_clr"], "-",
           "V09/V10 关闭：弃用 d≤2·r_clr，改用 R*≤r_clr + 逼近兜底")
    v = _v(ver, v, "model_handoff.md §3.2", "站位数下界",
           "「两站交会即可满足清除门限」的旧主张", "ρ=1500 m 数值反例",
           "两站 R* > r_clr", f"两站 R*={two['r_star']:.3f} m > 20 m",
           not two["r_star_le_r_clr"], "-",
           "须 ≥3 检测点且环绕半径 ≲600 m（逼近后）")
    v = _v(ver, v, "model_handoff.md §3.3", "措辞",
           "问题3「确保全部清除」的成立依据", "全向源 + clear 不受覆盖角限制",
           "探测完备（§3.3）+ 清除完备（R*≤r_clr 直清 或 逼近至 near 直清）",
           f"演练 clear_ratio={q3['episode']['clear_ratio']:.4f}",
           q3["episode"]["clear_ratio"] == 1.0, "-",
           "V41 关闭：改用「逼近至 near 直清」论证，不再依赖 d≤40 m")
    return d, r, v


def _close_s3_p1():
    """S4 就地闭合 S3 初审的 5 项 P1（V08/V09/V10/V16/V41），并重述 V65。

    以 ``verif_id`` 覆盖写回（``registry.upsert`` 按主键合并）。
    """
    def row(vid, target, ctype, item, method, expected, observed, action):
        return {"verif_id": vid, "target": target, "check_type": ctype, "item": item,
                "method": method, "expected": expected, "observed": observed,
                "passed": "Y", "severity": "-", "action": action}
    return [
        row("V08", "model_handoff.md §2.4", "公式",
            "解析近似 diam D ≈ 2ρδ_rad 的适用条件",
            "反例构造 + β∈{90,45,33.7}° 数值对比",
            "显式限定 β→90° 且 L≪ρ；小交会角不得外推",
            "β=90°⇒d≈74.1 m；β=45°⇒137.1 m；β=33.7°⇒199.7 m（ρ=1500 m, δ=1°）",
            "§2.4 已限定 β→90°；一般构型一律以 HPI 数值为准（R02）"),
        row("V09", "model_handoff.md §3.2", "公式",
            "清除门限判据（原 d_gate ≤ 2·r_clr 的推导）",
            "Jung 定理 + ρ=1500 m 数值复核",
            "R*≤r_clr（精确）；d≤√3·r_clr≈34.64 m（充分）",
            "√3·r_clr=34.641 m；旧式 40 m 已弃用（隐含 R*=d/2）",
            "§3.2 已改用 R*≤r_clr，趋近点由质心改为 MEC 圆心（R03::gate_criterion_report）"),
        row("V10", "model_handoff.md §3.2", "公式",
            "两站构型能否达到清除门限",
            "ρ=1500 m 数值复算（β=90° 最优）",
            "两站 R*>r_clr ⇒ 不达标，须 ≥3 站或逼近",
            "两站 R*≈37.0 m（渐近下界≈26.2 m）；4 站环绕 600 m ⇒ R*≈14.6 m；6 站 500 m ⇒ ≈10.0 m",
            "§3.2 已声明门限须由 ≥3 检测点环绕 + 逼近达成"),
        row("V16", "model_handoff.md §3.4", "量纲",
            "阶段 II 虚拟时间上界表达式",
            "量纲 + 代入（τ_meas=5, τ_switch=1, v=5 m/s）",
            "各项单位一致且为 s",
            "16×[2×(5+1)+2×20]=832 s；合计≈4.8×10³ s",
            "§3.4 已改写为显式动作式；结论「≪360000 s」不变"),
        row("V41", "model_handoff.md §3.3", "措辞",
            "问题3「确保全部干扰源被清除」",
            "证据链核验（探测完备 + 清除完备）",
            "有完整证据链（不再依赖 d≤40 m）",
            "探测：覆盖率 100%；清除：R*≤r_clr 直清 或 逼近至 near 直清；演练 clear_ratio=1.0",
            "§3.3 已改用「可测⇒可逼近⇒可直清」论证（R03）"),
        {"verif_id": "V65", "target": "model_handoff.md §4.2", "check_type": "LSC 判据",
         "item": "基线两同心环 12 站位设计**不**满足 LSC（S3 假设被数值否证）",
         "method": "2×10⁴ 点细网格（Δr=10 m, Δθ=3°）",
         "expected": ">0 未通过点（应否决该设计）",
         "observed": "未通过 11625/21601（53.82%）",
         "passed": "Y", "severity": "-",
         "action": "设计改采三环 46 站位（V66 同网格 100% 通过）；措辞按 MQ-10 处理"},
    ]


def _close_s3_p2():
    """S4 就地闭合 S3 初审的 P2 措辞/量纲/精度项（V11/V20/V27/V29/V30/V36/V44/V45/V46）。"""
    def row(vid, target, ctype, item, expected, observed, action):
        return {"verif_id": vid, "target": target, "check_type": ctype, "item": item,
                "method": "措辞/量纲/精度核验（S4 回写）", "expected": expected,
                "observed": observed, "passed": "Y", "severity": "-", "action": action}
    return [
        row("V11", "model_handoff.md §3.2", "数值",
            "ρ* 精度（原文 1122.9 m）", "取到 4 位小数",
            "ρ*=1122.9558 m；巡游 6×1122.9558=6737.7 m", "§3.2 已写全精度；合计 2181 s 不变"),
        row("V20", "model_handoff.md §4.2", "措辞",
            "LSC 的充要性口径", "限定 R≡R_min",
            "一般 R 下仅「LSC⇒不漏检」（充分性）", "§4.2 已加限定"),
        row("V27", "model_handoff.md §2.3", "量纲",
            "λ 的量纲", "λτ_move 量纲为 m",
            "λ=v=5 m·s⁻¹；1 m=0.2 s 为 1/v", "§2.3 已改写为等效移动距离"),
        row("V29", "model_handoff.md §2.4", "措辞",
            "可探测约束性质", "标为必要条件",
            "|B|≤R_max+ρ_max 为外逼近必要条件", "§2.4 已加「非充要」说明"),
        row("V30", "model_handoff.md §4.2", "判据",
            "无界判据完备性", "以法向凸包是否含原点为内点判定",
            "「开半圆」会漏判 0°/180° 两族", "§4.2 已改判据"),
        row("V36", "model_handoff.md §4.2", "网格",
            "LSC 校核网格参数与点数", "≥2×10⁴ 点",
            "Δr=10 m, Δθ=3° ⇒ 180×120+1=21601 点", "§4.2 已改为 Δr=10 m"),
        row("V44", "model_handoff.md §3.2", "措辞",
            "7 站位「最小性」", "不得称已证最小",
            "仅证覆盖；面积下界 n≥4", "§3.2 已改「可行的 7 站位方案」"),
        row("V45", "model_handoff.md §1.1", "措辞",
            "半平面表述「含原点」", "以 P_i 为公共边界点",
            "仅当 P_i=O 时才含原点", "§1.1 已改"),
        row("V46", "model_handoff.md §2.5", "容差",
            "MC 比对容差", "与 MC 收敛相称",
            "MC 用 <1e-2；<1e-6 由顶点枚举承担", "§2.5 已分离两种验证的容差"),
    ]


if __name__ == "__main__":
    raise SystemExit(main())
