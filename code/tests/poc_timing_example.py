#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PoC：本地模拟器忠实复现附件2 §10 官方计时示例（105/111/194/199 s）。"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from simulator import Arena, serve                                   # noqa: E402
from robot import RobotClient, HTTPTransport                          # noqa: E402

arena = Arena([], seed=0, robot_id="team")                            # 空场景：与示例假设一致
srv, _ = serve(arena, port=12026, valid_robot_ids={"team"})
rc = RobotClient(HTTPTransport("http://127.0.0.1:12026"), "team")
assert rc.enter().accepted
steps = [(rc.measure, (300, 400, 1)), (rc.measure, (300, 400, 2)),
         (rc.clear, (300, 0, 3)), (rc.measure, (300, 0, 2))]
got = [fn(x, y, c).virtual_time_s for fn, (x, y, c) in steps]
assert rc.exit().get("exit_reason") == "user_exit"
srv.shutdown()
print("virtual times:", got, " expected [105, 111, 194, 199]")
assert got == [105.0, 111.0, 194.0, 199.0], got
print("PoC PASS: 官方计时示例复现一致")
