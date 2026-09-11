#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""simulator.py —— 本地忠实模拟器（附件2 通信接口的可执行复刻）。

用途
----
1. 为 `tests/poc_*` 提供可跑的 4 条指令（`/enter /measure /clear /exit`）后端；
2. 为问题 3/4 的大规模演练测试提供**进程内**引擎（``LocalTransport``），
   避免真正起 HTTP 服务所带来的开销，同时保证「策略代码」与「PoC 代码」
   走**同一套语义**（同一 ``Arena`` 实现）。

忠实性依据（附件2 原文）
------------------------
* 虚拟时钟推进：``/enter``、``/exit`` 不推进；``/measure``、``/clear`` 推进（§4.1）；
* 移动耗时 = 相邻合法位置直线距离 / 5（§4.2）；
* 检测总耗时 = 移动 + 切换(仅当 channel≠当前频道，1 s) + 检测动作(5 s)（§4.3）；
* 清除总耗时 = 移动 + (未发现 3 s | 成功 5 s)；``/clear`` 不切频道、不产生频道耗时（§4.4）；
* 近距离阈值 5 m（返回 ``near``，无 ``svd_deg``）；清除半径 20 m（§2.4）；
* 有效接收半径 R∈[1000,1500]，接口不返回；定向源覆盖角 180°（两侧各 90°，含边界）（§2.1/2.2）；
* 示向度误差 ∈[-1°,1°]，**同一地点重复检测误差固定**（正文附录2 / A08）；
* 坐标分量 |·|≤2×10⁶，越界 HTTP 400；``arena_id`` 必须为 ``"default"``；
  未知 JSON 字段 → HTTP 200 + ``accepted=false``（§1.1/§5.1）。

官方计时示例（附件2 §10）的复现基准：105 / 111 / 194 / 199 s，见
``tests/poc_timing_example.py``。
"""
from __future__ import annotations

import hashlib
import json
import math
import threading
from dataclasses import dataclass, field, replace as _dc_replace
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# --------------------------------------------------------------------------- #
# 题面常量（附件2）
# --------------------------------------------------------------------------- #
ARENA_ID = "default"
SPEED = 5.0                 # m/s
MEASURE_ACTION_S = 5.0      # 检测动作耗时
SWITCH_CHANNEL_S = 1.0      # 切频道耗时
CLEAR_ACTION_S = 3.0        # 未发现目标的精确定位耗时
CLEAR_SUCCESS_S = 5.0       # 成功清除（定位 3 + 清除 2）
NEAR_R = 5.0                # 近距离阈值
CLEAR_R = 20.0              # 清除半径
COORD_LIMIT = 2.0e6         # 坐标分量上限
MAX_VIRTUAL_S = 360000.0    # 虚拟世界限时
MAX_REAL_S = 1200.0         # 现实程序运行上限
SVD_ERR_DEG = 1.0           # 示向度误差界

_CHANNELS = tuple(range(1, 21))
_ALLOWED_KEYS = {
    "/enter": {"arena_id", "robot_id", "request_id"},
    "/exit": {"arena_id", "robot_id", "request_id"},
    "/measure": {"arena_id", "robot_id", "request_id", "position", "channel"},
    "/clear": {"arena_id", "robot_id", "request_id", "position", "channel"},
}


def _norm360(a: float) -> float:
    return a % 360.0


def _ang_diff(a: float, b: float) -> float:
    """a-b 的最小角差，落在 (-180, 180]。"""
    return (a - b + 180.0) % 360.0 - 180.0


# --------------------------------------------------------------------------- #
# 干扰源
# --------------------------------------------------------------------------- #
@dataclass
class Source:
    """一个干扰源。``kind`` 取 ``omni`` / ``dir``；定向源朝向 ``heading``（°）。"""
    channel: int
    x: float
    y: float
    kind: str = "omni"
    R: float = 1000.0
    heading: float = 0.0
    cleared: bool = False

    def covers(self, qx: float, qy: float) -> bool:
        """测量点 q 是否落在覆盖角内（全向恒真；定向 |角差|≤90° 含边界）。"""
        if self.kind == "omni":
            return True
        b = math.degrees(math.atan2(qy - self.y, qx - self.x))
        return abs(_ang_diff(b, self.heading)) <= 90.0

    def dist(self, qx: float, qy: float) -> float:
        return math.hypot(qx - self.x, qy - self.y)

    def svd_error(self, qx: float, qy: float) -> float:
        """同一地点重复检测误差固定：位置量化后再哈希 ⇒ 复测结果可重复（A08）。"""
        key = f"{self.channel}|{self.x:.6f}|{self.y:.6f}|{round(qx, 3):.3f}|{round(qy, 3):.3f}"
        h = hashlib.sha256(key.encode("utf-8")).digest()
        u = int.from_bytes(h[:8], "big") / float(1 << 64)   # [0,1)
        return (u * 2.0 - 1.0) * SVD_ERR_DEG


# --------------------------------------------------------------------------- #
# 引擎
# --------------------------------------------------------------------------- #
class Arena:
    """单局状态的忠实引擎（不含 HTTP；HTTP 层只是它的薄封装）。"""

    def __init__(self, sources, *, seed: int = 0, robot_id: str = "team",
                 remaining_real: float = MAX_REAL_S):
        # 深拷贝并重置 cleared，避免多局之间源状态污染（每局独立）
        self.sources = [_dc_replace(s, cleared=False) for s in sources]
        self.seed = int(seed)
        self.robot_id = robot_id
        self.remaining_real_s = float(remaining_real)
        self.max_virtual_s = MAX_VIRTUAL_S
        self.max_real_s = MAX_REAL_S
        self.pos = (0.0, 0.0)
        self.vt = 0.0                      # 虚拟时钟
        self.cm = 1                        # 测向机当前频道
        self.entered = False
        self.exited = False
        self.exit_reason = None
        self.trace = []
        self._seen: dict[str, tuple] = {}
        self._lock = threading.Lock()

    # ---- 内部工具 ---- #
    def _move_time(self, x, y) -> float:
        return math.hypot(x - self.pos[0], y - self.pos[1]) / SPEED

    def _by_channel(self, channel: int):
        for s in self.sources:
            if s.channel == channel:
                return s
        return None

    # ---- 4 条指令 ---- #
    def enter(self) -> dict:
        if self.entered:
            return {"accepted": False}
        self.entered = True
        self.pos = (0.0, 0.0)
        self.vt = 0.0
        self.cm = 1
        return {
            "accepted": True,
            "virtual_time_s": self.vt,
            "max_virtual_duration_s": self.max_virtual_s,
            "max_real_duration_s": self.max_real_s,
            "remaining_real_duration_s": int(self.remaining_real_s),
        }

    def measure(self, x: float, y: float, channel: int) -> dict:
        if not self.entered or self.exited:
            return {"accepted": False}
        dt = self._move_time(x, y) + (SWITCH_CHANNEL_S if channel != self.cm else 0.0) + MEASURE_ACTION_S
        self.vt += dt
        self.pos = (float(x), float(y))
        self.cm = int(channel)
        s = self._by_channel(channel)
        if s is None or s.cleared:
            out = {"accepted": True, "virtual_time_s": self.vt, "measure_result": "no_signal"}
        else:
            d = s.dist(x, y)
            vis = s.covers(x, y)
            if d <= NEAR_R and vis:
                out = {"accepted": True, "virtual_time_s": self.vt, "measure_result": "near"}
            elif d <= s.R and vis:
                true_b = math.degrees(math.atan2(s.y - y, s.x - x))
                svd = _norm360(true_b + s.svd_error(x, y))
                out = {"accepted": True, "virtual_time_s": self.vt,
                       "measure_result": "direction", "svd_deg": round(svd, 2)}
            else:
                out = {"accepted": True, "virtual_time_s": self.vt, "measure_result": "no_signal"}
        self.trace.append(("measure", (x, y), int(channel), out))
        return out

    def clear(self, x: float, y: float, channel: int) -> dict:
        if not self.entered or self.exited:
            return {"accepted": False}
        s = self._by_channel(channel)
        ok = (s is not None) and (not s.cleared) and (s.dist(x, y) <= CLEAR_R)
        dt = self._move_time(x, y) + (CLEAR_SUCCESS_S if ok else CLEAR_ACTION_S)
        self.vt += dt
        self.pos = (float(x), float(y))
        if ok:
            s.cleared = True
            out = {"accepted": True, "virtual_time_s": self.vt, "clear_result": "success"}
        else:
            out = {"accepted": True, "virtual_time_s": self.vt, "clear_result": "no_target_in_range"}
        self.trace.append(("clear", (x, y), int(channel), out))
        return out

    def exit(self) -> dict:
        if not self.entered:
            return {"accepted": False}
        self.exited = True
        self.exit_reason = "user_exit"
        self.trace.append(("exit", None, None, {"exit_reason": "user_exit"}))
        return {"accepted": True, "virtual_time_s": self.vt, "exit_reason": "user_exit"}

    # ---- 统计 ---- #
    def n_cleared(self) -> int:
        return sum(1 for s in self.sources if s.cleared)

    def n_sources(self) -> int:
        return len(self.sources)


# --------------------------------------------------------------------------- #
# HTTP 层（仅在 PoC / 演练需要真起服务时使用）
# --------------------------------------------------------------------------- #
def _make_handler(arena: Arena, valid_robot_ids: set[str] | None):
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *a):   # 静默
            pass

        def _send(self, code: int, payload: dict):
            body = json.dumps(payload).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _reject(self, code: int, accepted=False):
            self._send(code, {"accepted": accepted, "real_timestamp_ms": 0, "virtual_time_s": 0})

        def do_POST(self):
            path = self.path
            if path not in _ALLOWED_KEYS:
                return self._reject(404)
            ctype = (self.headers.get("Content-Type") or "").split(";")[0].strip().lower()
            if ctype != "application/json":
                return self._reject(415)
            try:
                n = int(self.headers.get("Content-Length", "0"))
                raw = self.rfile.read(n)
                obj = json.loads(raw.decode("utf-8"))
            except Exception:
                return self._reject(400)
            if not isinstance(obj, dict):
                return self._reject(400)
            if not set(obj).issubset(_ALLOWED_KEYS[path]):
                return self._reject(200, accepted=False)
            if obj.get("arena_id") != ARENA_ID:
                return self._reject(200, accepted=False)
            rid = obj.get("request_id")
            if not isinstance(rid, str) or not rid:
                return self._reject(400)
            robot = obj.get("robot_id")
            if not isinstance(robot, str) or not robot:
                return self._reject(400)
            if valid_robot_ids is not None and robot not in valid_robot_ids:
                return self._reject(200, accepted=False)

            if path == "/enter":
                r = arena.enter()
            elif path == "/exit":
                r = arena.exit()
            else:
                pos, ch = obj.get("position"), obj.get("channel")
                if not isinstance(pos, dict) or set(pos) - {"x", "y"} or "x" not in pos or "y" not in pos:
                    return self._reject(400)
                x, y = pos.get("x"), pos.get("y")
                if not isinstance(x, (int, float)) or not isinstance(y, (int, float)):
                    return self._reject(400)
                if not math.isfinite(x) or not math.isfinite(y) or abs(x) > COORD_LIMIT or abs(y) > COORD_LIMIT:
                    return self._reject(400)
                if not isinstance(ch, int) or isinstance(ch, bool) or ch not in _CHANNELS:
                    return self._reject(400)
                with arena._lock:
                    r = arena.measure(x, y, ch) if path == "/measure" else arena.clear(x, y, ch)
            r.setdefault("real_timestamp_ms", 0)
            self._send(200, r)

        def do_GET(self):
            self._reject(405)

    return Handler


def serve(arena: Arena, port: int = 2026, valid_robot_ids=None):
    """起一个本地 HTTP 服务（阻塞）。返回 (server, thread)。"""
    srv = ThreadingHTTPServer(("127.0.0.1", port), _make_handler(arena, valid_robot_ids))
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    return srv, t


# --------------------------------------------------------------------------- #
# CLI：``python code/src/simulator.py --port 2026 --demo``
# --------------------------------------------------------------------------- #
def _main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description="本地忠实模拟器（附件2 复刻）")
    ap.add_argument("--port", type=int, default=2026)
    ap.add_argument("--demo", action="store_true", help="空场景，用于复现官方计时示例")
    ap.add_argument("--sources", type=int, default=0)
    args = ap.parse_args(argv)

    srcs = []
    if not args.demo and args.sources:
        import random
        rng = random.Random(0)
        chans = rng.sample(list(_CHANNELS), args.sources)
        for c in chans:
            r = 1800.0 * math.sqrt(rng.random())
            th = rng.uniform(0, 360)
            srcs.append(Source(c, r * math.cos(math.radians(th)), r * math.sin(math.radians(th)),
                               "omni", rng.uniform(1000, 1500)))
    arena = Arena(srcs, seed=0)
    srv, _ = serve(arena, args.port)
    print(f"[simulator] 监听 http://127.0.0.1:{args.port}  源数={len(srcs)}  (Ctrl+C 退出)")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    raise SystemExit(_main())
