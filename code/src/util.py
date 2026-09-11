#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""util.py —— 输出与注册表读写工具（相对工作区根目录，禁止绝对路径）。"""
from __future__ import annotations

import csv
import json
import platform
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent     # 工作区根
REGISTRIES = ROOT / "artifacts" / "registries"
OUTPUTS = ROOT / "code" / "outputs"


def outdir(run_id: str) -> Path:
    d = OUTPUTS / run_id
    d.mkdir(parents=True, exist_ok=True)
    return d


def save_json(run_id: str, name: str, obj) -> Path:
    p = outdir(run_id) / name
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
    return p


def env_string() -> str:
    return (f"python {platform.python_version()} / {platform.system()} {platform.release()} / "
            f"numpy+scipy+pandas+matplotlib")


def rel(p: Path) -> str:
    """工作区根相对路径（正斜杠）。"""
    return str(Path(p).resolve().relative_to(ROOT)).replace("\\", "/")


def read_csv(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8-sig", newline="") as fp:
        return list(csv.DictReader(fp))


def write_csv(path: Path, header: list[str], rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as fp:
        w = csv.DictWriter(fp, fieldnames=header, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in header})


def append_csv(path: Path, header: list[str], rows: list[dict]) -> None:
    """追加写（保留既有行，按主键去重：同 ID 覆盖）。"""
    existing = read_csv(path)
    key = header[0]
    merged = {r.get(key): r for r in existing}
    for r in rows:
        merged[r.get(key)] = r
    write_csv(path, header, list(merged.values()))


def fmt(x, nd=6):
    if isinstance(x, float):
        if x != x or x in (float("inf"), float("-inf")):
            return str(x)
        return f"{x:.{nd}f}"
    return x
