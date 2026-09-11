#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""一键复现入口（由 math-templates 技能铺设）。

用途
----
在干净环境中按 ``artifacts/registries/run_record.csv`` 的记录重放全部正式运行，
保证论文中每个 ``paper-ready`` 结果都可以被第三方复现。

约定
----
* 每个正式运行必须先写入 ``run_record.csv``（命令、环境、种子、输出路径）；
* 本脚本只重放 ``status = success`` 的记录；
* 随机种子统一从记录中读取，禁止在脚本内硬编码；
* 工作目录固定为工作区根目录，脚本内部一律使用相对路径。

用法
----
    python code/reproduce_all.py            # 重放全部
    python code/reproduce_all.py --dry-run  # 只打印将要执行的命令
"""
from __future__ import annotations

import argparse
import csv
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUN_RECORD = ROOT / "artifacts" / "registries" / "run_record.csv"


def load_runs() -> list[dict]:
    """读取运行记录，返回 status=success 的记录列表。"""
    if not RUN_RECORD.exists():
        print(f"[warn] 未找到运行记录：{RUN_RECORD}")
        return []

    with RUN_RECORD.open("r", encoding="utf-8-sig", newline="") as fp:
        rows = list(csv.DictReader(fp))

    # 约定 status ∈ {"success"}；兼容早期编排器写出的 {"ok"}。
    runs = [r for r in rows if (r.get("status") or "").strip().lower() in ("success", "ok")]
    if not runs:
        print("[warn] run_record.csv 中没有 status=success 的记录，暂无可复现项。")
    return runs


def main() -> int:
    parser = argparse.ArgumentParser(description="按 run_record.csv 重放全部正式运行")
    parser.add_argument("--dry-run", action="store_true", help="只打印命令，不执行")
    args = parser.parse_args()

    runs = load_runs()
    if not runs:
        return 0

    failed: list[str] = []
    for idx, row in enumerate(runs, 1):
        run_id = row.get("run_id", "?")
        command = (row.get("command") or "").strip()
        seed = (row.get("seed") or "0").strip()

        if not command:
            print(f"[skip] {run_id}：记录缺少 command 字段")
            continue

        print(f"\n[{idx}/{len(runs)}] {run_id}  seed={seed}")
        print(f"    $ {command}")
        if args.dry_run:
            continue

        env = {**os.environ, "PYTHONHASHSEED": seed}
        started = time.time()
        code = subprocess.call(command, cwd=str(ROOT), shell=True, env=env)
        elapsed = time.time() - started
        print(f"    -> exit={code}  用时 {elapsed:.1f}s")

        if code != 0:
            failed.append(run_id)

    if failed:
        print(f"\n[fail] 以下运行未成功：{', '.join(failed)}")
        return 1

    print("\n[ok] 全部记录重放完成。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
