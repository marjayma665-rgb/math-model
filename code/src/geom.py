"""几何内核（问题 1 地基件，被问题 2/3/4 复用）。

约定
----
* 半平面 ``(p, d)`` 表示 ``{X : cross(d, X-p) >= 0}``（有向直线 ``p + t*d`` 的左侧）。
* 入参角度单位为度，内部统一转弧度；坐标单位 m。
* 纯 ``numpy`` + 标准库实现（不依赖 shapely），保证干净环境可一键复现（``fg8``）。
* ``BOX = 2e6``：附件2 §1.1 的坐标硬约束。把它作为包围盒并入半平面集，
  可把「无界」判定落到**题面允许的坐标域**内（域外区域不可达，视为无界）。

有界性判据
----------
对半平面集 ``{cross(d_k, X-p_k) >= 0}``，其回收锥为 ``C = {v : e_k·v >= 0}``，
其中 ``e_k = rot90(d_k)`` 为内法向。由 Farkas 引理

    C = {0} （即有界） <=> 0 ∈ int(conv{e_k}) <=> 内法向的极角排布无 >=180° 的缺口。

该判据只依赖方向、不依赖位置，O(1) 可算，且与包围盒法互为独立验证。
"""

from __future__ import annotations

import math
from collections import deque

import numpy as np

BOX = 2.0e6          # 坐标硬约束（附件2 §1.1）
DELTA = 1.0          # 示向度误差界（°）


def cross2(a, b) -> float:
    return float(a[0]) * float(b[1]) - float(a[1]) * float(b[0])


def dot2(a, b) -> float:
    return float(a[0]) * float(b[0]) + float(a[1]) * float(b[1])


def unit(d):
    n = math.hypot(float(d[0]), float(d[1]))
    if n < 1e-300:
        return None
    return (float(d[0]) / n, float(d[1]) / n)


def rot90(d):
    """内法向 e = rot90(d)：满足 cross(d, v) == e·v。"""
    return (-float(d[1]), float(d[0]))


def ang_diff(a, b):
    """a-b 的最小角差（°），落在 (-180, 180]。"""
    return (float(a) - float(b) + 180.0) % 360.0 - 180.0


# --------------------------------------------------------------------------- #
# 楔形误差带与半平面
# --------------------------------------------------------------------------- #

def box_halfplanes(box=BOX):
    """包围盒 ``|x|<=box, |y|<=box`` 的 4 个半平面（左半平面语义）。"""
    b = float(box)
    return [((-b, 0.0), (0.0, -1.0)),     # x >= -b
            ((b, 0.0), (0.0, 1.0)),       # x <=  b
            ((0.0, -b), (1.0, 0.0)),      # y >= -b
            ((0.0, b), (-1.0, 0.0))]      # y <=  b


def wedge_halfplanes(P, phi_deg, delta_deg=DELTA, box=None):
    """楔形 ``{X : angle(P->X) in [phi-delta, phi+delta]}`` 的两个半平面（可加包围盒）。

    由 ``cross(u_lo, X-P) >= 0`` 与 ``cross(u_hi, X-P) <= 0``（``u_hi`` 取反号）给出，
    等价于 ``theta in [phi-delta, phi+delta]``，张角 ``2*delta < 180°``。
    """
    P = (float(P[0]), float(P[1]))
    t = math.radians(float(phi_deg))
    dl = math.radians(float(delta_deg))
    u_lo = (math.cos(t - dl), math.sin(t - dl))
    u_hi = (math.cos(t + dl), math.sin(t + dl))
    hps = [(P, u_lo), (P, (-u_hi[0], -u_hi[1]))]
    if box is not None:
        hps += box_halfplanes(box)
    return hps


def in_wedge(P, phi_deg, X, delta_deg=DELTA, tol_deg=1e-9) -> bool:
    """角度判据（最稳健）：X 的方向是否落在楔形内（含边界）。"""
    th = math.degrees(math.atan2(float(X[1]) - float(P[1]), float(X[0]) - float(P[0])))
    return abs(ang_diff(th, phi_deg)) <= float(delta_deg) + tol_deg


def inside(h, X, tol=0.0) -> bool:
    p, d = h
    return cross2(d, (float(X[0]) - p[0], float(X[1]) - p[1])) >= -tol


def intersect_lines(h1, h2, eps=1e-14):
    """两条边界直线的交点；平行返回 None。"""
    (p1, d1), (p2, d2) = h1, h2
    den = cross2(d1, d2)
    if abs(den) < eps:
        return None
    t = cross2(d2, (p1[0] - p2[0], p1[1] - p2[1])) / den
    return (p1[0] + t * d1[0], p1[1] + t * d1[1])


def is_bounded_from_halfplanes(halfplanes, tol_deg=1e-9) -> bool:
    """内法向极性判据（见模块文档）。"""
    angs = []
    for _p, d in halfplanes:
        e = rot90(d)
        angs.append(math.degrees(math.atan2(e[1], e[0])) % 360.0)
    if not angs:
        return False
    angs.sort()
    gaps = [angs[i + 1] - angs[i] for i in range(len(angs) - 1)]
    gaps.append(angs[0] + 360.0 - angs[-1])
    return max(gaps) < 180.0 - tol_deg


# --------------------------------------------------------------------------- #
# 半平面交
# --------------------------------------------------------------------------- #

def hpi_deque(halfplanes, eps=1e-9):
    """极角排序 + 双端队列增量求交，O(n log n)（模型 §1.2 步骤 2）。"""
    H = []
    for p, d in halfplanes:
        u = unit(d)
        if u is None:
            continue
        H.append((math.atan2(u[1], u[0]), (float(p[0]), float(p[1])), u))
    H.sort(key=lambda t: t[0])
    uniq = []
    for ang, p, d in H:
        if uniq and abs(ang - uniq[-1][0]) < 1e-12:
            if cross2(d, p) > cross2(uniq[-1][2], uniq[-1][1]):
                uniq[-1] = (ang, p, d)
            continue
        uniq.append((ang, p, d))
    if len(uniq) >= 2 and abs(uniq[0][0] + 2 * math.pi - uniq[-1][0]) < 1e-12:
        if cross2(uniq[-1][2], uniq[-1][1]) >= cross2(uniq[0][2], uniq[0][1]):
            uniq.pop(0)
        else:
            uniq.pop()
    if len(uniq) < 3:
        return np.zeros((0, 2))
    dqs, pts = deque(), deque()
    for _ang, p, d in uniq:
        h = (p, d)
        while pts and not inside(h, pts[-1], eps):
            pts.pop()
            dqs.pop()
        while pts and not inside(h, pts[0], eps):
            pts.popleft()
            dqs.popleft()
        if dqs:
            x = intersect_lines(dqs[-1], h)
            if x is None:
                continue
            pts.append(x)
        dqs.append(h)
    while len(pts) >= 2 and not inside(dqs[0], pts[-1], eps):
        pts.pop()
        dqs.pop()
    while len(pts) >= 2 and not inside(dqs[-1], pts[0], eps):
        pts.popleft()
        dqs.popleft()
    if len(dqs) < 3 or len(pts) != len(dqs) - 1:
        return np.zeros((0, 2))
    x = intersect_lines(dqs[-1], dqs[0])
    if x is not None:
        pts.append(x)
    if len(pts) < 3:
        return np.zeros((0, 2))
    return np.array([(p[0], p[1]) for p in pts], dtype=float)


def hpi_bruteforce(halfplanes, tol=1e-6):
    """对偶描述法：所有边界两两交点的可行子集 -> 凸包。O(n^2)，作为独立对照。"""
    cand = []
    n = len(halfplanes)
    for i in range(n):
        for j in range(i + 1, n):
            x = intersect_lines(halfplanes[i], halfplanes[j])
            if x is None:
                continue
            if all(inside(h, x, tol) for h in halfplanes):
                cand.append(x)
    if len(cand) < 3:
        return np.zeros((0, 2))
    return convex_hull(cand, tol=1e-12)


# --------------------------------------------------------------------------- #
# 凸包 / 面积 / 直径
# --------------------------------------------------------------------------- #

def convex_hull(points, tol=1e-12):
    pts = sorted({(float(x), float(y)) for x, y in points})
    if len(pts) <= 2:
        return np.array(pts, dtype=float).reshape(-1, 2)

    def half(seq):
        h = []
        for p in seq:
            while len(h) >= 2:
                a, b = h[-2], h[-1]
                if cross2((b[0] - a[0], b[1] - a[1]), (p[0] - b[0], p[1] - b[1])) <= tol:
                    h.pop()
                else:
                    break
            h.append(p)
        return h

    lower = half(pts)
    upper = half(list(reversed(pts)))
    return np.array(lower[:-1] + upper[:-1], dtype=float)


def polygon_area(poly) -> float:
    n = len(poly)
    if n < 3:
        return 0.0
    s = 0.0
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        s += x1 * y2 - x2 * y1
    return abs(s) / 2.0


def diameter_bruteforce(poly) -> float:
    """顶点对暴力枚举 O(h^2)（模型 §1.5 对照方法）。"""
    n = len(poly)
    best = 0.0
    for i in range(n):
        for j in range(i + 1, n):
            d = math.hypot(poly[i][0] - poly[j][0], poly[i][1] - poly[j][1])
            if d > best:
                best = d
    return best


def diameter_pair(poly):
    """返回 (直径, (i, j))。"""
    n = len(poly)
    best, pair = 0.0, (0, 0)
    for i in range(n):
        for j in range(i + 1, n):
            d = math.hypot(poly[i][0] - poly[j][0], poly[i][1] - poly[j][1])
            if d > best:
                best, pair = d, (i, j)
    return best, pair


def diameter_calipers(poly) -> float:
    """旋转卡壳 O(h)（模型 §1.2 步骤 4）。"""
    n = len(poly)
    if n == 0:
        return 0.0
    if n == 1:
        return 0.0
    if n == 2:
        return math.hypot(poly[1][0] - poly[0][0], poly[1][1] - poly[0][1])

    def line_dist(i, j):
        ax, ay = poly[i]
        bx, by = poly[(i + 1) % n]
        px, py = poly[j]
        ex, ey = bx - ax, by - ay
        L = math.hypot(ex, ey)
        if L < 1e-300:
            return math.hypot(px - ax, py - ay)
        return abs(ex * (py - ay) - ey * (px - ax)) / L

    best = 0.0
    j = 1
    for i in range(n):
        ni = (i + 1) % n
        while line_dist(i, (j + 1) % n) > line_dist(i, j) + 1e-15:
            j = (j + 1) % n
        for a, b in ((i, j), (ni, j)):
            d = math.hypot(poly[a][0] - poly[b][0], poly[a][1] - poly[b][1])
            if d > best:
                best = d
    return best


# --------------------------------------------------------------------------- #
# 最小覆盖圆
# --------------------------------------------------------------------------- #

def _circle2(a, b):
    cx, cy = (a[0] + b[0]) / 2.0, (a[1] + b[1]) / 2.0
    return (cx, cy), math.hypot(a[0] - b[0], a[1] - b[1]) / 2.0


def _circle3(a, b, c):
    ax, ay = a
    bx, by = b
    cx, cy = c
    d = 2.0 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    if abs(d) < 1e-15:
        return None
    ux = ((ax * ax + ay * ay) * (by - cy) + (bx * bx + by * by) * (cy - ay)
          + (cx * cx + cy * cy) * (ay - by)) / d
    uy = ((ax * ax + ay * ay) * (cx - bx) + (bx * bx + by * by) * (ax - cx)
          + (cx * cx + cy * cy) * (bx - ax)) / d
    return (ux, uy), math.hypot(ux - ax, uy - ay)


def mec_bruteforce(points):
    """枚举 1/2/3 点决定性圆（模型 §1.5 对照方法）。返回 (center, radius)。"""
    pts = [(float(x), float(y)) for x, y in points]
    if not pts:
        return (0.0, 0.0), 0.0
    best = [None]

    def consider(c, r):
        if r < 0:
            return
        if not all(math.hypot(p[0] - c[0], p[1] - c[1]) <= r + 1e-9 for p in pts):
            return
        if best[0] is None or r < best[0][1] - 1e-12:
            best[0] = (c, r)

    for p in pts:
        consider(p, 0.0)
    for i in range(len(pts)):
        for j in range(i + 1, len(pts)):
            consider(*_circle2(pts[i], pts[j]))
    for i in range(len(pts)):
        for j in range(i + 1, len(pts)):
            for k in range(j + 1, len(pts)):
                got = _circle3(pts[i], pts[j], pts[k])
                if got is not None:
                    consider(*got)
    return best[0]


def mec_welzl(points, rng):
    """Welzl 期望线性算法（模型 §1.2 步骤 6）。"""
    pts = [(float(x), float(y)) for x, y in points]
    if not pts:
        return (0.0, 0.0), 0.0
    order = list(range(len(pts)))
    rng.shuffle(order)
    pts = [pts[i] for i in order]

    def trivial(R):
        if not R:
            return (0.0, 0.0), -1.0
        if len(R) == 1:
            return R[0], 0.0
        if len(R) == 2:
            return _circle2(R[0], R[1])
        got = _circle3(R[0], R[1], R[2])
        return got if got is not None else _circle2(R[0], R[1])

    def welzl(n, R):
        if n == 0 or len(R) == 3:
            return trivial(R)
        c, r = welzl(n - 1, R)
        p = pts[n - 1]
        if math.hypot(p[0] - c[0], p[1] - c[1]) <= r + 1e-10:
            return c, r
        return welzl(n - 1, R + [p])

    return welzl(len(pts), [])


def mec_center(poly, rng=None):
    """多边形（凸）的最小覆盖圆圆心（= 顶点集 MEC 圆心）。"""
    import random
    if len(poly) == 0:
        return (0.0, 0.0), 0.0
    if len(poly) == 1:
        return (float(poly[0][0]), float(poly[0][1])), 0.0
    rng = rng or random.Random(0)
    return mec_welzl(poly, rng)


# --------------------------------------------------------------------------- #
# 组合入口
# --------------------------------------------------------------------------- #

def region_from_bearings(pts, phis, delta=DELTA, box=BOX, method="deque"):
    """由多条「检测点 + 示向度」构造定位区域 D。

    返回 dict: D / is_empty / is_bounded / method_used / n_halfplanes。
    """
    hps = []
    for P, phi in zip(pts, phis):
        hps += wedge_halfplanes(P, phi, delta, box=None)
    bounded_dir = is_bounded_from_halfplanes(hps)
    full = list(hps)
    if box:
        full += box_halfplanes(box)
    poly = hpi_deque(full) if method == "deque" else hpi_bruteforce(full)
    used = method
    if len(poly) < 3:
        alt = hpi_bruteforce(full)
        if len(alt) >= 3:
            poly, used = alt, "bruteforce"
    if len(poly) >= 3:
        poly = convex_hull(poly)
    is_empty = len(poly) < 3
    on_box = False
    if not is_empty and box:
        on_box = bool(np.any(np.max(np.abs(poly), axis=1) >= float(box) - 1e-3))
    return {"D": poly, "is_empty": is_empty,
            "is_bounded": bool(bounded_dir and not on_box),
            "box_clipped": on_box, "method_used": used,
            "n_halfplanes": len(hps)}


def region_two_wedges(A, phi1, B, phi2, delta=DELTA):
    """两楔形交的解析求法（模型 §2.1：四顶点 = 四组同侧边界射线交点）。

    返回 dict: D / is_empty / is_bounded / diam / area / n_feasible。
    比通用半平面交快两个量级，供问题 2 的二维网格扫描使用。
    """
    Ax, Ay = float(A[0]), float(A[1])
    Bx, By = float(B[0]), float(B[1])
    dl = math.radians(float(delta))
    a1 = math.radians(float(phi1))
    a2 = math.radians(float(phi2))
    lines = [((Ax, Ay), (math.cos(a1 - dl), math.sin(a1 - dl))),
             ((Ax, Ay), (-math.cos(a1 + dl), -math.sin(a1 + dl))),
             ((Bx, By), (math.cos(a2 - dl), math.sin(a2 - dl))),
             ((Bx, By), (-math.cos(a2 + dl), -math.sin(a2 + dl)))]
    cand = []
    for i in (0, 1):
        for j in (2, 3):
            x = intersect_lines(lines[i], lines[j])
            if x is not None:
                cand.append(x)
    feas = [x for x in cand
            if in_wedge((Ax, Ay), phi1, x, delta) and in_wedge((Bx, By), phi2, x, delta)]
    bounded = is_bounded_from_halfplanes(lines)
    if len(feas) < 3 or not bounded:
        return {"D": np.zeros((0, 2)), "is_empty": len(feas) < 3,
                "is_bounded": bounded, "diam": float("inf"),
                "area": float("inf"), "n_feasible": len(feas)}
    poly = convex_hull(feas, tol=1e-12)
    if len(poly) < 3:
        return {"D": np.zeros((0, 2)), "is_empty": True, "is_bounded": bounded,
                "diam": 0.0, "area": 0.0, "n_feasible": len(feas)}
    return {"D": poly, "is_empty": False, "is_bounded": True,
            "diam": diameter_bruteforce(poly), "area": polygon_area(poly),
            "n_feasible": len(feas)}


def line_isect(p, da, q, db):
    """两条参数直线 ``p+t·da`` 与 ``q+s·db`` 的交点（方向向量不必单位化）。"""
    den = cross2(da, db)
    if abs(den) < 1e-15:
        return None
    t = cross2((q[0] - p[0], q[1] - p[1]), db) / den
    return (p[0] + t * da[0], p[1] + t * da[1])


def two_wedge_bounded(phi1, phi2, delta=DELTA):
    """两个 wedge 之半平面交是否有界（内法向极角最大缺口 <180°）。

    每个楔形的两条内法向位于 ``φ±(90°-δ)``，故四法向缺口判据 O(1) 可算。
    """
    g = 90.0 - float(delta)
    angs = sorted(((float(phi1) - g) % 360.0, (float(phi1) + g) % 360.0,
                   (float(phi2) - g) % 360.0, (float(phi2) + g) % 360.0))
    gaps = [angs[i + 1] - angs[i] for i in range(3)] + [360.0 - angs[3] + angs[0]]
    return max(gaps) < 180.0 - 1e-9


def two_wedge_metrics(A, phi1, B, phi2, delta=DELTA, want_vertices=False):
    """两楔形交的高频度量（问题2 网格扫描专用；纯 float 运算，避免重复排序）。

    返回 ``(diam, area, n_feasible, bounded)``（``want_vertices`` 时追加顶点表）。
    无界（``bounded=False``）或退化（``n_feasible<3``）时 ``diam=area=inf``。
    """
    if not two_wedge_bounded(phi1, phi2, delta):
        if want_vertices:
            return float("inf"), float("inf"), 0, False, []
        return float("inf"), float("inf"), 0, False
    dl = math.radians(float(delta))
    a1 = math.radians(float(phi1))
    a2 = math.radians(float(phi2))
    Ax, Ay = float(A[0]), float(A[1])
    Bx, By = float(B[0]), float(B[1])
    dirsA = ((math.cos(a1 - dl), math.sin(a1 - dl)), (math.cos(a1 + dl), math.sin(a1 + dl)))
    dirsB = ((math.cos(a2 - dl), math.sin(a2 - dl)), (math.cos(a2 + dl), math.sin(a2 + dl)))
    pts = []
    for da in dirsA:
        for db in dirsB:
            x = line_isect((Ax, Ay), da, (Bx, By), db)
            if x is None:
                continue
            if in_wedge((Ax, Ay), phi1, x, delta) and in_wedge((Bx, By), phi2, x, delta):
                pts.append(x)
    n = len(pts)
    if n < 3:
        if want_vertices:
            return float("inf"), float("inf"), n, True, pts
        return float("inf"), float("inf"), n, True
    # ≤4 点：按重心极角排序后 shoelace 求面积，直径取最大点对
    cx = sum(p[0] for p in pts) / n
    cy = sum(p[1] for p in pts) / n
    pts.sort(key=lambda p: math.atan2(p[1] - cy, p[0] - cx))
    area2 = 0.0
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        area2 += x1 * y2 - x2 * y1
    area = abs(area2) / 2.0
    diam = 0.0
    for i in range(n):
        for j in range(i + 1, n):
            dd = math.hypot(pts[i][0] - pts[j][0], pts[i][1] - pts[j][1])
            if dd > diam:
                diam = dd
    if want_vertices:
        return diam, area, n, True, pts
    return diam, area, n, True


def cover_check(diam, R_star, tol_rel=1e-9):
    """覆盖判据（模型 §1.3）：R* = d/2 <=> 以 d 为直径的圆覆盖 D。"""
    if diam <= 0:
        return {"cover_ratio": 1.0, "cover_holds": True}
    ratio = 2.0 * R_star / diam
    return {"cover_ratio": ratio, "cover_holds": bool(ratio <= 1.0 + tol_rel)}


def point_in_poly_strict(p, poly, tol=1e-9) -> bool:
    """严格内点判定（凸多边形；自动判定朝向、剔除退化边、用**相对**容差）。

    ``tol`` 为相对容差：判据阈值为 ``tol·scale²``（``scale`` = 多边形坐标尺度），
    以避免大坐标下绝对容差把真实内点误判为边界点。
    """
    clean = []
    for q in poly:
        x, y = float(q[0]), float(q[1])
        if not clean or math.hypot(x - clean[-1][0], y - clean[-1][1]) > 1e-12:
            clean.append((x, y))
    while len(clean) > 1 and math.hypot(clean[0][0] - clean[-1][0],
                                        clean[0][1] - clean[-1][1]) <= 1e-12:
        clean.pop()
    n = len(clean)
    if n < 3:
        return False
    area2 = polygon_area(clean) * 2.0
    if area2 < 0:                      # 统一为 CCW
        clean.reverse()
    scale = max(1.0, max(abs(c) for q in clean for c in q))
    thr = float(tol) * scale * scale
    for i in range(n):
        a, b = clean[i], clean[(i + 1) % n]
        if cross2((b[0] - a[0], b[1] - a[1]), (p[0] - a[0], p[1] - a[1])) <= thr:
            return False
    return True
