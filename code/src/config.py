#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""config.py —— 全局配置（可被命令行/环境变量覆盖）。

纪律（code/README.md）：随机种子从命令行或环境读取，禁止在脚本内写死；
这里给出的只是**默认基线**，正式运行以 ``run_record.csv`` 的命令为准。
"""
from __future__ import annotations

import os

SEED = int(os.environ.get("MM_SEED", "20260910"))

# 题面常量
DELTA_DEG = 1.0          # 示向度误差界
R_MIN = 1000.0           # 有效接收半径最坏值
R_MAX = 1500.0           # 有效接收半径上界
AREA_RADIUS = 1800.0     # 目标区域半径
V_SPEED = 5.0            # 移动速度 m/s
NEAR_R = 5.0
CLEAR_R = 20.0
MAX_VIRTUAL_S = 360000.0
MAX_REAL_S = 1200.0

# 问题2 扫描参数
RHO_MIN = 5.0
RHO_MAX = 1500.0
RHO_GRID = 51            # §2.2 要求的 51 点
B_R_MIN = 25.0           # 半径步长
B_THETA_STEP = 1.0       # 极角步长（°）
B_R_STEP = 25.0

# 问题3 站位方案（§3.2）
STATION_RHO = 1122.9558  # 六边形环半径（由 1800²+ρ²-2·1800·ρ·cos30°=1000² 解出）
D_GATE = 40.0

# 问题4 LSC 设计（§4.2）
LSC_R_IN = 700.0
LSC_R_OUT = 1900.0
LSC_RING_N = 6
LSC_INTERLEAVE_DEG = 30.0
