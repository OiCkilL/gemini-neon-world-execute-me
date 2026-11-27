"""
神圣几何与具象神格意象模块 (Sacred Geometry)：
1. 卡巴拉生命树 (Tree of Life / Sephirot): 10 质点 × 22 神圣路径 + 创世闪电点亮 + 逆卡巴拉倒悬崩坏
2. 荷鲁斯之眼 (Eye of Horus / Wedjat): 长眉、拉长杏仁眼尾、频谱神瞳、垂泪柱、螺旋隼颊纹与神圣三角光环
"""

import math
from .canvas import (
    C_CRIMSON, C_DIM, C_ECYAN, C_GOLD, C_ROSE, C_SLATE, C_VIOLET, C_WHITE,
    TAU, clamp, ease_out_cubic, scale_rgb,
)

# 卡巴拉生命树 10 质点归一化坐标 (nx, ny) 与三字母代号
SEPHIROT_NODES: list[tuple[float, float, str]] = [
    (0.00, -0.88, "KTR"),   # 0: Kether 王冠
    (0.58, -0.60, "CHK"),   # 1: Chokhmah 智慧
    (-0.58, -0.60, "BNH"),  # 2: Binah 理解
    (0.58, -0.18, "CSD"),   # 3: Chesed 慈悲
    (-0.58, -0.18, "GVR"),  # 4: Gevurah 严厉
    (0.00,  0.04, "TFR"),   # 5: Tiferet 美/太阳核心
    (0.58,  0.36, "NTZ"),   # 6: Netzach 胜利
    (-0.58, 0.36, "HOD"),   # 7: Hod 荣耀
    (0.00,  0.58, "YSD"),   # 8: Yesod 基础
    (0.00,  0.90, "MLK"),   # 9: Malkuth 王国
]

# 22 条神圣路径连接表
SEPHIROT_PATHS: list[tuple[int, int]] = [
    (0, 1), (0, 2), (0, 5),
    (1, 2), (1, 3), (1, 5),
    (2, 4), (2, 5),
    (3, 4), (3, 5), (3, 6),
    (4, 5), (4, 7),
    (5, 6), (5, 7), (5, 8),
    (6, 7), (6, 8), (6, 9),
    (7, 8), (7, 9),
    (8, 9),
]


def draw_sephirot_tree(
    canvas,
    braille,
    pcx: float,
    pcy: float,
    rx: float,
    ry: float,
    t: float,
    p: float,
    stage_top: int,
    *,
    corrupted: bool = False,
    show_labels: bool = True,
) -> list[tuple[int, int, str, bool, float]]:
    """
    绘制 10 质点 × 22 路径卡巴拉生命树并返回节点屏幕字符坐标列表 [(cx, cy, label, is_lit, nx), ...]
    注：标签需由调用方在 braille.blit_to 之后落字，避免被点阵覆写。
    """
    lit_node = p * 10.5
    pts: list[tuple[float, float]] = []
    for idx, (nx, ny, _) in enumerate(SEPHIROT_NODES):
        y_dir = -ny if corrupted else ny
        jitter_x = math.sin(t * 28.0 + idx * 3.1) * 1.4 if corrupted else 0.0
        jitter_y = math.cos(t * 24.0 + idx * 2.7) * 1.0 if corrupted else 0.0
        pts.append((pcx + nx * rx + jitter_x, pcy + y_dir * ry + jitter_y))

    # 1. 绘制 22 条神圣路径与创世闪电（0 -> 1 -> 2 ... 逐级点亮）
    for edge_idx, (a, b) in enumerate(SEPHIROT_PATHS):
        if corrupted and ((edge_idx + int(t * 7)) % 5 == 0):
            continue
        x0, y0 = pts[a]
        x1, y1 = pts[b]
        both_lit = (a <= lit_node and b <= lit_node)
        is_lightning = (b == a + 1) and (abs(lit_node - b) < 1.25)

        if corrupted:
            col = C_CRIMSON if both_lit else (95, 18, 36)
        else:
            if is_lightning:
                col = C_WHITE
            elif both_lit:
                col = C_GOLD if (a == 0 or b == 5 or a == 5) else C_ECYAN
            else:
                col = C_DIM
        braille.draw_line(x0, y0, x1, y1, col)

    # 2. 绘制 10 个质点同心圆环
    node_r = max(3.6, min(rx * 0.14, ry * 0.095))
    node_screen_info: list[tuple[int, int, str, bool, float]] = []
    for idx, (nx, _, label) in enumerate(SEPHIROT_NODES):
        px, py = pts[idx]
        is_lit = (idx <= lit_node)
        if corrupted:
            col = C_CRIMSON if (idx % 2 == 0 or int(t * 10) % 2 == 0) else C_ROSE
        else:
            col = C_WHITE if (idx in (0, 5) and is_lit) else (C_GOLD if is_lit else C_SLATE)

        braille.draw_circle(px, py, node_r, col, steps=18)
        if idx in (0, 5, 9) and is_lit:
            braille.draw_circle(px, py, node_r * 1.45, C_CRIMSON if corrupted else C_ECYAN, steps=22)

        if show_labels:
            cx_cell = int(round(px * 0.5))
            cy_cell = stage_top + int(round(py * 0.25))
            node_screen_info.append((cx_cell, cy_cell, label, is_lit, nx))

    return node_screen_info


def draw_eye_of_horus(
    braille,
    pcx: float,
    pcy: float,
    scale: float,
    t: float,
    p: float,
    beat: float,
    bands: list[float],
    *,
    corrupted: bool = False,
):
    """
    绘制正统荷鲁斯之眼 (Wedjat) + 外围神圣金字塔三角 + 24 道穿屏神芒：
    包含双线长眉、拉长杏仁眼睑与右眼尾、频谱虹膜/瞳孔、垂直泪痕柱与螺旋隼颊纹。
    """
    openness = ease_out_cubic(clamp((p - 0.06) / 0.36, 0.0, 1.0))
    if corrupted:
        openness = max(0.75, openness)

    col_primary = C_CRIMSON if corrupted else C_GOLD
    col_secondary = C_ROSE if corrupted else C_ECYAN
    col_core = C_WHITE if not corrupted else (255, 160, 175)

    # 1. 外围 24 道穿屏神芒 + 旋转暗环 + 神圣金字塔大三角（反噬态为倒三角）
    ray_prog = ease_out_cubic(clamp(p * 1.6, 0.0, 1.0))
    for k in range(24):
        a = (k / 24.0) * TAU + t * (0.28 if not corrupted else -0.45)
        b_amp = bands[k % len(bands)] if bands else 0.3
        r0 = scale * 0.85
        r1 = scale * (1.55 + 0.38 * ray_prog + 0.16 * beat + 0.25 * b_amp)
        c_ray = col_primary if k % 2 == 0 else scale_rgb(col_secondary, 0.72)
        braille.draw_line(
            pcx + math.cos(a) * r0 * 1.15, pcy + math.sin(a) * r0,
            pcx + math.cos(a) * r1 * 1.15, pcy + math.sin(a) * r1,
            c_ray,
        )

    tri_r = scale * 1.38
    tri_rot = (math.pi * 0.5) if corrupted else (-math.pi * 0.5)
    tri_pts = [
        (pcx + math.cos(tri_rot + i * TAU / 3.0) * tri_r * 1.22,
         pcy + math.sin(tri_rot + i * TAU / 3.0) * tri_r * 0.96)
        for i in range(3)
    ]
    for i in range(3):
        a_pt, b_pt = tri_pts[i], tri_pts[(i + 1) % 3]
        braille.draw_line(a_pt[0], a_pt[1], b_pt[0], b_pt[1], col_primary)
    # 旋转内衬六芒圣环
    braille.draw_circle(pcx, pcy, scale * 0.96, scale_rgb(col_secondary, 0.55), start=t * 0.4, end=t * 0.4 + TAU, steps=6)

    # 2. 标志性双线长眉（左拱右伸微下翘）
    brow_p = clamp(p / 0.45, 0.0, 1.0)
    brow_steps = max(4, int(36 * brow_p))
    for layer_off, col_b in ((-2.2, col_primary), (0.0, col_core)):
        prev_b = None
        for s in range(brow_steps + 1):
            u = -1.12 + 2.48 * (s / 36.0)
            bx = pcx + u * scale * 0.90
            # 抛物眉弓 + 尾部平缓下垂
            arch = -0.58 + 0.24 * (u - 0.05) ** 2 + (0.08 * (u - 0.6) if u > 0.6 else 0.0)
            by = pcy + arch * scale * (1.0 if not corrupted else -0.95) + layer_off
            if prev_b is not None:
                braille.draw_line(prev_b[0], prev_b[1], bx, by, col_b)
            prev_b = (bx, by)

    # 3. 尖角杏仁眼睑 + 右眼尾延长线与尾钩
    eye_rx = scale * 0.86
    eye_ry = scale * 0.34 * openness
    prev_top = prev_bot = None
    for s in range(37):
        u = -1.0 + 2.0 * (s / 36.0)
        ex = pcx + u * eye_rx
        curve = max(0.0, 1.0 - u * u) ** 0.78
        yt = pcy - curve * eye_ry
        yb = pcy + curve * eye_ry
        if prev_top is not None:
            braille.draw_line(prev_top[0], prev_top[1], ex, yt, col_secondary)
            braille.draw_line(prev_bot[0], prev_bot[1], ex, yb, col_secondary)
        prev_top, prev_bot = (ex, yt), (ex, yb)

    # 右眼尾水平延长翼线与上翘钩
    wing_x0 = pcx + eye_rx
    wing_x1 = pcx + scale * 1.28
    braille.draw_line(wing_x0, pcy, wing_x1, pcy - scale * 0.04, col_primary)
    braille.draw_line(wing_x0, pcy + 1.5, wing_x1 - scale * 0.08, pcy + 1.5, col_secondary)
    braille.draw_line(wing_x1, pcy - scale * 0.04, wing_x1 + scale * 0.06, pcy - scale * 0.12, col_primary)

    # 4. 神圣虹膜与凝视瞳孔
    iris_r = max(4.0, scale * 0.31 * openness)
    gaze_dx = math.sin(t * 2.2) * (scale * 0.06) if p < 0.65 else 0.0
    ix, iy = pcx + gaze_dx, pcy
    braille.draw_circle(ix, iy, iris_r, col_primary, steps=48)
    braille.draw_circle(ix, iy, iris_r * 0.82, col_secondary, steps=36)
    for k in range(16):
        a = (k / 16.0) * TAU + t * 0.6
        b_val = bands[k % len(bands)] if bands else 0.3
        r_in = iris_r * 0.42
        r_out = iris_r * (0.58 + 0.34 * b_val)
        braille.draw_line(
            ix + math.cos(a) * r_in, iy + math.sin(a) * r_in,
            ix + math.cos(a) * r_out, iy + math.sin(a) * r_out,
            col_core if k % 2 == 0 else col_primary,
        )

    if corrupted:
        # 猩红竖裂蛇瞳 + 贯穿眼眶闪电裂痕
        slit_h = iris_r * 0.72
        braille.draw_line(ix, iy - slit_h, ix, iy + slit_h, col_core)
        braille.draw_line(ix - 2.0, iy - slit_h * 0.6, ix + 2.0, iy + slit_h * 0.6, C_CRIMSON)
        braille.draw_line(ix + 2.0, iy - slit_h * 0.6, ix - 2.0, iy + slit_h * 0.6, C_CRIMSON)
        # 纵向裂纹劈开三角光环
        braille.draw_line(pcx - scale * 0.25, pcy - scale * 1.1, pcx + scale * 0.05, pcy, col_core)
        braille.draw_line(pcx + scale * 0.05, pcy, pcx - scale * 0.18, pcy + scale * 1.15, C_CRIMSON)
    else:
        braille.draw_circle(ix, iy, iris_r * 0.36, col_core, steps=24)
        braille.draw_circle(ix, iy, iris_r * 0.16, C_GOLD, steps=14)

    # 5. 下方标志性垂直泪痕柱 (Teardrop Pillar)
    tear_p = ease_out_cubic(clamp((p - 0.18) / 0.45, 0.0, 1.0))
    if tear_p > 0.05:
        tear_x = pcx - scale * 0.10
        tear_y0 = pcy + eye_ry + 1.0
        tear_y1 = tear_y0 + scale * 0.56 * tear_p
        w_top = max(3.0, scale * 0.085)
        w_bot = max(1.8, scale * 0.045)
        braille.draw_line(tear_x - w_top, tear_y0, tear_x - w_bot, tear_y1, col_primary)
        braille.draw_line(tear_x + w_top, tear_y0, tear_x + w_bot, tear_y1, col_primary)
        braille.draw_line(tear_x, tear_y0, tear_x, tear_y1, col_core)
        braille.draw_line(tear_x - w_bot, tear_y1, tear_x + w_bot, tear_y1, col_primary)

    # 6. 右下方阿基米德螺旋隼颊纹 (Spiral Falcon Cheek Mark)
    spiral_p = ease_out_cubic(clamp((p - 0.22) / 0.52, 0.0, 1.0))
    if spiral_p > 0.05:
        stem_x0 = pcx + scale * 0.18
        stem_y0 = pcy + eye_ry + 1.0
        stem_x1 = pcx + scale * 0.44
        stem_y1 = pcy + eye_ry + scale * 0.28
        braille.draw_line(stem_x0, stem_y0, stem_x1, stem_y1, col_primary)

        # 顺时针盘旋 1.65 圈阿基米德螺线
        sp_cx = stem_x1 + scale * 0.16
        sp_cy = stem_y1 + scale * 0.10
        sp_r0 = scale * 0.24
        max_theta = 1.65 * TAU * spiral_p
        n_sp = max(6, int(52 * spiral_p))
        prev_sp = (stem_x1, stem_y1)
        for i in range(1, n_sp + 1):
            th = max_theta * (i / n_sp)
            rr = sp_r0 * (1.0 - th / (1.85 * TAU))
            sx = sp_cx - math.cos(th) * rr * 1.15
            sy = sp_cy + math.sin(th) * rr
            braille.draw_line(prev_sp[0], prev_sp[1], sx, sy, col_secondary if i % 2 == 0 else col_primary)
            prev_sp = (sx, sy)
