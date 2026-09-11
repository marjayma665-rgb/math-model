#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""run_official.py —— 正式测试一键入口（问题 3 / 问题 4）。

把演练用的三段式策略（**扫频 → 交会定位 → 清除巡游**）原样接到真 HTTP 接口上：

    【官方模拟器】 http://127.0.0.1:2026
    （模拟器里点了「问题3/4 演练测试」或「正式测试」、且界面提示"接口已就绪"之后）

四种用法
--------
1) 探测接口是否就绪（不发任何动作，无副作用，随时可跑）：
       python code/run_official.py --check
2) 只看计划（不发请求，确认站位与预计规模）：
       python code/run_official.py --problem q3 --dry-run
3) 本地彩排（起本地忠实模拟器 + **真 HTTP 请求**，全流程走一遍，不占用正式测试机会）：
       python code/run_official.py --problem q3 --rehearsal --sources 16
       python code/run_official.py --problem q4 --rehearsal --sources 16
4) 正式测试（模拟器点「正式测试」→ 等"接口已就绪"→ 立刻执行）：
       python code/run_official.py --problem q3 --robot-id "<参赛队号>"

输出（每次运行一个新目录）：code/outputs/OFFICIAL_<问题>_<时间戳>/
    summary.json   统计量（含填表卡片字段）
    指令序列.csv   全部请求的 request_id / 位置 / 频道 / 响应
                   （附件1 要求"程序应自行记录指令序列与响应"）
    填表卡片.txt   人可读，直接抄进论文表 1 / 表 2

协议纪律（附件2 §5，由 ``robot.py`` 保证）：新动作新 ``request_id``、逐次等待不并发、
重试复用原 ``request_id`` 与原报文、``robot_id`` 用参赛队号。
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path

SRC = Path(__file__).resolve().parent / "src"
sys.path.insert(0, str(SRC))

import config as C                      # noqa: E402
import lsc as L                         # noqa: E402
import q3_search as Q3                  # noqa: E402
import util                             # noqa: E402
from guard import RealTimeGuard, VirtualGuard          # noqa: E402
from robot import HTTPTransport, RobotClient           # noqa: E402

try:                                    # 中文控制台兜底
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:                       # pragma: no cover
    pass

CHANNELS = tuple(range(1, 21))
D_GATE_DEFAULT = Q3.D_GATE              # 与 R03 演练口径一致（40.0 m）
D_GATE_DESIGN = math.sqrt(3.0) * C.CLEAR_R   # 设计口径 √3·r_clr = 34.6410 m


# --------------------------------------------------------------------------- #
# 记录指令序列的客户端（附件1：程序应自行记录指令序列与响应）
# --------------------------------------------------------------------------- #
class TrailClient(RobotClient):
    """在 ``RobotClient`` 之上记录每一次请求的报文、request_id、响应与墙钟时间。"""

    def __init__(self, transport, robot_id):
        super().__init__(transport, robot_id)
        self.trail: list[dict] = []
        self._t0 = time.monotonic()
        self._pending: dict = {}

    def _base(self, tag: str) -> dict:
        p = super()._base(tag)
        self._pending = p
        return p

    def _log(self, path, pos, r):
        self.trail.append({
            "seq": len(self.trail) + 1,
            "path": path,
            "request_id": self._pending.get("request_id", ""),
            "x": "" if pos is None else round(float(pos[0]), 3),
            "y": "" if pos is None else round(float(pos[1]), 3),
            "channel": self._pending.get("channel", ""),
            "accepted": bool(r.accepted),
            "http_status": int(r.http_status),
            "result": (r.get("measure_result") or r.get("clear_result")
                       or r.get("exit_reason") or ("accepted_false" if not r.accepted else "ok")),
            "svd_deg": "" if r.get("svd_deg") is None else r.get("svd_deg"),
            "virtual_time_s": round(r.virtual_time_s, 3),
            "wall_ms": int((time.monotonic() - self._t0) * 1000),
        })

    # ---- 4 条指令（透传 + 记录） ---- #
    def enter(self):
        r = super().enter()
        self._log("/enter", None, r)
        return r

    def measure(self, x, y, channel):
        r = super().measure(x, y, channel)
        self._log("/measure", (x, y), r)
        return r

    def clear(self, x, y, channel):
        r = super().clear(x, y, channel)
        self._log("/clear", (x, y), r)
        return r

    def exit(self):
        r = super().exit()
        self._log("/exit", None, r)
        return r


# --------------------------------------------------------------------------- #
# 站位与计划
# --------------------------------------------------------------------------- #
def stations_for(problem: str, tour: bool = False):
    if problem == "q3":
        st = [(float(x), float(y)) for x, y in Q3.plan_stations()]
        name = f"问题3 七站位环（原点 + 6 站 @ ρ*={C.STATION_RHO} m）"
    else:
        st = [(float(x), float(y)) for x, y in L.lsc_design()]
        name = "问题4 LSC 三环 46 站位（800×8 + 1300×14 + 1850×24）"
    if tour:                                     # 可选：最近邻重排，减少走空路
        pts = [tuple(p) for p in st]
        st = [pts[i] for i in Q3.tsp_order(pts, start=(0.0, 0.0))]
        name += " + 最近邻巡游序"
    return st, name


def print_plan(problem, stations, name, max_extra):
    n_st = len(stations)
    est_v = n_st * 119.0
    print("=" * 74)
    print(f"【计划】 {name}")
    print(f"  站位数        : {n_st}")
    print(f"  阶段 I 请求数  : {n_st} 站 × 20 频道 = {n_st * 20}")
    print(f"  阶段 I 虚拟耗时: ≈ {est_v:.0f} s（每站 119 s = 19 次切换 + 20 次检测）")
    print(f"  阶段 II 追加   : 每频道最多 {max_extra} 次检测（d > {D_GATE_DEFAULT:.1f} m 时触发）")
    print(f"  阶段 III 清除  : ≤ 20 频道 × (1 + 驱动步数上限 {Q3.MAX_DRIVE_STEPS}) 次")
    print(f"  请求数上界     : ≈ {n_st * 20 + 20 * max_extra + 20 * (1 + Q3.MAX_DRIVE_STEPS)} 次")
    print(f"  现实时间风险   : 极低（本地彩排可实测；上限 1200 s / 窗口 25 min）")
    print("=" * 74)


# --------------------------------------------------------------------------- #
# 主流程：三段式（与演练同一套逻辑，只是换成 HTTP 传输）
# --------------------------------------------------------------------------- #
def run_test(problem, rc, stations, *, max_extra=2, d_gate=D_GATE_DEFAULT, verbose=True):
    t_enter_wall = time.monotonic()
    ent = rc.enter()
    if not ent.accepted:
        raise RuntimeError("`/enter` 被拒绝（accepted=false）：接口未开放 / 队号未注册 / 本局已开始")
    budget = ent.get("remaining_real_duration_s", C.MAX_REAL_S)
    guard = RealTimeGuard(budget)
    vguard = VirtualGuard(ent.get("max_virtual_duration_s", C.MAX_VIRTUAL_S))
    print(f"[/enter] 成功  accepted=True  预算 remaining_real_duration_s={budget} s  "
          f"虚拟上限={ent.get('max_virtual_duration_s')} s  虚拟时间={ent.virtual_time_s:.1f} s")

    obs = {c: [] for c in range(1, 21)}
    near_pos: dict[int, tuple] = {}
    degraded = False

    # ---- 阶段 I：覆盖式扫描 ---- #
    t0 = time.monotonic()
    n_meas = 0
    for pi, p in enumerate(stations):
        avg_real = guard.elapsed() / max(1, n_meas)
        est_real = avg_real * 20.0 * (len(stations) - pi)
        est_virt = 119.0 * (len(stations) - pi)
        if (guard.check(est_loop_s=est_real, tag=f"station{pi}")
                or vguard.need_degrade(rc.virtual_time_s, est_virt)):
            degraded = True
            print(f"[警告] 触发时间守卫（现实剩余 {guard.remaining():.1f} s）⇒ 降级：就地转入清除")
            break
        if verbose and (pi % 5 == 0 or pi == len(stations) - 1):
            print(f"  [阶段I] 站位 {pi + 1}/{len(stations)}  ({p[0]:.0f},{p[1]:.0f})  "
                  f"虚拟时间={rc.virtual_time_s:.1f} s  墙钟={time.monotonic() - t0:.2f} s")
        for c in CHANNELS:
            r = rc.measure(p[0], p[1], c)
            n_meas += 1
            if not r.accepted:
                print(f"  [警告] /measure 被拒（channel={c}）⇒ 跳过该点")
                continue
            mr = r.get("measure_result")
            if mr == "direction":
                obs[c].append((p, float(r["svd_deg"])))
            elif mr == "near":
                near_pos[c] = p

    # ---- 阶段 II：交会定位（含追加检测点） ---- #
    targets, r_search, locate_info = {}, {}, {}
    for c in CHANNELS:
        if c in near_pos:
            targets[c] = near_pos[c]
            r_search[c] = 0.0
            locate_info[c] = {"d": 0.0, "n_obs": 0, "n_extra": -1, "source": "near", "r_star": 0.0}
            continue
        O = obs[c]
        if not O:
            continue
        adds = 0
        res, d, ctr, r_star = Q3.solve_region(O)
        while (not math.isfinite(d) or d > d_gate) and adds < max_extra and not degraded:
            base, phi = O[-1]
            ang = math.radians(phi + 90.0)          # 垂直于最后一条示向度外移 425 m
            q = (base[0] + Q3.EXTRA_OFFSET * math.cos(ang),
                 base[1] + Q3.EXTRA_OFFSET * math.sin(ang))
            r = rc.measure(q[0], q[1], c)
            if not r.accepted:
                break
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
            res, d, ctr, r_star = Q3.solve_region(O)
        if c not in targets:
            targets[c] = ctr if ctr is not None else O[0][0]
            r_search[c] = r_star if math.isfinite(r_star) else 600.0
            locate_info[c] = {"d": d if math.isfinite(d) else None, "n_obs": len(O),
                              "n_extra": adds, "source": "intersection",
                              "r_star": r_star if math.isfinite(r_star) else None}
    print(f"  [阶段II] 检出频道 {len(targets)} 个："
          f"{sorted(targets)}")

    # ---- 阶段 III：清除巡游 ---- #
    tgt_ids = sorted(targets)
    seq = [tgt_ids[i] for i in Q3.tsp_order([targets[c] for c in tgt_ids])]
    if degraded:                                 # 降级：就近优先
        seq.sort(key=lambda c: math.dist((0.0, 0.0), targets[c]))
    cleared_channels, fail_channels = [], []
    for ci, c in enumerate(seq):
        avg_real = guard.elapsed() / max(1, n_meas)
        if guard.check(est_loop_s=avg_real * 4.0 * (len(seq) - ci), tag=f"clear{c}"):
            degraded = True
        ok, steps = Q3.clear_source(rc, c, targets[c], r_search.get(c, 40.0))
        (cleared_channels if ok else fail_channels).append(c)
        if verbose:
            print(f"  [阶段III] 频道 {c:>2}: {'成功' if ok else '失败'}（{steps} 次尝试）  "
                  f"虚拟时间={rc.virtual_time_s:.1f} s")

    ex = rc.exit()
    t_real = time.monotonic() - t_enter_wall
    vt_total = ex.virtual_time_s if ex.virtual_time_s > 0 else rc.virtual_time_s
    n_cleared = len(cleared_channels)
    return {
        "problem": problem,
        "entered": True,
        "n_cleared": n_cleared,
        "clear_ratio_of_detected": n_cleared / max(1, len(targets)),
        "t_v_total": round(vt_total, 3),
        "t_v_avg": round(vt_total / max(1, n_cleared), 3),
        "t_real_program_s": round(t_real, 3),
        "n_requests": len(rc.trail),
        "n_stations": len(stations),
        "n_detected_channels": len(targets),
        "cleared_channels": cleared_channels,
        "fail_channels": fail_channels,
        "degraded": degraded,
        "budget_s": budget,
        "guard": guard.summary(),
        "locate_info": {str(k): v for k, v in locate_info.items()},
        "exit": {"accepted": ex.accepted, "http_status": ex.http_status,
                 "exit_reason": ex.get("exit_reason"), "virtual_time_s": ex.virtual_time_s},
    }


# --------------------------------------------------------------------------- #
# 填表卡片
# --------------------------------------------------------------------------- #
def write_card(out_dir: Path, problem, res, station_name, base_url, robot_id, rehearsal):
    tag = "问题 3" if problem == "q3" else "问题 4"
    tbl = "表 1" if problem == "q3" else "表 2"
    lines = [
        "=" * 68,
        f"  {tbl} 填表卡片（{tag}）" + ("   【本地彩排，不可用于上交】" if rehearsal else ""),
        "=" * 68,
        f"  清除干扰源个数        : {res['n_cleared']}",
        f"  平均定位清除时间 (秒) : {res['t_v_avg']:.1f}",
        f"  程序运行时间 (秒)     : {res['t_real_program_s']:.1f}",
        f"  测试案例编码          : ________________  ← 从模拟器界面手抄",
        "-" * 68,
        f"  定位清除总时间 t_v    : {res['t_v_total']:.1f} s（虚拟时间口径）",
        f"  检出频道数            : {res['n_detected_channels']}",
        f"  清除失败频道          : {res['fail_channels'] if res['fail_channels'] else '无'}",
        f"  是否触发时间降级      : {'是' if res['degraded'] else '否'}",
        f"  请求总数              : {res['n_requests']}",
        f"  站位数                : {res['n_stations']}（{station_name}）",
        f"  接口                  : {base_url}   robot_id={robot_id}",
        "=" * 68,
    ]
    txt = "\n".join(lines) + "\n"
    (out_dir / "填表卡片.txt").write_text(txt, encoding="utf-8")
    print(txt)
    if not rehearsal:
        print("下一步（照做即可）：")
        print("  1) 到模拟器界面抄下【测试案例编码】，填到上面的空行")
        print("  2) 打开模拟器的『日志列表』→ 导出本次正式日志（**不要改文件名**）→ 放入支撑材料")
        print(f"  3) 把本目录（{util.rel(out_dir)}）作为『机器狗行为记录』一并放入支撑材料")
        print("  4) 把上面 4 个数字抄进论文 " + tbl + "（paper/tables/t1-official-test.tex）")
        print("=" * 68)


# --------------------------------------------------------------------------- #
# --check：探测接口是否就绪（无副作用）
# --------------------------------------------------------------------------- #
def check_ready(base_url, timeout):
    tp = HTTPTransport(base_url, timeout=timeout)
    try:
        r = tp.post("/probe-not-a-real-endpoint", {})
    except Exception as e:                       # URLError / ConnectionError / Timeout
        print(f"[未就绪] 连不上 {base_url} —— {type(e).__name__}: {e}")
        print("  可能原因（按概率排序）：")
        print("   1. 模拟器还没点『演练/正式测试』，或还处在 5 秒倒计时里 ⇒ 接口此时**本就未开放**")
        print("   2. 测试已结束 / 已 /exit ⇒ 接口已关闭")
        print("   3. 端口不是 2026（用 --base-url 指定实际端口）")
        print("   4. 模拟器没启动")
        return 2
    print(f"[已就绪] {base_url} 可达（HTTP {r.http_status}）—— 可以启动正式程序了")
    return 0


# --------------------------------------------------------------------------- #
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="正式测试一键入口（问题3 / 问题4）",
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--problem", choices=["q3", "q4"], default="q3")
    ap.add_argument("--base-url", default="http://127.0.0.1:2026")
    ap.add_argument("--robot-id", default="team", help="正式测试必须填**参赛队号**")
    ap.add_argument("--check", action="store_true", help="只探测接口是否就绪（无副作用）")
    ap.add_argument("--dry-run", action="store_true", help="只打印计划，不发任何请求")
    ap.add_argument("--rehearsal", action="store_true",
                    help="本地彩排：起本地忠实模拟器 + 真 HTTP 请求（不占正式机会）")
    ap.add_argument("--port", type=int, default=2026, help="彩排时的本地端口")
    ap.add_argument("--sources", type=int, default=16, help="彩排源数（10–16）")
    ap.add_argument("--seed", type=int, default=C.SEED)
    ap.add_argument("--max-extra", type=int, default=2, help="每频道追加检测点上限")
    ap.add_argument("--d-gate", type=float, default=D_GATE_DEFAULT,
                    help=f"追加检测点的直径门限（演练口径 {D_GATE_DEFAULT} m；设计口径 {D_GATE_DESIGN:.4f} m）")
    ap.add_argument("--tour", action="store_true", help="阶段 I 站位按最近邻重排（省时间，数字会变）")
    ap.add_argument("--timeout", type=float, default=5.0)
    args = ap.parse_args(argv)

    stations, station_name = stations_for(args.problem, tour=args.tour)

    if args.check:
        return check_ready(args.base_url, args.timeout)

    if args.dry_run:
        print_plan(args.problem, stations, station_name, args.max_extra)
        print(f"  robot_id = {args.robot_id}    base_url = {args.base_url}")
        print("\n（--dry-run 未发送任何请求；去掉该参数即真实执行）")
        return 0

    srv = None
    if args.rehearsal:                            # 启动本地忠实模拟器（真 HTTP）
        from scenario import mixed_scenario, random_scenario
        from simulator import Arena, serve
        if args.problem == "q3":
            srcs = random_scenario(args.sources, args.seed + 100)
        else:
            srcs = mixed_scenario(args.sources, args.seed + 200)
        srv, _ = serve(Arena(srcs, seed=args.seed), port=args.port)
        base_url = f"http://127.0.0.1:{args.port}"
        time.sleep(0.3)
        print(f"【本地彩排】已在 {base_url} 起本地忠实模拟器：{len(srcs)} 源"
              f"（定向 {sum(1 for s in srcs if s.kind == 'dir')} 个）")
        print("           注意：彩排结果**不能**用于上交，只用于验证程序与流程。")
    else:
        base_url = args.base_url

    if args.robot_id == "team" and not args.rehearsal:
        print("[警告] --robot-id 仍是默认值 'team'；正式测试必须填**参赛队号**。"
              f"（现在按 '{args.robot_id}' 执行）")

    print_plan(args.problem, stations, station_name, args.max_extra)
    print(f"  robot_id = {args.robot_id}    base_url = {base_url}")
    print("-" * 74)

    tag = f"OFFICIAL_{args.problem}_{time.strftime('%Y%m%d-%H%M%S')}"
    out_dir = util.outdir(tag)
    tp = HTTPTransport(base_url, timeout=args.timeout)
    rc = TrailClient(tp, args.robot_id)

    try:
        res = run_test(args.problem, rc, stations, max_extra=args.max_extra, d_gate=args.d_gate)
    except Exception as e:
        print(f"\n[中断] {type(e).__name__}: {e}")
        util.write_csv(out_dir / "指令序列.csv",
                       ["seq", "path", "request_id", "x", "y", "channel", "accepted",
                        "http_status", "result", "svd_deg", "virtual_time_s", "wall_ms"],
                       rc.trail)
        print(f"已保存已发出的 {len(rc.trail)} 条请求到 {util.rel(out_dir / '指令序列.csv')}")
        return 3

    util.write_csv(out_dir / "指令序列.csv",
                   ["seq", "path", "request_id", "x", "y", "channel", "accepted",
                    "http_status", "result", "svd_deg", "virtual_time_s", "wall_ms"],
                   rc.trail)
    summary = dict(res)
    summary.update({
        "run_tag": tag,
        "problem_name": station_name,
        "base_url": base_url,
        "robot_id": args.robot_id,
        "rehearsal": bool(args.rehearsal),
        "d_gate": args.d_gate,
        "d_gate_design": D_GATE_DESIGN,
        "max_extra": args.max_extra,
        "tour": bool(args.tour),
    })
    util.save_json(tag, "summary.json", summary)
    write_card(out_dir, args.problem, res, station_name, base_url, args.robot_id,
               args.rehearsal)
    print(f"输出目录：{util.rel(out_dir)}")

    if srv is not None:
        srv.shutdown()
    return 0 if (not res["fail_channels"] and not res["degraded"]) else 1


if __name__ == "__main__":
    raise SystemExit(main())
