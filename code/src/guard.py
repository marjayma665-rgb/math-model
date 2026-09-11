#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""guard.py —— 现实时间守卫（B-02，model_handoff §3.4 / MQ-16）。

规则（强制）：
1. 每次 ``/enter`` 后**读取** ``remaining_real_duration_s``，以
   ``min(它, 1200)`` 作为真实预算，**不得固定假定 1200**；
2. 每完成一个动作后检查余量：余量 < 预估剩余循环耗时 × 1.5 ⇒ 立即降级为
   「就近清除 + 安全退出」并记录日志；
3. 单次决策计算量 ≤ 1e5 基本运算（禁控制回路内做全局重优化）。
"""
from __future__ import annotations

import time


class RealTimeGuard:
    def __init__(self, remaining_real_s: float, safety: float = 1.5, max_real_s: float = 1200.0):
        self.budget = min(float(remaining_real_s), float(max_real_s))
        self.safety = float(safety)
        self.t0 = time.monotonic()
        self.degraded = False
        self.log = []

    # ---- 时钟 ---- #
    def elapsed(self) -> float:
        return time.monotonic() - self.t0

    def remaining(self) -> float:
        return self.budget - self.elapsed()

    # ---- 判据 ---- #
    def need_degrade(self, est_loop_s: float) -> bool:
        return self.remaining() < float(est_loop_s) * self.safety

    def check(self, est_loop_s: float, tag: str = "") -> bool:
        """返回 True 表示**需要降级**（并记录日志）。"""
        need = self.need_degrade(est_loop_s)
        if need and not self.degraded:
            self.degraded = True
            self.log.append({"event": "degrade", "tag": tag, "elapsed": self.elapsed(),
                             "remaining": self.remaining(), "est_loop_s": est_loop_s})
        elif need:
            self.log.append({"event": "degrade_hold", "tag": tag, "remaining": self.remaining()})
        return need

    def summary(self) -> dict:
        return {"budget_s": self.budget, "elapsed_s": self.elapsed(),
                "remaining_s": self.remaining(), "safety": self.safety,
                "degraded": self.degraded, "n_events": len(self.log)}


class VirtualGuard:
    """虚拟时间余量守卫（360000 s 上界）。"""

    def __init__(self, max_virtual_s: float = 360000.0):
        self.max_virtual_s = float(max_virtual_s)

    def remaining(self, t_v: float) -> float:
        return self.max_virtual_s - float(t_v)

    def need_degrade(self, t_v: float, est_loop_s: float, safety: float = 1.5) -> bool:
        return self.remaining(t_v) < float(est_loop_s) * safety
