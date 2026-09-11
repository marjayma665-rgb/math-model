#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""poc_guard.py —— PoC：现实/虚拟时间守卫（B-02，model_handoff §3.4 / MQ-16）。

断言
----
1. 预算**取自** ``/enter`` 的 ``remaining_real_duration_s``，且被 ``min(·,1200)`` 截断；
   ``remaining_real=300`` ⇒ 预算 300（**不得**固定假定 1200）；
2. 判据 ``余量 < 预估剩余循环耗时 × 1.5`` ⇒ 降级；否则不降级；
3. 真实计时：预算 0.25 s 下做完动作后余量转负 ⇒ 降级（且只记一次 degrade 事件）；
4. 虚拟守卫：``360000 − t_v < 1.5·est`` 才降级；
5. 降级后仍能「就近清除 + 安全退出」（在 q3_search 的守卫演示中复核）。
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from guard import RealTimeGuard, VirtualGuard        # noqa: E402
from robot import LocalTransport, RobotClient        # noqa: E402
from simulator import Arena, Source                  # noqa: E402


def main() -> int:
    checks = []

    def ck(name, cond, detail=""):
        checks.append((name, bool(cond), detail))

    # ---- 1. 预算读取来源 ---- #
    arena = Arena([Source(3, 100.0, 0.0, "omni", 1000.0)], seed=0, remaining_real=300.0)
    rc = RobotClient(LocalTransport(arena), "team")
    ent = rc.enter()
    g = RealTimeGuard(ent.get("remaining_real_duration_s"))
    ck("预算取自 /enter（remaining_real=300）", abs(g.budget - 300.0) < 1e-9, f"budget={g.budget}")

    g2 = RealTimeGuard(9999.0)
    ck("预算被 min(·,1200) 截断", abs(g2.budget - 1200.0) < 1e-9, f"budget={g2.budget}")

    ck("max_virtual_duration_s=360000", ent.get("max_virtual_duration_s") == 360000.0)

    # ---- 2. 判据 ---- #
    gbig = RealTimeGuard(1200.0)
    ck("余量充足 ⇒ 不降级", gbig.need_degrade(10.0) is False)
    ck("余量 < 1.5·est ⇒ 降级", RealTimeGuard(0.01).need_degrade(1.0) is True)
    ck("边界：余量>1.5·est ⇒ 不降级", RealTimeGuard(1.6).need_degrade(1.0) is False)
    ck("边界：余量略<1.5·est ⇒ 降级（严格小于）", RealTimeGuard(1.5).need_degrade(1.001) is True)

    # ---- 3. 真实计时 + 单次 degrade 事件 ---- #
    gt = RealTimeGuard(0.25)
    assert gt.check(0.01, "pre") is False
    time.sleep(0.30)
    ck("真实计时：预算耗尽后 check ⇒ 降级", gt.check(0.01, "post") is True)
    ck("degrade 事件只记一次", sum(1 for e in gt.log if e["event"] == "degrade") == 1)
    ck("summary.degraded=True", gt.summary()["degraded"] is True)

    # ---- 4. 虚拟守卫 ---- #
    vg = VirtualGuard(360000.0)
    ck("虚拟余量充足 ⇒ 不降级", vg.need_degrade(100000.0, 20000.0) is False)
    ck("360000−t_v < 1.5·est ⇒ 降级", vg.need_degrade(350000.0, 20000.0) is True)
    ck("remaining(t_v) 正确", abs(vg.remaining(60000.0) - 300000.0) < 1e-9)

    # ---- 5. 退出仍可安全结束 ---- #
    x = rc.exit()
    ck("降级路径亦可 /exit", x.get("exit_reason") == "user_exit")

    n_ok = sum(1 for _, ok, _ in checks if ok)
    for name, ok, detail in checks:
        print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + (f"   ({detail})" if detail else ""))
    print(f"[poc_guard] {n_ok}/{len(checks)} 通过")
    return 0 if n_ok == len(checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())
