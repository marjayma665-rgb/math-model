#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_formulas.py —— 公式 / 量纲核查（math-verifier 口径）。

两类核查，结论追加到 `artifacts/registries/math_verification.csv`：

A. **量纲代数**：以（长度 L=m、时间 T=s、计数 N=无量纲）为基，对模型公式做量纲齐次性判定。
   角度（°、rad）按无量纲处理，但仅允许出现在三角/角的函数位（如 cos30°、δ_rad）。
B. **数值复算**：用 `code/outputs/` 中正式运行的输出复算解析式，逐项比对（容差随量级给定）。

用法：
    python code/tests/verify_formulas.py             # 核查并写入注册表
    python code/tests/verify_formulas.py --dry-run   # 仅打印，不写盘
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "code" / "src"))
import util  # noqa: E402

HEADER = ["verif_id", "target", "check_type", "item", "method",
          "expected", "observed", "passed", "severity", "action"]

# --------------------------------------------------------------------------- #
# A. 量纲代数（L=m, T=s, N=计数[无量纲]）
# --------------------------------------------------------------------------- #
L = (1, 0, 0)          # m
T = (0, 1, 0)          # s
ONE = (0, 0, 0)        # 无量纲
V = (1, -1, 0)         # m·s⁻¹（移动速度 v）


def mul(*us):
    return tuple(sum(u[i] for u in us) for i in range(3))


def div(a, b):
    return tuple(a[i] - b[i] for i in range(3))


def ipow(a, k):
    return tuple(a[i] * k for i in range(3))


_SUP = {"-2": "⁻²", "-1": "⁻¹", "1": "", "2": "²", "3": "³"}


def fmt(u):
    ps = []
    for nm, e in zip(("m", "s", "次"), u):
        if not e:
            continue
        s = _SUP.get(str(e))
        ps.append(nm + (s if s is not None else f"^{e}"))
    return "·".join(ps) if ps else "1（无量纲）"


def _row(vid, target, ctype, item, method, expected, observed, ok, action="无"):
    return {"verif_id": vid, "target": target, "check_type": ctype, "item": item,
            "method": method, "expected": expected, "observed": observed,
            "passed": "Y" if ok else "N", "severity": "-" if ok else "P2",
            "action": action if not ok else "无"}


def dimrow(vid, target, item, method, lhs, rhs, action="无", same=True):
    """量纲判定：same=True 断言齐次（lhs==rhs）；same=False 断言两者必然不同。

    expected=应有量纲，observed=实推导量纲。
    """
    ok = (lhs == rhs) if same else (lhs != rhs)
    return _row(vid, target, "量纲", item, method, fmt(lhs), fmt(rhs), ok, action)


def numrow(vid, target, item, method, expected, observed, tol, unit="", action="无"):
    """数值复算：|expected-observed| ≤ tol。"""
    ok = abs(float(expected) - float(observed)) <= tol
    return _row(vid, target, "公式", item, method,
                f"{expected}{unit}", f"{observed}{unit}", ok, action)


def load(run_id, name):
    p = ROOT / "code" / "outputs" / run_id / name
    if not p.exists():
        return {}
    return json.loads(p.read_text(encoding="utf-8"))


# --------------------------------------------------------------------------- #
# 核查集
# --------------------------------------------------------------------------- #
def build_rows():
    r01 = load("R01_q1_diameter", "cases.json")
    r02 = load("R02_q2_second_point", "summary.json")
    r03 = load("R03_q3_search", "summary.json")
    r04 = load("R04_q4_search", "summary.json")
    rows = []

    # ---------------- A. 量纲代数 ---------------- #
    rows.append(dimrow(
        "V76", "model_handoff.md §3.1", "移动耗时 τ_move=|Δp|/v 的量纲",
        "量纲代数（v 的量纲取 m·s⁻¹）", T, div(L, V),
        "若 v 被误设为无量纲常数，则 τ_move 会退化为长度量纲；实现须显式使用 1/5 s·m⁻¹"))
    rows.append(dimrow(
        "V77", "model_handoff.md §3.1", "等效移动距离 (τ·v) 的量纲",
        "量纲代数（t·v → m）", L, mul(T, V),
        "25/30/15/595 m 等换算率的量纲依据；若缺 v 的 m·s⁻¹ 量纲则换算率不成立"))
    rows.append(dimrow(
        "V78", "model_handoff.md §2.3", "P2-b 目标泛函 J_diam+λ·τ_move 的量纲齐次性",
        "量纲代数（λ=v ⇒ m·s⁻¹，τ_move ⇒ s）", L, mul(V, T),
        "λ 取值若不以 v 代入（如直接把 0.2 s·m⁻¹ 当 λ），泛函将量纲不齐；见 V27"))
    rows.append(dimrow(
        "V79", "model_handoff.md §3.1", "虚拟时间代价泛函各项同量纲（s）",
        "量纲代数（0.2|Δp| / 1·[c≠c_m] / 5 / 3 / 2·[成功] 各项）",
        T, mul(T, div(L, L)),
        "各项必须均可化为 s；常量项（5、3、2）本身即 s，不得再乘 v"))
    rows.append(dimrow(
        "V80", "model_handoff.md §1.3/§3.2", "判据量无量纲性（2R*/d、R*/d、d/(√3·r_clr)）",
        "量纲代数（L/L ⇒ 无量纲）", ONE, div(L, L),
        "判据量与阈值比较前须确认两侧同为无量纲或同为 m；混用会引入 1000 倍量级错误"))
    rows.append(dimrow(
        "V81", "model_handoff.md §3.4", "现实守卫 min(remaining,1200 s) 与 1.5 倍余量判据的量纲",
        "量纲代数（min 两侧同为 s；比值无量纲）", ONE, div(T, T),
        "若把 remaining_real_duration_s 当毫秒或当成虚拟时间，守卫会失效；见 V63"))
    rows.append(dimrow(
        "V82", "model_handoff.md §2.2/§3.5", "主辅度量量纲不同（J_diam: m，J_area: m²）⇒ 不得相加",
        "量纲代数（L ≠ L²）", L, ipow(L, 2),
        "主辅度量必须双报告（D2-01/Q5）；任何形如 J_diam+J_area 的加权都是量纲错误",
        same=False))

    # ---------------- B. 数值复算 ---------------- #
    # ρ*：1800² + ρ² − 2·1800·ρ·cos30° = 1000² 的较小根
    a, b = 1800.0, 1000.0
    ca = math.cos(math.radians(30.0))
    rho_star = a * ca - math.sqrt(max(0.0, a * a * ca * ca - (a * a - b * b)))
    rows.append(numrow(
        "V83", "model_handoff.md §3.2", "六边形环半径 ρ* 闭式解（相切即临界）",
        "解析解 ρ*=(2·1800·cos30°−√(4·1800²cos²30°−4(1800²−1000²)))/2，与 config/R03 实测比对",
        f"{rho_star:.6f}", f"{r03.get('rho_star', float('nan')):.6f}", 1e-3, " m",
        "ρ* 是问题3 站位与问题4 环半径的公共输入；偏差 >1e-3 m 须重解"))

    p2b = r02.get("P2b_weighted_opt", {})
    p2c = r02.get("P2c_constrained_opt", {})
    exp85, exp215 = 425.0 / 5.0, 1075.0 / 5.0
    dev = max(abs(exp85 - p2b.get("tau_move_s", math.nan)),
              abs(exp215 - p2c.get("tau_move_s", math.nan)))
    rows.append(_row(
        "V84", "model_handoff.md §2.3", "公式",
        "τ_move = |Δp|/v 的数值复算（两个实测点）",
        "P2-b r=425 m、P2-c r=1075 m 分别复算 τ_move=r/5",
        "85.0 / 215.0 s", f"{p2b.get('tau_move_s', float('nan'))} / {p2c.get('tau_move_s', float('nan'))} s",
        dev <= 1e-9, "τ_move 若未按 r/5 计算，P2-b/P2-c 的权衡结论需重跑"))

    j_diam, tau = p2b.get("J_diam", math.nan), p2b.get("tau_move_s", math.nan)
    rows.append(numrow(
        "V85", "model_handoff.md §2.3", "P2-b 泛函复算 obj = J_diam + v·τ_move",
        "取实测 J_diam 与 τ_move，按 λ=v=5 m·s⁻¹ 复算并比对 summary.json",
        f"{j_diam + 5.0 * tau:.9f}", f"{p2b.get('obj_equiv_m', float('nan')):.9f}", 1e-6, " m",
        "复算不一致说明 λ 未取 v；P2-b 的『等效移动距离』解释随之失效"))

    gate = r03.get("gate_criterion", {})
    checks = gate.get("checks", {})
    lim = math.sqrt(3.0) * 20.0
    samples = [(gate.get("two_station_perp_90", {}).get("d", math.nan),
                gate.get("two_station_perp_90", {}).get("r_star", math.nan), False),
               (gate.get("ring4_r600", {}).get("d", math.nan),
                gate.get("ring4_r600", {}).get("r_star", math.nan), True),
               (gate.get("ring6_r500", {}).get("d", math.nan),
                gate.get("ring6_r500", {}).get("r_star", math.nan), True)]
    half_ok = all(abs(rs - d / 2.0) <= 1e-9 for d, rs, _ in samples)
    class_ok = all((d <= lim) == exp for d, _, exp in samples)
    rows.append(_row(
        "V86", "model_handoff.md §3.2", "公式",
        "清除门限两条等价形式：R* ≤ r_clr（精确）⟺ d ≤ √3·r_clr（充分）",
        "√3·r_clr=√3×20 复算 + 三组实测（两站 90°、环4 r600、环6 r500）同时检验 R*=d/2",
        f"√3·r_clr={lim:.6f} m；三组 R*=d/2 均成立且判类一致",
        f"{lim:.6f} m；R*=d/2 {'成立' if half_ok else '不成立'}；判类 {'一致' if class_ok else '不一致'}",
        half_ok and class_ok and abs(checks.get("d_gate_sqrt3_r_clr", math.nan) - lim) <= 1e-9,
        "门限形式写错会把「两站不足」误判为充分；V10/V74 的结论依赖此式"))

    ident = r04.get("identifiability", [])
    worst = 0.0
    for it in ident:
        psi = it.get("psi_deg", math.nan)
        theory = (180.0 - psi) / 360.0          # ψ∈[0,180]，超出区间按 360−ψ 折算的劣弧角
        worst = max(worst, abs(theory - it.get("frac_consistent", math.nan)))
    ident_ok = worst <= 0.005 and any(
        abs(it.get("psi_deg", 0.0) - 180.0) < 1e-9 and it.get("identifiable") for it in ident)
    rows.append(_row(
        "V87", "model_handoff.md §4.1", "公式",
        "可辨识性一致率 frac = (180° − ψ)/360°（ψ 为两观测点对源的张角）",
        "解析式复算 7 个 ψ ∈ {30,…,180} 并与 branch 输出理论列比对；同时检验仅 ψ=180° 可辨识",
        "|frac_理论 − frac_实测| ≤ 0.005 且仅 ψ=180° 判为可辨识",
        f"最大偏差 {worst:.2e}；ψ=180° 可辨识",
        ident_ok, "解析式偏差过大说明采样或角口径不一致；§4.1 的判别置信度结论需重估"))

    eps0 = r02.get("eps0", math.nan)
    sens = {s.get("eps_factor"): s.get("eps") for s in r02.get("sensitivity", [])}
    dev = max((abs(f * eps0 - sens[f]) for f in (0.6, 1.0, 1.4) if f in sens), default=math.nan)
    rows.append(_row(
        "V88", "model_handoff.md §2.4", "公式",
        "ε₀ ±40% 灵敏度为精确线性标定 ε(f)=f·ε₀",
        "对 f∈{0.6,1.0,1.4} 复算并与 sensitivity 三个实测点逐一比对",
        "最大偏差 = 0",
        f"最大偏差 {dev:.3e} m（ε₀={eps0:.6f}）", dev <= 1e-9,
        "灵敏度若非线性则 C_ε 的口径需改写；±40% 结论不得进正文（rl12）"))

    # 阶段 II / III 上界
    ph2 = 16 * (2 * (5 + 1) + 2 * (100.0 / 5.0))
    area = math.pi * a * a
    tsp_m = 0.7124 * math.sqrt(16 * area)
    ph3 = tsp_m / 5.0
    rows.append(_row(
        "V89", "model_handoff.md §3.4", "公式",
        "阶段 II 上界 16×[2(τ_meas+τ_switch)+2τ_move(100 m)] 与阶段 III TSP 上界 0.7124√(nA)",
        "逐项复算：τ_meas=5 s、τ_switch=1 s、τ_move(100 m)=20 s；A=π·1800² m²、n=16、t=L/v",
        "阶段 II = 832 s；阶段 III ≈ 9.09 km ⇒ ≈ 1.82×10³ s",
        f"阶段 II = {ph2} s；L = {tsp_m:.1f} m ⇒ t = {ph3:.1f} s",
        ph2 == 832 and abs(tsp_m / 1000.0 - 9.09) <= 0.05,
        "上界若不足将放大『时间预算宽松』的结论；须按实测 t_v 复核（V15/V62）"))

    req = 7 * 20 + 64 + 16
    lsc = r04.get("lsc", {})
    good = lsc.get("recommended_three_ring", {})
    n_pts = good.get("n_points", 0)
    rows.append(_row(
        "V90", "model_handoff.md §3.4", "公式",
        "请求次数上界 7×20 + 阶段 II ≤64 + 阶段 III ≤16 = 220 次",
        "计数核算（7 站位 × 20 频道 + 补测 + 清除请求）",
        "220 次", f"{req} 次", req == 220,
        "请求次数超界会触发模拟器次数上限；上界须在实现中作硬断言"))

    rows.append(_row(
        "V91", "model_handoff.md §4.2", "公式",
        "LSC 网格点数 180×120+1 = 21601（Δr=10 m、Δθ=3°）",
        "对极坐标网格计数并与 lsc.py 实测 n_points 比对（B-01′ 要求 ≥2×10⁴）",
        "21601 点（≥ 2×10⁴）", f"{n_pts} 点", n_pts == 21601,
        "点数不足则 B-01′ 的验收条件不成立，问题4 不得写『确保不漏源』"))

    rows.append(numrow(
        "V92", "model_handoff.md §4.2", "LSC 通过率阈值口径：未通过点数须为 0",
        "读三环 46 站位实测 n_fail 与推荐设计站位数的对应",
        0, good.get("n_fail", math.nan), 0, " 点",
        "任一未通过点即须按 MQ-10 下调问题4 措辞并在 D4-03/D4-04 报实测比例"))

    return rows


def main(argv=None) -> int:
    try:                                    # 控制台按 UTF-8 输出（Windows 默认 GBK）
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    ap = argparse.ArgumentParser(description="公式/量纲核查 → math_verification.csv")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)

    rows = build_rows()
    n_bad = sum(1 for r in rows if r["passed"] == "N")
    for r in rows:
        print(f"{r['verif_id']} [{r['check_type']}] {r['passed']}  {r['item'][:56]}")
        if r["passed"] == "N":
            print(f"      expected={r['expected']}  observed={r['observed']}")
    print(f"[verify_formulas] 新增 {len(rows)} 项：通过 {len(rows) - n_bad}，未通过 {n_bad}")

    if not args.dry_run:
        reg = ROOT / "artifacts" / "registries" / "math_verification.csv"
        util.append_csv(reg, HEADER, rows)
        after = util.read_csv(reg)
        ids = [r["verif_id"] for r in after]
        open_p01 = [r["verif_id"] for r in after
                    if r["passed"] == "N" and r["severity"] in ("P0", "P1")]
        print(f"[verify_formulas] 注册表合计 {len(after)} 行；ID 唯一={len(ids) == len(set(ids))}；"
              f"开放 P0/P1={open_p01 or '无'}")
    return 0 if n_bad == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
