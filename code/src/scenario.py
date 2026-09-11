#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""scenario.py —— 随机场景生成（问题 3/4 演练用）。

源数量 n∈{10,16}（题面区间），频道从 1..20 无重复抽样；位置在半径 1800 m 圆盘内
均匀；有效接收半径 R∈[1000,1500]；定向源朝向 D_s 均匀随机。固定种子保证可复现。
"""
from __future__ import annotations

import math
import random

from simulator import Source

CHANNELS = list(range(1, 21))


def random_scenario(n, seed, *, kinds=None, area_r=1800.0, r_min=1000.0, r_max=1500.0,
                    channels=None, headings=None):
    """生成 n 个源的场景；``kinds`` 为长度 n 的 ``omni``/``dir`` 序列。"""
    rng = random.Random(seed)
    if channels is None:
        if n > len(CHANNELS):
            raise ValueError("源数不得超过频道数 20")
        channels = rng.sample(CHANNELS, n)
    if kinds is None:
        kinds = ["omni"] * n
    if headings is None:
        headings = [rng.uniform(0, 360) for _ in range(n)]
    srcs = []
    for c, k, h in zip(channels, kinds, headings):
        r = area_r * math.sqrt(rng.random())
        th = rng.uniform(0, 360)
        srcs.append(Source(int(c), r * math.cos(math.radians(th)), r * math.sin(math.radians(th)),
                           kind=k, R=rng.uniform(r_min, r_max), heading=float(h) % 360.0))
    return srcs


def mixed_scenario(n, seed, n_dir=None, **kw):
    """全向 + 定向混合：默认约 1/3 定向。"""
    rng = random.Random(seed + 7)
    n_dir = n_dir if n_dir is not None else max(1, n // 3)
    kinds = ["dir"] * n_dir + ["omni"] * (n - n_dir)
    rng.shuffle(kinds)
    return random_scenario(n, seed, kinds=kinds, **kw)
