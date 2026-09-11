#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""robot.py —— 机器狗客户端：4 条指令的两种传输 + 幂等重试 + 指令序列日志。

两种传输
--------
* ``LocalTransport``：进程内直接调用 ``Arena``，用于大规模演练（问题 3/4）；
* ``HTTPTransport``：按附件2 §6–§9 发真实 HTTP 请求，用于 PoC 与正式测试联调。

两者语义完全一致（同一 ``Arena`` 引擎），故演练习题可在 PoC 通过后用
``--base-url`` 无缝切到真模拟器。
"""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.request

ARENA_ID = "default"


class Response:
    __slots__ = ("path", "http_status", "data", "accepted")

    def __init__(self, path, http_status, data):
        self.path = path
        self.http_status = http_status
        self.data = data if isinstance(data, dict) else {}
        self.accepted = self.data.get("accepted") is True

    def __getitem__(self, k):
        return self.data[k]

    def get(self, k, default=None):
        return self.data.get(k, default)

    @property
    def virtual_time_s(self):
        return float(self.data.get("virtual_time_s", 0.0))

    def __repr__(self):
        return f"<Response {self.path} http={self.http_status} {self.data}>"


class LocalTransport:
    """进程内传输（无网络）；返回与 HTTP 层同构的 ``Response``。"""

    def __init__(self, arena):
        self.arena = arena
        self.n_requests = 0

    def post(self, path, payload) -> Response:
        self.n_requests += 1
        a = self.arena
        if path == "/enter":
            r = a.enter()
        elif path == "/exit":
            r = a.exit()
        elif path == "/measure":
            with a._lock:
                r = a.measure(payload["position"]["x"], payload["position"]["y"], payload["channel"])
        elif path == "/clear":
            with a._lock:
                r = a.clear(payload["position"]["x"], payload["position"]["y"], payload["channel"])
        else:
            r = {"accepted": False}
        r = dict(r)
        r.setdefault("real_timestamp_ms", int(time.time() * 1000))
        status = 200 if r.get("accepted") else 200
        return Response(path, status, r)


class HTTPTransport:
    """真实 HTTP 传输（附件2 §5）；连接类异常抛 ``ConnectionError``。"""

    def __init__(self, base_url="http://127.0.0.1:2026", timeout=5.0):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.n_requests = 0

    def post(self, path, payload) -> Response:
        self.n_requests += 1
        req = urllib.request.Request(
            self.base_url + path,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                status = resp.status
                data = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            status = e.code
            try:
                data = json.loads(e.read().decode("utf-8"))
            except Exception:
                data = {}
        return Response(path, status, data)


class RobotClient:
    """机器狗客户端：管理 request_id、记录指令序列、暴露 4 条动作。"""

    def __init__(self, transport, robot_id="team", log=None):
        self.tp = transport
        self.robot_id = robot_id
        self._seq = 0
        self.log = log if log is not None else []       # 指令序列（支撑材料）
        self.virtual_time_s = 0.0
        self.remaining_real_s = None
        self.pos = (0.0, 0.0)
        self.channel = 1

    # ---- 内部 ---- #
    def _rid(self, tag: str) -> str:
        self._seq += 1
        return f"{tag}-{self._seq}"

    def _base(self, tag: str) -> dict:
        return {"arena_id": ARENA_ID, "robot_id": self.robot_id, "request_id": self._rid(tag)}

    def _post_retry(self, path, payload, retries=2) -> Response:
        """网络类失败时**复用同一 request_id 与原报文**重试（附件2 §5.3）。"""
        last = None
        for _ in range(retries + 1):
            try:
                return self.tp.post(path, payload)
            except (urllib.error.URLError, ConnectionError, TimeoutError, OSError) as e:
                last = e
        raise ConnectionError(f"{path} 连接失败: {last}")

    def _record(self, resp: Response):
        self.log.append(resp.data)

    # ---- 4 条指令 ---- #
    def enter(self) -> Response:
        r = self._post_retry("/enter", self._base("enter"))
        if r.accepted:
            self.remaining_real_s = float(r.get("remaining_real_duration_s", 1200))
            self.virtual_time_s = r.virtual_time_s
        self._record(r)
        return r

    def measure(self, x, y, channel) -> Response:
        p = self._base("measure")
        p["position"] = {"x": float(x), "y": float(y)}
        p["channel"] = int(channel)
        r = self._post_retry("/measure", p)
        if r.accepted:
            self.virtual_time_s = r.virtual_time_s
            self.pos = (float(x), float(y))
            self.channel = int(channel)
        self._record(r)
        return r

    def clear(self, x, y, channel) -> Response:
        p = self._base("clear")
        p["position"] = {"x": float(x), "y": float(y)}
        p["channel"] = int(channel)
        r = self._post_retry("/clear", p)
        if r.accepted:
            self.virtual_time_s = r.virtual_time_s
            self.pos = (float(x), float(y))
        self._record(r)
        return r

    def exit(self) -> Response:
        r = self._post_retry("/exit", self._base("exit"))
        self._record(r)
        return r
