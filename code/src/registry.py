#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""registry.py —— 五张注册表的读写工具（表头固定，UTF-8-BOM，CRLF 无关）。

* ``poc_registry.csv`` / ``run_record.csv`` / ``numerical_diagnostics.csv``
  / ``result_registry.csv`` / ``math_verification.csv``
* ``write`` 全量重写（保留表头），``upsert`` 按首列键合并追加
  （``math_verification`` 这类由 S3 维护的表用 upsert 追加，不清空他人行）。
"""
from __future__ import annotations

import csv
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REG_DIR = ROOT / "artifacts" / "registries"

HEADERS = {
    "poc_registry": ["poc_id", "target", "data_source", "script", "lines", "runtime_s",
                     "passed", "evidence", "notes"],
    "run_record": ["run_id", "script", "command", "env", "seed", "start", "end",
                   "status", "outputs"],
    "numerical_diagnostics": ["diag_id", "target", "check_type", "method", "value",
                             "threshold", "passed", "action"],
    "result_registry": ["result_id", "subquestion", "metric", "value", "unit", "scenario",
                        "script", "run_id", "verified", "freeze_ver", "status"],
    "math_verification": ["verif_id", "target", "check_type", "item", "method", "expected",
                          "observed", "passed", "severity", "action"],
}


def path_of(name: str) -> Path:
    return REG_DIR / f"{name}.csv"


def read(name: str):
    p = path_of(name)
    if not p.exists():
        return []
    with open(p, "r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write(name: str, rows):
    REG_DIR.mkdir(parents=True, exist_ok=True)
    with open(path_of(name), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=HEADERS[name], extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in HEADERS[name]})
    return len(rows)


def upsert(name: str, rows, key: str):
    """按 ``key``（首列名）合并：已存在则覆盖，不存在则追加。"""
    existing = read(name)
    idx = {r.get(key): i for i, r in enumerate(existing)}
    for r in rows:
        k = r.get(key)
        if k in idx:
            existing[idx[k]] = r
        else:
            existing.append(r)
            idx[k] = len(existing) - 1
    return write(name, existing)


def count_lines(rel_path: str) -> int:
    p = ROOT / rel_path
    if not p.exists():
        return 0
    return sum(1 for _ in open(p, "r", encoding="utf-8", errors="ignore"))


def seed_value() -> int:
    return int(os.environ.get("SEED", "20260910"))
