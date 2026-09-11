#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""poc_contract.py —— PoC：附件2 通信契约（4 条指令 + 全部分支语义）。

覆盖
----
* 正常路径：``/enter /measure /clear /exit`` 的字段与 ``virtual_time_s`` 推进；
* ``/measure`` 三态：``direction``（含 ``svd_deg``）/ ``near`` / ``no_signal``；
* ``/clear`` 两态：``success``（≤20 m）/ ``no_target_in_range``；
* 错误分支：**HTTP 400**（频道越界、坐标超 2×10⁶、坏 JSON、缺字段）、
  **HTTP 404**（未知路径）、**HTTP 405**（GET）、**415**（Content-Type 非 JSON）、
  **HTTP 200 + accepted=false**（未知字段、``arena_id`` 不符）；
* 生命周期：``/exit`` 后一切动作 ``accepted=false``。

以 HTTP 层运行（``serve`` + ``HTTPTransport``），证明 PoC 与正式测试同构。
"""
from __future__ import annotations

import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from robot import HTTPTransport, RobotClient          # noqa: E402
from simulator import Arena, Source, serve            # noqa: E402

PORT = 20261
BASE = f"http://127.0.0.1:{PORT}"


def _raw(path, body, ctype="application/json", method="POST"):
    """原始请求（用于制造非法报文）。返回 (http_status, dict)。"""
    req = urllib.request.Request(BASE + path, data=body, headers={"Content-Type": ctype}, method=method)
    try:
        with urllib.request.urlopen(req, timeout=5) as r:
            return r.status, json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode("utf-8"))
        except Exception:
            return e.code, {}


def main() -> int:
    srcs = [Source(3, 400.0, 300.0, "omni", 1200.0)]
    arena = Arena(srcs, seed=0, remaining_real=777)
    srv, _ = serve(arena, PORT)
    checks = []

    def ck(name, cond, detail=""):
        checks.append((name, bool(cond), detail))

    try:
        rc = RobotClient(HTTPTransport(BASE), "team")
        e = rc.enter()
        ck("enter.accepted", e.accepted, str(e.data))
        ck("enter.max_virtual=360000", e.get("max_virtual_duration_s") == 360000.0)
        ck("enter.remaining_real≤1200", 0 <= e.get("remaining_real_duration_s", -1) <= 1200,
           f"remaining={e.get('remaining_real_duration_s')}")

        # 三态
        r0 = rc.measure(0.0, 0.0, 1)
        ck("measure.absent_channel=no_signal", r0.get("measure_result") == "no_signal")
        r1 = rc.measure(0.0, 0.0, 3)
        ck("measure.direction", r1.get("measure_result") == "direction" and "svd_deg" in r1.data)
        r2 = rc.measure(402.0, 301.0, 3)
        ck("measure.near(≤5m)", r2.get("measure_result") == "near" and "svd_deg" not in r2.data)

        # /clear 两态
        c_far = rc.clear(0.0, 0.0, 3)
        ck("clear.far=no_target_in_range", c_far.get("clear_result") == "no_target_in_range")
        c_near = rc.clear(410.0, 300.0, 3)
        ck("clear.≤20m=success", c_near.get("clear_result") == "success")
        c_again = rc.clear(410.0, 300.0, 3)
        ck("clear.已清除源=no_target_in_range", c_again.get("clear_result") == "no_target_in_range")

        # 虚拟时间单调推进
        ck("virtual_time.monotonic", rc.virtual_time_s > 0)

        # ---- 错误分支（原始报文） ---- #
        ok_body = json.dumps({"arena_id": "default", "robot_id": "team",
                              "request_id": "raw-1", "position": {"x": 0.0, "y": 0.0},
                              "channel": 21}).encode()
        st, d = _raw("/measure", ok_body)
        ck("HTTP400.channel=21", st == 400, f"status={st}")

        oob = json.dumps({"arena_id": "default", "robot_id": "team", "request_id": "raw-2",
                          "position": {"x": 3.0e6, "y": 0.0}, "channel": 1}).encode()
        st, d = _raw("/measure", oob)
        ck("HTTP400.coord>2e6", st == 400, f"status={st}")

        st, d = _raw("/measure", b"{not json")
        ck("HTTP400.bad_json", st == 400, f"status={st}")

        st, d = _raw("/measure", json.dumps({"arena_id": "default", "robot_id": "team",
                                             "request_id": "raw-3", "channel": 1}).encode())
        ck("HTTP400.missing_position", st == 400, f"status={st}")

        st, d = _raw("/measure", json.dumps({"arena_id": "default", "robot_id": "team",
                                             "request_id": "raw-4", "position": {"x": 0.0, "y": 0.0},
                                             "channel": 1, "oops": 1}).encode())
        ck("HTTP200+accepted=false.unknown_field", st == 200 and d.get("accepted") is False, f"status={st}")

        st, d = _raw("/measure", json.dumps({"arena_id": "other", "robot_id": "team",
                                             "request_id": "raw-5", "position": {"x": 0.0, "y": 0.0},
                                             "channel": 1}).encode())
        ck("HTTP200+accepted=false.arena_id≠default", st == 200 and d.get("accepted") is False, f"status={st}")

        st, d = _raw("/nope", b"{}")
        ck("HTTP404.unknown_path", st == 404, f"status={st}")

        st, d = _raw("/measure", b"{}", method="GET")
        ck("HTTP405.GET", st == 405, f"status={st}")

        st, d = _raw("/measure", b"{}", ctype="text/plain")
        ck("HTTP415.ctype", st == 415, f"status={st}")

        # ---- 退出后失效 ---- #
        x = rc.exit()
        ck("exit.reason=user_exit", x.get("exit_reason") == "user_exit")
        after = rc.measure(0.0, 0.0, 3)
        ck("after_exit.measure.accepted=false", after.accepted is False)
    finally:
        srv.shutdown()

    n_ok = sum(1 for _, ok, _ in checks if ok)
    for name, ok, detail in checks:
        print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + (f"   ({detail})" if detail else ""))
    print(f"[poc_contract] {n_ok}/{len(checks)} 通过")
    return 0 if n_ok == len(checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())
