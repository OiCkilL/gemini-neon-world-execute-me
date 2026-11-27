"""
第三幕（满画幅动态解剖 + 具象双生装置 + 真实频谱三舱 ICU 版）：
1. 1:3.5 紫茄与番茄激光切割 + 多层爆炸分割解剖 + 动态引线生长 (1:14.05 - 1:21.35)
2. 虎斑猫 26Hz 呼噜声浪 (1:21.35 - 1:25.08)
3. 卡巴拉生命树 (Sephirot) + 荷鲁斯之眼 (Eye of Horus) 具象神格降临 (1:25.08 - 1:28.59)
4. 具象 F<->M / AM<->PM / S<->M 双生装置 + TRANCE (1:28.59 - 1:43.49)
5. 真实频谱驱动全宽三舱 ICU 监护仪 (1:43.49 - 1:58.33)
"""

import math
from ..core.backdrop import draw_formula_banner
from ..core.canvas import (
    C_CRIMSON, C_ECYAN, C_EMERALD, C_GOLD, C_ORANGE, C_PURPLE, C_ROSE, C_SLATE, C_VIOLET, C_WHITE,
    TAU, clamp, ease_out_cubic, lerp,
)
from ..core.duality import render_day_night_duality, render_gender_duality, render_role_duality
from ..core.kinetic import draw_kinetic_text
from ..core.monitor import render_icu_monitor
from ..core.sacred import draw_eye_of_horus, draw_sephirot_tree


def _draw_growing_annotations(canvas, stage_top: int, stage_bot: int, ann_x: int, marks: list[tuple[int, str, tuple[int, int, int]]], p: float):
    """右侧工程制图引线从左向右阶梯式动态生长"""
    w = canvas.w
    if ann_x >= w - 8:
        return
    for idx, (ly, txt, col) in enumerate(marks):
        if not (stage_top + 2 <= ly < stage_bot - 5):
            continue
        start_p = 0.24 + idx * 0.085
        lp = ease_out_cubic(clamp((p - start_p) / 0.22, 0.0, 1.0))
        if lp <= 0.02:
            continue
        max_len = min(len(txt), max(4, w - ann_x - 3))
        show_len = max(1, int(round(max_len * lp)))
        canvas.set_cell(ann_x - 1, ly, "●", col)
        canvas.draw_text(ann_x, ly, txt[:show_len], col)


def _render_eggplant_anatomy(canvas, stage_top: int, stage_bot: int, t: float, wide: bool):
    """紫茄动态激光纵切 + 四层爆炸分离解剖"""
    w = canvas.w
    stage_h = stage_bot - stage_top
    cy = stage_top + stage_h // 2

    p = clamp((t - 74.05) / 3.53, 0.0, 1.0)
    laser_p = clamp(p / 0.24, 0.0, 1.0)
    split = ease_out_cubic(clamp((p - 0.19) / 0.46, 0.0, 1.0))

    # 左侧 1:1 完整立体紫茄 + 激光纵切指示
    whole_cx = int(w * 0.16)
    whole_rx = max(6.0, w * 0.062)
    whole_ry = max(5.0, stage_h * 0.25)
    for py in range(stage_top + 2, stage_bot - 2):
        ny = (py - cy) / whole_ry
        if ny < -1.28 or ny > 1.12:
            continue
        profile = max(0.0, 1.0 - ny * ny) ** 0.52 * (0.76 + 0.26 * ny) if abs(ny) < 1.0 else 0.0
        for px in range(int(whole_cx - whole_rx * 1.2), int(whole_cx + whole_rx * 1.2) + 1):
            nx = (px - whole_cx) / whole_rx
            if ny < -0.78 and abs(nx) < (1.28 + ny) * 1.1:
                canvas.set_cell(px, py, "▓" if ny < -1.0 else "█", C_EMERALD)
                continue
            if abs(ny) < 1.0 and abs(nx) <= profile:
                shade = -0.5 * (nx / max(0.1, profile)) - 0.35 * ny + 0.45
                if shade > 0.78 and nx < -0.1:
                    canvas.set_cell(px, py, "@", C_WHITE)
                elif shade > 0.52:
                    canvas.set_cell(px, py, "█", C_VIOLET)
                elif shade > 0.28:
                    canvas.set_cell(px, py, "▓", C_PURPLE)
                else:
                    canvas.set_cell(px, py, "▒", (88, 34, 148))

    # 左侧激光纵切扫描线
    if 0.02 < p < 0.34:
        scan_y = int(lerp(cy - whole_ry * 1.2, cy + whole_ry * 1.1, laser_p))
        for ly in range(max(stage_top + 2, int(cy - whole_ry * 1.2)), min(stage_bot - 2, scan_y + 1)):
            canvas.set_cell(whole_cx, ly, "│", C_ECYAN if ly < scan_y else C_WHITE)
        canvas.set_cell(whole_cx, clamp(scan_y, stage_top + 2, stage_bot - 3), "✦", C_WHITE)

    canvas.draw_centered_text(min(stage_bot - 2, int(cy + whole_ry + 2)), "[ 1:1 WHOLE ]", C_VIOLET, cx=whole_cx)

    # 中部 1:3.5 巨幅爆炸分离纵切解剖
    cut_cx = int(w * 0.46)
    cut_rx = max(11.0, w * 0.135)
    cut_ry = max(12.0, stage_h * 0.56)

    shell_dx = cut_rx * 0.25 * split
    calyx_dy = max(2.0, stage_h * 0.09) * split

    # 1) 中轴胎座籽芯柱（留驻中心微呼吸）
    core_breath = math.sin(t * 4.2) * 0.35
    for py in range(stage_top + 2, stage_bot - 1):
        ny = (py - cy) / cut_ry
        if abs(ny) > 0.74:
            continue
        profile = (1.0 - ny * ny) ** 0.48 * (0.82 + 0.20 * ny)
        max_core_x = max(2, int(cut_rx * profile * 0.48 + core_breath))
        for px in range(max(2, cut_cx - max_core_x), min(w - 3, cut_cx + max_core_x + 1)):
            nx = (px - cut_cx) / cut_rx
            d = abs(nx) / max(0.05, profile)
            if d > 0.46:
                continue
            if split > 0.12 and abs(d - 0.46) < 0.045:
                canvas.set_cell(px, py, "│", C_VIOLET)
                continue
            in_seed_col = 0.13 < abs(nx) < 0.35
            if in_seed_col and (py % 2 == 0) and (abs(px - cut_cx) % 3 == 0):
                canvas.set_cell(px, py, "o", C_GOLD)
            else:
                canvas.set_cell(px, py, "▒", (196, 174, 224))

    # 2) 左、右外皮+海绵果肉半壳（随 split 向外平滑分开）
    for side in (-1, 1):
        scx = cut_cx + side * shell_dx
        x_lo = max(2, int(scx - cut_rx * 1.15))
        x_hi = min(w - 3, int(scx + cut_rx * 1.15))
        for py in range(stage_top + 2, stage_bot - 1):
            ny = (py - cy) / cut_ry
            if abs(ny) >= 1.0 or ny < -0.82:
                continue
            profile = (1.0 - ny * ny) ** 0.48 * (0.82 + 0.20 * ny)
            for px in range(x_lo, x_hi + 1):
                nx = (px - scx) / cut_rx
                if side < 0 and nx > (-0.02 if split > 0.05 else 0.0):
                    continue
                if side > 0 and nx < (0.02 if split > 0.05 else 0.0):
                    continue
                d = abs(nx) / max(0.05, profile)
                if d > 1.0:
                    continue
                # 已分离时仅保留外部表皮+果肉层（中部镂空露芯柱）
                if split > 0.06 and abs(ny) <= 0.72 and d < 0.45:
                    continue
                if d > 0.88:
                    canvas.set_cell(px, py, "█", C_PURPLE)
                elif d > 0.76:
                    canvas.set_cell(px, py, "▓", C_VIOLET)
                else:
                    ch = "░" if (px + py) % 2 == 0 else "▒"
                    canvas.set_cell(px, py, ch, (224, 218, 240))

    # 3) 顶部绿花萼冠（向上浮升脱离，暴露果顶切面）
    calyx_cy = cy - calyx_dy
    for py in range(stage_top + 2, stage_bot - 1):
        ny = (py - calyx_cy) / cut_ry
        if not (-1.04 <= ny < -0.80):
            continue
        profile = max(0.0, 1.0 - min(0.95, abs(ny)) ** 2) ** 0.48 * (0.82 + 0.20 * ny)
        for px in range(max(2, int(cut_cx - cut_rx * 0.9)), min(w - 3, int(cut_cx + cut_rx * 0.9) + 1)):
            nx = (px - cut_cx) / cut_rx
            if abs(nx) < max(0.18, profile * 0.88):
                canvas.set_cell(px, py, "▓" if ny < -0.94 else "█", C_EMERALD)

    # 花萼分离对齐虚线
    if split > 0.20:
        dash_y0 = max(stage_top + 2, int(calyx_cy - cut_ry * 0.78))
        dash_y1 = min(stage_bot - 3, int(cy - cut_ry * 0.80))
        for dy in range(dash_y0, dash_y1 + 1, 2):
            canvas.set_cell(cut_cx, dy, "┆", C_EMERALD)

    # 4) 激光纵切灼热线与火花（0.04 < p < 0.28）
    if 0.04 < p < 0.28:
        beam_y = int(lerp(stage_top + 2, stage_bot - 2, laser_p))
        for ly in range(stage_top + 2, min(stage_bot - 1, beam_y + 1)):
            canvas.set_cell(cut_cx, ly, "┃", C_WHITE if ly > beam_y - 3 else C_ECYAN)
        canvas.set_cell(cut_cx - 1, beam_y, "*", C_GOLD)
        canvas.set_cell(cut_cx, beam_y, "✦", C_WHITE)
        canvas.set_cell(cut_cx + 1, beam_y, "*", C_GOLD)

    # 5) 左侧 1:1 到中部解剖的水平指示射线
    if wide and 0.15 < p < 0.55:
        x0 = int(whole_cx + whole_rx * 1.1)
        x1 = int(cut_cx - cut_rx * 1.05 - shell_dx)
        for lx in range(x0, x1, 3):
            canvas.set_cell(lx, cy, "┄", C_ECYAN)

    # 右侧 5 条工程制图引线逐条动态生长
    if wide:
        ann_x = min(w - 44, int(cut_cx + cut_rx * 1.04 + shell_dx * 0.85))
        marks = [
            (stage_top + 3,                      "──────> CALYX (Chlorophyll)", C_EMERALD),
            (stage_top + int(stage_h * 0.22),    "──────> EPICARP (Nasunin C42H49O23+)", C_PURPLE),
            (stage_top + int(stage_h * 0.40),    "──────> MESOCARP (Fiber / K+)", C_WHITE),
            (stage_top + int(stage_h * 0.58),    "──────> PLACENTA (C16H18O9)", C_VIOLET),
            (max(stage_top + 10, stage_bot - 8), "──────> SEEDS (Vit-B / Minerals)", C_GOLD),
        ]
        _draw_growing_annotations(canvas, stage_top, stage_bot, ann_x, marks, p)


def _render_tomato_anatomy(canvas, stage_top: int, stage_bot: int, t: float, wide: bool):
    """番茄赤道激光横切 + 五心室辐射爆炸剖面"""
    w = canvas.w
    stage_h = stage_bot - stage_top
    cy = stage_top + stage_h // 2

    p = clamp((t - 77.58) / 3.77, 0.0, 1.0)
    laser_p = clamp(p / 0.22, 0.0, 1.0)
    split = ease_out_cubic(clamp((p - 0.18) / 0.46, 0.0, 1.0))
    rot = (t - 77.58) * 0.24

    # 左侧 1:1 完整立体红番茄（被赤道激光劈开后上半盖微掀）
    whole_cx = int(w * 0.16)
    whole_rx = max(6.5, w * 0.068)
    whole_ry = max(4.5, stage_h * 0.21)
    cap_lift = 1 if p > 0.24 else 0
    for py in range(stage_top + 2, stage_bot - 2):
        # 上半盖微升 1 行，露出切面红瓤隙缝
        base_py = py + cap_lift if py < cy else py
        ny = (base_py - cy) / whole_ry
        if ny < -1.25 or ny > 1.05:
            continue
        if cap_lift and py == cy - 1:
            for px in range(int(whole_cx - whole_rx * 0.92), int(whole_cx + whole_rx * 0.92) + 1):
                canvas.set_cell(px, py, "═", C_GOLD if abs(px - whole_cx) % 3 == 0 else C_ROSE)
            continue
        for px in range(int(whole_cx - whole_rx * 1.1), int(whole_cx + whole_rx * 1.1) + 1):
            nx = (px - whole_cx) / whole_rx
            if ny < -0.75 and abs(nx) < 0.45 * (1.28 + ny) * 2.0:
                canvas.set_cell(px, py, "▓", C_EMERALD)
                continue
            r2 = nx * nx + ny * ny
            if r2 <= 1.0:
                nz = math.sqrt(max(0.0, 1.0 - r2))
                diff = clamp(-0.48 * nx - 0.45 * ny + 0.72 * nz, 0.15, 1.0)
                if diff > 0.88 and nx < -0.15:
                    canvas.set_cell(px, py, "@", C_WHITE)
                elif diff > 0.62:
                    canvas.set_cell(px, py, "█", C_CRIMSON)
                elif diff > 0.36:
                    canvas.set_cell(px, py, "▓", C_ROSE)
                else:
                    canvas.set_cell(px, py, "▒", (130, 16, 36))

    # 左侧水平赤道激光刀
    if 0.02 < p < 0.30:
        lx_end = int(lerp(whole_cx - whole_rx * 1.3, whole_cx + whole_rx * 1.3, laser_p))
        for px in range(int(whole_cx - whole_rx * 1.3), lx_end + 1):
            canvas.set_cell(px, cy, "═" if px < lx_end else "✦", C_WHITE if px >= lx_end - 2 else C_GOLD)

    canvas.draw_centered_text(min(stage_bot - 2, int(cy + whole_ry + 2)), "[ 1:1 BERRY ]", C_ROSE, cx=whole_cx)

    # 中部 1:3.5 五心室辐射爆炸剖面
    cut_cx = int(w * 0.46)
    cut_rx = max(13.0, w * 0.155)
    cut_ry = max(12.0, stage_h * 0.56)

    # 1) 中心中轴胎座 COLUMELLA 驻守并随节拍呼吸
    core_scale = 1.0 + 0.06 * math.sin(t * 6.0)
    core_rx = cut_rx * 0.22 * core_scale
    core_ry = cut_ry * 0.22 * core_scale
    for py in range(max(stage_top + 2, int(cy - core_ry - 1)), min(stage_bot - 1, int(cy + core_ry + 2))):
        ny = (py - cy) / cut_ry
        for px in range(max(2, int(cut_cx - core_rx - 1)), min(w - 3, int(cut_cx + core_rx + 2))):
            nx = (px - cut_cx) / cut_rx
            r = math.hypot(nx, ny)
            if r <= 0.22 * core_scale:
                canvas.set_cell(px, py, "░" if r > 0.12 else "█", (255, 224, 210))

    # 2) 五个辐射对称心室扇区沿 72° 径向向外爆炸分离（逐扇区紧致边界遍历）
    sector_w = TAU / 5.0
    for k in range(5):
        a0 = k * sector_w + rot
        amid = a0 + sector_w * 0.5
        scx = cut_cx + math.cos(amid) * cut_rx * 0.18 * split
        scy = cy + math.sin(amid) * cut_ry * 0.18 * split

        # 估计该扇区外包矩形，避免全图 5 倍重复遍历
        angles_test = (a0, amid, a0 + sector_w)
        xs = [scx] + [scx + math.cos(a) * cut_rx for a in angles_test]
        ys = [scy] + [scy + math.sin(a) * cut_ry for a in angles_test]
        x_lo = max(2, int(min(xs)) - 2)
        x_hi = min(w - 3, int(max(xs)) + 2)
        y_lo = max(stage_top + 2, int(min(ys)) - 2)
        y_hi = min(stage_bot - 2, int(max(ys)) + 2)

        for py in range(y_lo, y_hi + 1):
            ny = (py - scy) / cut_ry
            for px in range(x_lo, x_hi + 1):
                nx = (px - scx) / cut_rx
                r = math.hypot(nx, ny)
                if r < 0.21 or r > 1.0:
                    continue
                ang = math.atan2(ny, nx)
                rel = (ang - a0) % TAU
                if rel >= sector_w:
                    continue
                # 双侧隔膜壁边界距离
                edge_dist = min(rel, sector_w - rel)
                if r > 0.86:
                    canvas.set_cell(px, py, "█", C_CRIMSON)
                elif edge_dist < 0.14:
                    canvas.set_cell(px, py, "▓", (252, 165, 165))
                elif 0.42 < r < 0.72 and edge_dist > 0.28 and ((px + py) % 4 == 0):
                    canvas.set_cell(px, py, "o", C_GOLD)
                else:
                    canvas.set_cell(px, py, "▒" if (px + py) % 2 == 0 else "≈", (200, 42, 68))

    # 3) 五芒激光切割射线（0.04 < p < 0.26）
    if 0.04 < p < 0.26:
        ray_r = ease_out_cubic((p - 0.04) / 0.22)
        for k in range(5):
            a0 = k * sector_w + rot
            steps = max(4, int(20 * ray_r))
            for s in range(1, steps + 1):
                u = s / 20.0
                lx = int(round(cut_cx + math.cos(a0) * cut_rx * u))
                ly = int(round(cy + math.sin(a0) * cut_ry * u))
                if 2 <= lx < w - 3 and stage_top + 2 <= ly < stage_bot - 1:
                    canvas.set_cell(lx, ly, "✦" if s == steps else "*", C_WHITE if s >= steps - 2 else C_GOLD)

    # 4) 右侧 5 条工程制图引线逐条动态生长
    if wide:
        ann_x = min(w - 44, int(cut_cx + cut_rx * 1.12))
        marks = [
            (stage_top + 3,                      "──────> PERICARP (Lycopene C40H56)", C_CRIMSON),
            (stage_top + int(stage_h * 0.22),    "──────> SEPTUM (Pectin Matrix)", (252, 165, 165)),
            (stage_top + int(stage_h * 0.40),    "──────> COLUMELLA (Central Core)", C_WHITE),
            (stage_top + int(stage_h * 0.58),    "──────> LOCULAR GEL (Vit-C)", C_ROSE),
            (max(stage_top + 10, stage_bot - 8), "──────> SEEDS (ROS + 2e- -> H2O)", C_GOLD),
        ]
        _draw_growing_annotations(canvas, stage_top, stage_bot, ann_x, marks, p)


def render_act3(canvas, braille, frame):
    t = frame.t
    beat = frame.beat
    w, h = canvas.w, canvas.h
    stage_top, stage_bot = 2, h - 5
    stage_h = max(10, stage_bot - stage_top)
    cy = stage_top + stage_h // 2
    cx = w // 2
    wide = w >= 112

    braille.clear()
    pw, ph = braille.pw, braille.ph
    pcx, pcy = pw * 0.5, ph * 0.5

    # ========================================================================
    # 1) 74.05 - 77.58: 1:3.5 紫茄激光纵切 + 多层爆炸分解解剖
    # ========================================================================
    if t < 77.58:
        _render_eggplant_anatomy(canvas, stage_top, stage_bot, t, wide)
        draw_formula_banner(canvas, "Nasunin: C42H49O23+  |  Solanum melongena 1:3.5 Dissection", stage_top + 1, C_VIOLET)
        if t >= 76.70:
            draw_kinetic_text(canvas, "NUTRIENTS", stage_bot - 4, C_EMERALD, t, 76.70, 0.8, style="rise_infuse", compact=True, beat=beat, accent_rgb=C_WHITE, shadow_rgb=C_SLATE, bg_rgb=(6, 10, 18))
        return

    # ========================================================================
    # 2) 77.58 - 81.35: 1:3.5 红番茄赤道切割 + 五心室辐射爆炸剖面
    # ========================================================================
    if t < 81.35:
        _render_tomato_anatomy(canvas, stage_top, stage_bot, t, wide)
        draw_formula_banner(canvas, "Lycopene: C40H56  |  5-Locule Exploded Section 1:3.5", stage_top + 1, C_ROSE)
        if t >= 80.35:
            draw_kinetic_text(canvas, "ANTIOXIDANTS", stage_bot - 4, C_GOLD, t, 80.35, 0.9, style="rise_infuse", compact=True, beat=beat, accent_rgb=C_WHITE, shadow_rgb=C_SLATE, bg_rgb=(6, 10, 18))
        return

    # ========================================================================
    # 3) 81.35 - 85.08: 虎斑猫 + 满高双谐波 26Hz 呼噜声浪谱
    # ========================================================================
    if t < 85.08:
        cat_art = [
            "      /\\___________/\\      ",
            "     /   \\   M M   /   \\     ",
            "    │    (●)     (●)    │    ",
            "    │  ====   ▼   ====  │    ",
            "     \\     `─────'     /     ",
            "     /│ ▒▒▒▒▒▒▒▒▒▒▒▒▒ │\\     ",
            "    │ │ ░▒▒▒▒▒▒▒▒▒▒▒░ │ │    ",
            "    │(___)─────────(___)│    ",
        ]
        cat_cx = int(w * 0.28) if wide else cx
        cat_cy = stage_top + int(stage_h * 0.34)
        sy = cat_cy - len(cat_art) // 2
        for ry, line in enumerate(cat_art):
            sx = cat_cx - len(line) // 2
            for rx, ch in enumerate(line):
                if ch != " ":
                    canvas.set_cell(sx + rx, sy + ry, ch, C_GOLD if ch in ("M", "▼", "●") else C_ORANGE)
        canvas.draw_text(cat_cx + 14, cat_cy + 3, "~~~~~" if int(t * 4) % 2 == 0 else "~~~~/", C_GOLD)

        if wide:
            ann_x = cat_cx + 19
            canvas.draw_text(ann_x, cat_cy - 3, "──> M-STRIPE (Tabby Mark)", C_GOLD)
            canvas.draw_text(ann_x, cat_cy - 1, "──> VIBRISSAE (Whiskers)", C_WHITE)
            canvas.draw_text(ann_x, cat_cy + 1, "──> THORAX (26Hz Purr)", C_ORANGE)

            # 右上角平衡谐波频谱面板
            px_box = int(w * 0.65)
            pw_box = min(36, w - px_box - 15)
            if pw_box >= 28:
                py_box = max(stage_top + 3, cat_cy - 4)
                canvas.draw_box(px_box, py_box, pw_box, 8, C_GOLD, (14, 12, 22))
                canvas.draw_text(px_box + 2, py_box + 1, "[ 26Hz PURR HARMONICS ]", C_GOLD, (14, 12, 22))
                for hi_idx, (hz_lbl, mult) in enumerate((("F0 26Hz", 1.0), ("F1 52Hz", 0.72), ("F2 78Hz", 0.48))):
                    val = clamp(0.45 + 0.50 * beat * mult + 0.12 * math.sin(t * 9.0 + hi_idx), 0.15, 1.0)
                    bl = max(2, min(14, pw_box - 15))
                    fn = int(bl * val)
                    canvas.draw_text(px_box + 2, py_box + 3 + hi_idx, f"{hz_lbl} [{'#'*fn}{'.'*(bl-fn)}]", C_ORANGE if hi_idx == 1 else C_WHITE, (14, 12, 22))

        wave_y0 = ph * 0.72
        px_w0 = 28 if wide else 12
        px_w1 = pw - px_w0
        for layer, amp_k, col in ((0, 0.20, C_GOLD), (1, 0.12, C_ORANGE)):
            prev = None
            for px in range(px_w0, px_w1, 2):
                val = math.sin(px * 0.14 + t * 14.0 + layer) + 0.45 * math.sin(px * 0.28 + t * 28.0)
                py = wave_y0 + val * (ph * amp_k) * (0.7 + 0.5 * beat)
                if prev is not None:
                    braille.draw_line(prev[0], prev[1], px, py, col)
                prev = (px, py)
        braille.blit_to(canvas, 0, stage_top)
        draw_formula_banner(canvas, "Purr(t) = Σ A_n · sin(2π·n·26Hz·t)  |  Felis catus", stage_top + 1, C_GOLD)
        if t >= 84.05:
            draw_kinetic_text(canvas, "ENJOYMENT", stage_bot - 4, C_GOLD, t, 84.05, 0.9, style="purr_wave", compact=True, beat=beat, accent_rgb=C_ORANGE, shadow_rgb=C_SLATE)
        return

    # ========================================================================
    # 4) 85.08 - 88.59: ★ 具象神圣几何 —— 卡巴拉生命树 + 荷鲁斯之眼
    # ========================================================================
    if t < 88.59:
        p = clamp((t - 85.08) / 3.51, 0.0, 1.0)
        if wide:
            pcx_tree = pw * 0.25
            pcx_eye = pw * 0.63
            tree_rx = pw * 0.125
            tree_ry = ph * 0.40
            node_info = draw_sephirot_tree(
                canvas, braille, pcx_tree, pcy, tree_rx, tree_ry, t, p, stage_top,
                corrupted=False, show_labels=True,
            )
            eye_scale = min(pw * 0.23, ph * 0.37)
            draw_eye_of_horus(
                braille, pcx_eye, pcy, eye_scale, t, p, beat, frame.bands, corrupted=False,
            )
            # 当创世闪电过半，在 Tiferet (美/核心) 与荷鲁斯神瞳间连出金色观测共鸣光线
            if p > 0.50:
                tx0, ty0 = pcx_tree, pcy + 0.04 * tree_ry
                tx1, ty1 = pcx_eye - eye_scale * 0.86, pcy
                res_p = ease_out_cubic(clamp((p - 0.50) / 0.35, 0.0, 1.0))
                bx = lerp(tx0, tx1, res_p)
                by = lerp(ty0, ty1, res_p)
                braille.draw_line(tx0, ty0, bx, by, C_GOLD)
                braille.draw_line(tx0, ty0 + 2.0, bx, by + 2.0, C_ECYAN)
            braille.blit_to(canvas, 0, stage_top)

            # 在点亮质点侧旁绘制清晰代号（避开圆环本身）
            for nx_c, ny_c, label, is_lit, norm_x in node_info:
                if not is_lit:
                    continue
                lx = nx_c - 6 if norm_x < -0.1 else (nx_c + 4)
                lx = max(12, min(w - 16, lx))
                if stage_top + 1 <= ny_c < stage_bot - 1:
                    canvas.draw_text(lx, ny_c, label, C_GOLD if label in ("KTR", "TFR", "MLK") else C_ECYAN)
        else:
            # 窄屏：居中绘制荷鲁斯之眼并将生命树作为背景轻量化叠加
            draw_sephirot_tree(
                canvas, braille, pcx, pcy, pw * 0.24, ph * 0.38, t, p, stage_top,
                corrupted=False, show_labels=False,
            )
            draw_eye_of_horus(
                braille, pcx, pcy, min(pw * 0.32, ph * 0.34), t, p, beat, frame.bands, corrupted=False,
            )
            braille.blit_to(canvas, 0, stage_top)

        draw_formula_banner(canvas, "SEPHIROT(10, 22) ∩ EYE_OF_HORUS  //  Observed(world) <=> Exists(God)", stage_top + 1, C_WHITE)
        if t >= 87.35:
            draw_kinetic_text(canvas, "EXISTENCE", stage_bot - 4, C_GOLD, t, 87.35, 0.95, style="halo_materialize", compact=True, beat=beat, accent_rgb=C_WHITE, shadow_rgb=C_SLATE, bg_rgb=(6, 10, 18))
        return

    # ========================================================================
    # 5) 88.59 - 103.49: 具象化 F<->M / AM<->PM / S<->M 双生装置 + TRANCE
    # ========================================================================
    if t < 103.49:
        if t < 92.02:
            render_gender_duality(canvas, braille, stage_top, stage_bot, t, beat, wide)
            return

        if t < 95.47:
            render_day_night_duality(canvas, braille, stage_top, stage_bot, t, beat, wide)
            return

        if t < 99.35:
            render_role_duality(canvas, braille, stage_top, stage_bot, t, beat, wide)
            return

        # THE TRANCE: 错版三色旋转重影 + 双重极坐标干涉星环 + 迷离星尘
        for g, col in ((-1, C_ECYAN), (0, C_WHITE), (1, C_ROSE)):
            ox = pcx + math.cos(t * 4.0 + g * 2.1) * 20.0
            oy = pcy + math.sin(t * 3.5 + g * 2.1) * 12.0
            braille.draw_circle(ox, oy, ph * 0.44, col, steps=56)

        for r_mul, k_pet, spd, r_col in ((0.52, 4.0, 1.4, C_VIOLET), (0.34, 6.0, -2.0, C_ECYAN)):
            prev_tr = None
            for k in range(85):
                a_tr = (k / 84.0) * TAU
                rr_tr = ph * r_mul * (1.0 + 0.24 * math.sin(k_pet * a_tr + t * spd))
                px_tr = pcx + math.cos(a_tr) * rr_tr * 1.45
                py_tr = pcy + math.sin(a_tr) * rr_tr
                if prev_tr is not None:
                    braille.draw_line(prev_tr[0], prev_tr[1], px_tr, py_tr, r_col)
                prev_tr = (px_tr, py_tr)
        for s_i in range(20):
            ang_s = (s_i / 20.0) * TAU + t * (0.9 if s_i % 2 == 0 else -0.7)
            rad_s = ph * (0.28 + 0.42 * ((s_i % 5) / 4.0))
            sx_s = int(pcx + math.cos(ang_s) * rad_s * 1.45)
            sy_s = int(pcy + math.sin(ang_s) * rad_s * 0.90)
            if 28 <= sx_s < pw - 28 and 2 <= sy_s < ph - 2:
                braille.set_px(sx_s, sy_s, C_WHITE if s_i % 3 == 0 else C_ROSE)

        braille.blit_to(canvas, 0, stage_top)
        draw_formula_banner(canvas, "Φ(t) = ωt + δ_phase  //  DESYNCHRONIZED TRANCE", stage_top + 1, C_VIOLET)
        if t >= 101.20:
            draw_kinetic_text(canvas, "TRANCE", cy, C_WHITE, t, 101.20, 1.5, style="chromatic_drift", compact=False, size=5, beat=beat, accent_rgb=C_ROSE, shadow_rgb=C_SLATE, bg_rgb=(7, 11, 22))
        return

    # ========================================================================
    # 6) 103.49 - 118.33: ★ 真实频谱驱动全宽三舱 ICU 生命体征监护仪
    # ========================================================================
    render_icu_monitor(canvas, braille, frame, stage_top, stage_bot)
