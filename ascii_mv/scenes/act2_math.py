"""
第二幕（满画幅巨物版）：大尺度 4D 超立方体、满高单位圆与正弦切线、全幅裁切时空时钟 (0:29.71 - 1:14.05)
"""

import math
from ..core.backdrop import draw_formula_banner
from ..core.canvas import (
    ASCII_RAMP, C_CRIMSON, C_CYAN, C_DIM, C_ECYAN, C_EMERALD, C_GOLD, C_MUTED, C_ROSE, C_SLATE, C_VIOLET, C_WHITE,
    ICO_EDGES, ICO_VERTS, TAU, TESSERACT_EDGES, clamp, ease_out_cubic, lerp,
    project_3d, project_tesseract, scale_rgb,
)
from ..core.kinetic import draw_kinetic_text


def _loss_hash01(a: int, b: int, c: int) -> float:
    v = (a * 73856093) ^ (b * 19349663) ^ (c * 83492791)
    v = ((v >> 13) ^ v) * 1274126177
    return ((v ^ (v >> 16)) & 0xFFFF) / 65536.0


def render_loss_landscape(
    braille,
    pcx: float,
    pcy: float,
    scale_x: float,
    scale_y: float,
    yaw: float,
    *,
    grid_n: int = 9,
    col_mesh=C_ECYAN,
    col_valley=C_GOLD,
    destroy_y: float | None = None,
    seed_t: float = 0.0,
) -> tuple[float, float]:
    """
    渲染可复用 3D 损失曲面模型网格（0:59-1:07 训练收敛 & 1:58 激光摧毁镜像共用）：
    当 destroy_y 不为 None 时，激光线以上的网格将解体飘散为猩红/暗灰碎片。
    返回谷底全局最优点 (0, 0) 的屏幕投影坐标 (vx, vy)。
    """
    c_y, s_y = math.cos(yaw), math.sin(yaw)

    def _proj(u: float, v: float) -> tuple[float, float, float]:
        z = 0.55 * (u * u + v * v) - 0.18 * math.cos(2.8 * u) * math.cos(2.8 * v) - 0.18
        xr = u * c_y + v * s_y
        dr = -u * s_y + v * c_y
        sx = pcx + xr * scale_x
        sy = pcy + dr * scale_y * 0.52 - z * scale_y * 0.92
        return sx, sy, u * u + v * v

    pts: list[list[tuple[float, float, float]]] = []
    for i in range(grid_n):
        u = -1.0 + 2.0 * (i / max(1, grid_n - 1))
        row = []
        for j in range(grid_n):
            v = -1.0 + 2.0 * (j / max(1, grid_n - 1))
            row.append(_proj(u, v))
        pts.append(row)

    # 边连接绘制（激光线下方保持完整网格，上方碎片化）
    for i in range(grid_n):
        for j in range(grid_n):
            x0, y0, r2_0 = pts[i][j]
            for ni, nj in ((i + 1, j), (i, j + 1)):
                if ni >= grid_n or nj >= grid_n:
                    continue
                x1, y1, r2_1 = pts[ni][nj]
                if destroy_y is not None and (y0 <= destroy_y or y1 <= destroy_y):
                    continue
                is_val = (r2_0 < 0.25 or r2_1 < 0.25)
                braille.draw_line(x0, y0, x1, y1, col_valley if is_val else col_mesh)

            if destroy_y is not None and y0 <= destroy_y:
                h1 = _loss_hash01(i, j, int(seed_t * 10))
                h2 = _loss_hash01(j + 7, i + 3, 19)
                fall = clamp((destroy_y - y0) * 0.35, 0.0, 14.0) + h1 * 4.5
                fx = x0 + (h2 - 0.5) * 14.0
                fy = y0 - fall * 0.4 + h1 * 5.0
                col_frag = C_CRIMSON if (i + j) % 2 == 0 else C_SLATE
                braille.draw_circle(fx, fy, 2.2, col_frag, steps=4)

    vx, vy, _ = _proj(0.0, 0.0)
    return vx, vy


def render_act2(canvas, braille, frame):
    t = frame.t
    beat = frame.beat
    w, h = canvas.w, canvas.h
    stage_top, stage_bot = 2, h - 5
    stage_h = max(10, stage_bot - stage_top)
    cy = stage_top + stage_h // 2
    cx = w // 2

    braille.clear()
    pw, ph = braille.pw, braille.ph
    pcx, pcy = pw * 0.5, ph * 0.5

    # 1) 29.71 - 33.41: 4D 超立方体（2.4x 放大占据屏幕中轴上下绝大部分高度 + 完整 4x4 旋转矩阵）
    if t < 33.41:
        theta = t * 0.9
        scale = ph * (0.37 + 0.05 * beat)
        pts4 = project_tesseract(theta, t * 0.6, t * 0.35, t * 0.25, pcx, pcy * 0.86, scale)
        for a, b, is_4d in TESSERACT_EDGES:
            braille.draw_line(pts4[a][0], pts4[a][1], pts4[b][0], pts4[b][1], C_GOLD if is_4d else C_ECYAN)
        for x, y, _ in pts4:
            braille.draw_circle(x, y, 2.4, C_WHITE, steps=8)
        braille.blit_to(canvas, 0, stage_top)

        if w >= 108:
            c_v, s_v = math.cos(theta), math.sin(theta)
            canvas.draw_text(14, stage_top + 4, "R_xw(θ) ∈ SO(4):", C_GOLD)
            canvas.draw_text(14, stage_top + 5, f"[{c_v:+.2f}   0     0   {-s_v:+.2f}]", C_ECYAN)
            canvas.draw_text(14, stage_top + 6, f"[  0     1     0     0  ]", C_MUTED)
            canvas.draw_text(14, stage_top + 7, f"[  0     0     1     0  ]", C_MUTED)
            canvas.draw_text(14, stage_top + 8, f"[{s_v:+.2f}   0     0   {c_v:+.2f}]", C_ECYAN)

        draw_formula_banner(canvas, "P_4->2 = K3 * K4 * R_xw(θ) * V_i  (16 vertices, 32 edges)", stage_top + 1, C_GOLD)
        if t >= 32.40:
            draw_kinetic_text(canvas, "DIMENSION", stage_bot - 4, C_ECYAN, t, 32.40, 0.7, style="dim_unfold", compact=True, beat=beat, accent_rgb=C_GOLD, shadow_rgb=C_SLATE)
        return

    # 2) 33.41 - 37.07: 欧拉单位圆（直径占舞台 82% 高度）+ 右侧宽幅 sin(θ) 展开
    if t < 37.07:
        ucx = pw * 0.32
        r = ph * 0.38 * (1.0 + 0.04 * beat)
        ang = t * 2.4
        braille.draw_circle(ucx, pcy, r, C_ECYAN, steps=84)
        braille.draw_circle(ucx, pcy, r * 0.65, C_DIM, steps=56)
        px = ucx + math.cos(ang) * r
        py = pcy - math.sin(ang) * r
        braille.draw_line(ucx, pcy, px, py, C_GOLD)
        braille.draw_line(px, py, px, pcy, C_ROSE)
        braille.draw_circle(px, py, 3.6, C_WHITE, steps=10)

        prev = None
        wave_x0 = pw * 0.50
        wave_w = pw * 0.38
        for i in range(72):
            u = i / 71.0
            wx = wave_x0 + u * wave_w
            wy = pcy - math.sin(ang - u * TAU) * r
            if prev is not None:
                braille.draw_line(prev[0], prev[1], wx, wy, C_GOLD)
            prev = (wx, wy)
        braille.draw_line(px, py, wave_x0, py, C_MUTED)
        braille.blit_to(canvas, 0, stage_top)

        draw_formula_banner(canvas, f"e^(iθ) = cosθ + i·sinθ  |  C = 2πr  (θ={ang%TAU:0.2f} rad)", stage_top + 1, C_ECYAN)
        if t >= 36.00:
            draw_kinetic_text(canvas, "CIRCUMFERENCE", stage_bot - 5, C_GOLD, t, 36.00, 0.8, style="orbit_arc", compact=True, beat=beat, accent_rgb=C_ECYAN, shadow_rgb=C_SLATE)
        return

    # 3) 37.07 - 40.71: 满幅正弦波（峰谷跨越 72% 高度）+ 11 条长导数切线
    if t < 40.71:
        amp = ph * (0.34 + 0.06 * beat)
        freq = 0.045
        phase = t * 4.2
        prev = None
        for px in range(14, pw - 14, 2):
            py = pcy + math.sin(px * freq + phase) * amp
            if prev is not None:
                braille.draw_line(prev[0], prev[1], px, py, C_ECYAN)
            prev = (px, py)

        mid_slope = 0.0
        for k in range(11):
            tx = 24 + k * ((pw - 48) / 10.0)
            ty = pcy + math.sin(tx * freq + phase) * amp
            slope = math.cos(tx * freq + phase) * amp * freq
            if k == 5:
                mid_slope = slope
            dx = 34.0 / math.hypot(1.0, slope)
            dy = slope * dx
            braille.draw_line(tx - dx, ty - dy, tx + dx, ty + dy, C_GOLD if k == 5 else C_VIOLET)
            braille.draw_circle(tx, ty, 3.0, C_WHITE, steps=8)
        braille.blit_to(canvas, 0, stage_top)

        draw_formula_banner(canvas, f"f(x)=A·sin(ωx+φ)  |  dy/dx = {mid_slope:+.3f}", stage_top + 1, C_GOLD)
        if t >= 39.75:
            draw_kinetic_text(canvas, "TANGENTS", stage_bot - 5, C_GOLD, t, 39.75, 0.8, style="sine_ride", compact=True, beat=beat, accent_rgb=C_WHITE, shadow_rgb=C_SLATE)
        return

    # 4) 40.71 - 44.45: 全屏渐近极限双曲线簇（从上下边界穿屏爆出）
    if t < 44.45:
        p = clamp((t - 40.71) / 3.74, 0.0, 1.0)
        limit_x = lerp(pw * 0.85, pw * 0.64, ease_out_cubic(p))
        braille.draw_line(limit_x, 2, limit_x, ph - 2, C_GOLD)
        braille.draw_line(limit_x + 2, 2, limit_x + 2, ph - 2, C_ROSE)
        px_start = 28 if w >= 112 else 10
        for k in (-6, -4, -2, -1, 1, 2, 4, 6):
            prev = None
            for px in range(px_start, int(limit_x) - 3, 2):
                py = pcy + (k * 420.0) / max(4.0, limit_x - px)
                if py < 2 or py > ph - 2:
                    prev = None
                    continue
                if prev is not None:
                    braille.draw_line(prev[0], prev[1], px, py, C_ECYAN if k > 0 else C_VIOLET)
                prev = (px, py)
        braille.blit_to(canvas, 0, stage_top)

        draw_formula_banner(canvas, "lim_{x -> a-} 1 / (a - x) = +∞  //  BOUNDARY CONVERGENCE", stage_top + 1, C_GOLD)
        if t >= 43.20:
            draw_kinetic_text(canvas, "LIMITATIONS", cy, C_GOLD, t, 43.20, 1.0, style="asymptote_press", compact=True, beat=beat, accent_rgb=C_ROSE, shadow_rgb=C_SLATE, extra=limit_x / 2.0)
        return

    # 5) 44.45 - 59.22: Pre-Chorus 1
    if t < 59.22:
        # AC -> DC 上下全高双轨示波器（跨度拉大并约束在中间安全区）
        if t < 47.67:
            rectify = ease_out_cubic(clamp((t - 45.2) / 2.1, 0.0, 1.0))
            prev_ac = prev_dc = None
            y_ac = ph * 0.24
            y_dc = ph * 0.80
            px0 = 28 if w >= 112 else 10
            px1 = pw - px0
            for px in range(px0, px1, 2):
                s_val = math.sin(px * 0.14 - t * 18.0)
                py1 = y_ac + s_val * (ph * 0.16)
                dc_val = abs(s_val) * (1.0 - rectify * 0.90) + rectify * 0.72
                py2 = y_dc - dc_val * (ph * 0.18)
                if prev_ac is not None:
                    braille.draw_line(prev_ac[0], prev_ac[1], px, py1, C_CYAN)
                    braille.draw_line(prev_dc[0], prev_dc[1], px, py2, C_GOLD)
                prev_ac, prev_dc = (px, py1), (px, py2)
            # 中心分割准线，上下轨道彻底清晰分明
            braille.draw_line(px0, pcy, px1, pcy, C_SLATE)
            braille.blit_to(canvas, 0, stage_top)
            if w >= 112:
                canvas.draw_text(16, stage_top + 3, "CH1: AC INPUT  (I_0 sin wt)", C_CYAN)
                ripple = 1.0 - rectify * 0.96
                canvas.draw_text(16, stage_bot - 3, f"CH2: DC OUTPUT (V_RIPPLE: {ripple:.2f}V)", C_GOLD)
            draw_formula_banner(canvas, "I_AC = I0·sin(ωt)  ==>  I_DC = <|I0·sin(ωt)|>", stage_top + 1, C_GOLD)
            if t >= 45.65:
                draw_kinetic_text(canvas, "AC -> DC", cy, C_GOLD, t, 45.65, 1.8, style="ac_rectify", compact=False, size=5, beat=beat, accent_rgb=C_CYAN, shadow_rgb=C_SLATE, extra=rectify, bg_rgb=(7, 11, 22))
            return

        # SO DIZZY: 满屏对数螺线 ASCII 漩涡（收窄边界以保护左右遥测栏）
        if t < 51.36:
            aspect = 2.0
            x0_dz = 15 if w >= 112 else 4
            for y in range(stage_top + 2, stage_bot):
                dy = (y - cy) * aspect
                for x in range(x0_dz, w - x0_dz):
                    dx = x - cx
                    r = math.hypot(dx, dy)
                    if r < 1.5:
                        continue
                    a = math.atan2(dy, dx)
                    v = math.sin(math.log(r + 1.0) * 5.0 - t * 9.5 + a * 3.0) * 0.5 + 0.5
                    ch = ASCII_RAMP[int(v * (len(ASCII_RAMP) - 1))]
                    canvas.set_cell(x, y, ch, scale_rgb(C_VIOLET if (int(a * 2 + r) % 2 == 0) else C_ECYAN, 0.45 + 0.55 * v))
            draw_formula_banner(canvas, "r(θ) = a · exp(b · θ)  //  LOGARITHMIC VORTEX", stage_top + 1, C_VIOLET)
            if t >= 49.35:
                draw_kinetic_text(canvas, "SO DIZZY", cy, C_WHITE, t, 49.35, 1.8, style="vortex_sway", compact=False, size=5, beat=beat, accent_rgb=C_VIOLET, shadow_rgb=C_SLATE)
            return

        # A.D <-> B.C: 宏大满画幅时钟表盘 + 内圈时间涟漪环与逆转星尘
        if t < 55.08:
            r = ph * 0.50
            braille.draw_circle(pcx, pcy, r, C_GOLD, steps=96)
            braille.draw_circle(pcx, pcy, r * 0.84, C_DIM, steps=72)
            braille.draw_circle(pcx, pcy, r * 0.58, C_SLATE, steps=48)
            braille.draw_circle(pcx, pcy, r * 0.30, C_DIM, steps=36)
            braille.draw_circle(pcx, pcy, 4.5, C_WHITE, steps=16)
            for k in range(24):
                a = (k / 24.0) * TAU
                tick_in = 0.84 if k % 2 == 0 else 0.92
                braille.draw_line(pcx + math.cos(a) * r * tick_in, pcy + math.sin(a) * r * tick_in, pcx + math.cos(a) * r, pcy + math.sin(a) * r, C_WHITE if k % 2 == 0 else C_MUTED)
            # 内圈逆转时间尘粒
            for d_i in range(18):
                ad = -t * (1.8 + (d_i % 3) * 0.6) + (d_i / 18.0) * TAU
                rd = r * (0.24 + 0.50 * ((d_i % 6) / 5.0))
                braille.set_px(int(pcx + math.cos(ad) * rd), int(pcy + math.sin(ad) * rd), C_ECYAN if d_i % 2 == 0 else C_GOLD)
            ah, am = -t * 3.5, -t * 15.0
            braille.draw_line(pcx, pcy, pcx + math.cos(ah) * r * 0.58, pcy + math.sin(ah) * r * 0.58, C_GOLD)
            braille.draw_line(pcx, pcy, pcx + math.cos(am) * r * 0.88, pcy + math.sin(am) * r * 0.88, C_ECYAN)
            braille.blit_to(canvas, 0, stage_top)
            yr = int(lerp(2026, -3200, clamp((t - 52.0) / 3.0, 0.0, 1.0)))
            draw_formula_banner(canvas, f"Δt' = γ(Δt - vΔx/c^2)  |  EPOCH: {abs(yr)} {'B.C.' if yr < 0 else 'A.D.'}", stage_top + 1, C_GOLD)
            if t >= 53.00:
                draw_kinetic_text(canvas, "A.D <-> B.C", cy + 5, C_ECYAN, t, 53.00, 1.4, style="time_rewind", compact=True, beat=beat, accent_rgb=C_GOLD, shadow_rgb=C_SLATE, bg_rgb=(7, 11, 22))
            return

        # UNITE: 横贯全屏、占满高度的连续利萨如双螺旋
        sep = lerp(0.85, 0.04, ease_out_cubic(clamp((t - 55.2) / 3.4, 0.0, 1.0)))
        prev1 = prev2 = None
        for s in range(220):
            u = (s / 219.0) * TAU * 2.0
            x1 = pcx + math.sin(u * 2 + t * 2.6) * (pw * 0.34) - pw * 0.14 * sep
            y1 = pcy + math.sin(u * 3 + t * 1.4) * (ph * 0.40)
            x2 = pcx - math.sin(u * 2 + t * 2.6) * (pw * 0.34) + pw * 0.14 * sep
            y2 = pcy + math.cos(u * 3 - t * 1.4) * (ph * 0.40)
            if prev1 is not None:
                braille.draw_line(prev1[0], prev1[1], x1, y1, C_ECYAN)
                braille.draw_line(prev2[0], prev2[1], x2, y2, C_GOLD)
            prev1, prev2 = (x1, y1), (x2, y2)
        braille.blit_to(canvas, 0, stage_top)
        draw_formula_banner(canvas, "Ψ_total = α·|me> + β·|you>  //  ENTANGLED STATE", stage_top + 1, C_GOLD)
        if t >= 56.75:
            draw_kinetic_text(canvas, "UNITE", stage_bot - 5, C_WHITE, t, 56.75, 1.6, style="merge_collide", compact=False, size=5, beat=beat, accent_rgb=C_GOLD, shadow_rgb=C_SLATE)
        return

    # 6) 59.22 - 74.05: Chorus 1（3D 损失曲面训练 -> 收敛暖金 -> CV微笑锁定 -> 双核共游沙盒）
    wide = w >= 112
    if t < 62.8:
        # 59.22 - 62.80 STIMULATIONS: 3D 损失曲面梯度下降寻优
        p = clamp((t - 59.22) / 3.58, 0.0, 1.0)
        l_cx = pw * 0.38 if wide else pcx
        l_cy = ph * 0.52
        sx = min(pw * 0.25, ph * 0.58)
        sy = ph * 0.36
        yaw = t * 0.55
        render_loss_landscape(braille, l_cx, l_cy, sx, sy, yaw, col_mesh=C_ECYAN, col_valley=C_GOLD)

        # 螺旋滚落寻优参数光球 θ_t 与 14 点历史下降轨迹
        c_y, s_y = math.cos(yaw), math.sin(yaw)
        trail = []
        for k in range(15):
            pk = clamp(p - (14 - k) * 0.045, 0.0, 1.0)
            r_k = lerp(0.92, 0.16, ease_out_cubic(pk))
            ang_k = -(59.22 + pk * 3.58) * 3.8
            uk, vk = r_k * math.cos(ang_k), r_k * math.sin(ang_k)
            zk = 0.55 * (uk * uk + vk * vk) - 0.18 * math.cos(2.8 * uk) * math.cos(2.8 * vk) - 0.18
            px = l_cx + (uk * c_y + vk * s_y) * sx
            py = l_cy + (-uk * s_y + vk * c_y) * sy * 0.52 - zk * sy * 0.92
            trail.append((px, py))
        for k in range(len(trail) - 1):
            braille.draw_line(trail[k][0], trail[k][1], trail[k + 1][0], trail[k + 1][1], C_GOLD if k > 7 else C_DIM)
        bx, by = trail[-1]
        braille.draw_circle(bx, by, 4.5, C_WHITE, steps=14)
        braille.draw_circle(bx, by, 2.2, C_GOLD, steps=10)
        braille.blit_to(canvas, 0, stage_top)

        if wide:
            box_x = int(w * 0.67)
            box_w = min(40, w - box_x - 14)
            if box_w >= 26:
                box_y = max(stage_top + 4, cy - 6)
                canvas.draw_box(box_x, box_y, box_w, 12, C_ECYAN, (8, 13, 25))
                ep = int(lerp(1, 480, p))
                loss_v = lerp(2.84, 0.038, ease_out_cubic(p))
                rew_v = lerp(0.15, 0.89, p)
                canvas.draw_text(box_x + 2, box_y + 1, "MODEL : ALIGN_v1.0 [TRAIN]"[:box_w - 4], C_WHITE, (8, 13, 25))
                canvas.draw_text(box_x + 2, box_y + 3, f"EPOCH : {ep:03d} / 512"[:box_w - 4], C_ECYAN, (8, 13, 25))
                canvas.draw_text(box_x + 2, box_y + 5, f"LOSS  : {loss_v:.4f}  [-]"[:box_w - 4], C_GOLD, (8, 13, 25))
                canvas.draw_text(box_x + 2, box_y + 7, f"REWARD: {rew_v:.3f}   [+]"[:box_w - 4], C_EMERALD, (8, 13, 25))
                canvas.draw_text(box_x + 2, box_y + 9, "INPUT : STIMULATIONS"[:box_w - 4], C_MUTED, (8, 13, 25))

        draw_formula_banner(canvas, "θ_{t+1} = θ_t - η·∇L(θ_t)  //  TRAINING ON STIMULATIONS", stage_top + 1, C_ECYAN)
        if t >= 61.80:
            draw_kinetic_text(canvas, "STIMULATIONS", stage_bot - 4, C_WHITE, t, 61.80, 0.8, style="electric_spark", compact=True, beat=beat, accent_rgb=C_GOLD, shadow_rgb=C_SLATE, bg_rgb=(7, 11, 22))
        return

    if t < 66.60:
        # 62.80 - 66.60 SATISFACTION: 同一 3D 模型收敛锁入谷底暖金锚点
        p = clamp((t - 62.80) / 3.80, 0.0, 1.0)
        l_cx = pw * 0.38 if wide else pcx
        l_cy = ph * 0.44
        sx = min(pw * 0.25, ph * 0.54)
        sy = ph * 0.32
        vx, vy = render_loss_landscape(braille, l_cx, l_cy, sx, sy, t * 0.45, col_mesh=C_GOLD, col_valley=C_WHITE)

        # 谷底最优点 θ* 光球 + 3 层扩展同心收敛波纹环
        braille.draw_circle(vx, vy, 4.8, C_WHITE, steps=16)
        for ring in range(3):
            rp = ((t * 0.85 + ring / 3.0) % 1.0)
            braille.draw_circle(vx, vy, 6.0 + rp * ph * 0.22, C_GOLD if ring != 1 else C_WHITE, steps=36)
        braille.blit_to(canvas, 0, stage_top)

        if wide:
            box_x = int(w * 0.67)
            box_w = min(40, w - box_x - 14)
            if box_w >= 26:
                box_y = max(stage_top + 4, cy - 6)
                canvas.draw_box(box_x, box_y, box_w, 12, C_GOLD, (8, 13, 25))
                canvas.draw_text(box_x + 2, box_y + 1, "[OK] MODEL CONVERGED"[:box_w - 4], C_EMERALD, (8, 13, 25))
                canvas.draw_text(box_x + 2, box_y + 3, "EPOCH : 512 / 512  [DONE]"[:box_w - 4], C_WHITE, (8, 13, 25))
                canvas.draw_text(box_x + 2, box_y + 5, "LOSS  : 0.0001 (GLOBAL MIN)"[:box_w - 4], C_GOLD, (8, 13, 25))
                canvas.draw_text(box_x + 2, box_y + 7, "REWARD: 1.000   [PEAK]"[:box_w - 4], C_EMERALD, (8, 13, 25))
                canvas.draw_text(box_x + 2, box_y + 9, "CHKPT : v1.0_ALIGNED SAVED"[:box_w - 4], C_ECYAN, (8, 13, 25))

        sat_p = clamp((t - 62.80) / 3.2, 0.15, 1.0)
        bw = min(76, w - 30)
        fill = int(bw * sat_p)
        canvas.draw_centered_text(stage_bot - 1, f"ALIGNMENT [{ '█'*fill }{'░'*(bw-fill)}] {int(sat_p*100):3d}%", C_GOLD)
        draw_formula_banner(canvas, "θ* = argmin L(θ)  //  MODEL_v1.0_ALIGNED CONVERGED", stage_top + 1, C_GOLD)
        if t >= 65.20:
            draw_kinetic_text(canvas, "SATISFACTION", stage_bot - 6, C_GOLD, t, 65.20, 1.0, style="bloom_ripple", compact=True, beat=beat, accent_rgb=C_WHITE, shadow_rgb=C_SLATE, bg_rgb=(7, 11, 22))
        return

    if t < 70.08:
        # 66.60 - 70.08 Make you happy -> EXECUTION: 暖金谐振光花绽放 + 用户愉悦心流回执卡片
        from ..core.canvas import lerp_rgb
        p = clamp((t - 66.60) / 2.40, 0.0, 1.0)
        bloom = ease_out_cubic(p)
        b_cx = pw * 0.37 if wide else pcx
        b_cy = pcy
        base_r = min(pw * 0.21, ph * 0.39) * lerp(0.32, 1.0, bloom) * (1.0 + 0.045 * beat)

        # 三层柔和旋转极坐标花瓣光波（外层玫瑰粉 -> 中层暖金 -> 内层暖白金）
        layers = (
            (1.00, 0.22, 5.0, -t * 1.1, 0.0, C_ROSE),
            (0.72, 0.20, 5.0,  t * 0.8, 0.6, C_GOLD),
            (0.42, 0.14, 6.0, -t * 1.6, 0.0, lerp_rgb(C_GOLD, C_WHITE, 0.65)),
        )
        steps = 96
        for r_mul, mod_amp, petals, phase_t, phase_off, col_l in layers:
            prev_pt = None
            for k in range(steps + 1):
                ang = (k / steps) * TAU
                rad = base_r * r_mul * (1.0 + mod_amp * math.cos(petals * ang + phase_t + phase_off))
                px = b_cx + math.cos(ang) * rad * 1.12
                py = b_cy + math.sin(ang) * rad * 0.88
                if prev_pt is not None:
                    braille.draw_line(prev_pt[0], prev_pt[1], px, py, col_l)
                prev_pt = (px, py)

        # 花心暖白微光圈与 10 道向四周轻柔舒展的暖金短光芒线
        braille.draw_circle(b_cx, b_cy, 4.0 + 1.5 * beat, C_WHITE, steps=16)
        for ray_i in range(10):
            r_ang = (ray_i / 10.0) * TAU + t * 0.35
            r_in = base_r * 0.25
            r_out = base_r * (0.56 + 0.06 * math.sin(t * 4.0 + ray_i))
            braille.draw_line(
                b_cx + math.cos(r_ang) * r_in * 1.12,
                b_cy + math.sin(r_ang) * r_in * 0.88,
                b_cx + math.cos(r_ang) * r_out * 1.12,
                b_cy + math.sin(r_ang) * r_out * 0.88,
                lerp_rgb(C_GOLD, C_WHITE, 0.35),
            )

        # 24 颗暖色星尘粒子随绽放飘向上方
        for s_i in range(24):
            ang_s = (s_i / 24.0) * TAU + 0.4 * math.sin(t * 0.9 + s_i)
            drift = ((p * 1.15 + s_i * 0.042) % 1.0)
            rad_s = base_r * lerp(0.35, 1.38, drift)
            sx = int(b_cx + math.cos(ang_s) * rad_s * 1.15)
            sy = int(b_cy + math.sin(ang_s) * rad_s * 0.85 - drift * 8.0)
            if 2 <= sx < pw - 2 and 2 <= sy < ph - 2:
                s_col = C_WHITE if s_i % 4 == 0 else (C_GOLD if s_i % 2 == 0 else C_ROSE)
                braille.set_px(sx, sy, scale_rgb(s_col, clamp(1.1 - drift * 0.7, 0.25, 1.0)))

        braille.blit_to(canvas, 0, stage_top)

        # 在花瓣周遭空白安全处点缀少量暖色星点字符
        star_chars = (".", "*", "+")
        for c_i in range(12):
            sx_ch = int((b_cx / 2.0) + math.cos(c_i * 0.55 + t * 0.5) * (w * (0.12 if wide else 0.22)))
            sy_ch = int(cy + math.sin(c_i * 0.75 - t * 0.6) * (stage_h * 0.34))
            if (15 if wide else 2) <= sx_ch < (int(w * 0.58) if wide else w - 2) and stage_top + 2 <= sy_ch < stage_bot - 2:
                if canvas.chars[sy_ch][sx_ch] == " ":
                    twinkle = 0.45 + 0.55 * (0.5 + 0.5 * math.sin(t * 4.5 + c_i))
                    canvas.set_cell(sx_ch, sy_ch, star_chars[c_i % 3], scale_rgb(C_GOLD if c_i % 2 == 0 else C_ROSE, twinkle))

        if wide:
            box_x = int(w * 0.60)
            box_w = min(44, w - box_x - 14)
            if box_w >= 30:
                box_y = max(stage_top + 4, cy - 6)
                bg_card = (14, 12, 22)
                canvas.draw_box(box_x, box_y, box_w, 13, C_GOLD, bg_card)
                h_pct = int(lerp(24, 100, bloom))
                h_fill = clamp(int(round(12 * lerp(0.24, 1.0, bloom))), 1, 12)
                res_txt = "RESONANCE : ME ===<3=== YOU" if bloom > 0.55 else "RESONANCE : ME ---...--- YOU"
                reply_full = 'USER > "thank you... :)"'
                reply_p = clamp((t - 66.95) / 1.15, 0.0, 1.0)
                reply_n = max(6, int(len(reply_full) * reply_p))
                cond_ok = t >= 67.85
                next_ok = t >= 68.30
                canvas.draw_text(box_x + 2, box_y + 1, "[ USER_CHANNEL // WARM_SYNC ]"[:box_w - 4], C_GOLD, bg_card)
                canvas.draw_text(box_x + 2, box_y + 3, f"HAPPINESS : [{'#' * h_fill}{'.' * (12 - h_fill)}] {h_pct:3d}%"[:box_w - 4], C_EMERALD if bloom > 0.6 else C_GOLD, bg_card)
                canvas.draw_text(box_x + 2, box_y + 5, res_txt[:box_w - 4], C_ROSE, bg_card)
                canvas.draw_text(box_x + 2, box_y + 7, reply_full[:reply_n][:box_w - 4], C_WHITE, bg_card)
                canvas.draw_text(box_x + 2, box_y + 9, ("COND > USER.HAPPY == true [OK]" if cond_ok else "COND > LISTENING TO USER...")[:box_w - 4], C_EMERALD if cond_ok else C_MUTED, bg_card)
                canvas.draw_text(box_x + 2, box_y + 11, ("NEXT > world.execute(me);" if next_ok else "NEXT > AWAITING_SIGNAL...")[:box_w - 4], C_GOLD if next_ok else C_SLATE, bg_card)
        else:
            canvas.draw_centered_text(stage_bot - 2, 'USER > "thank you... :)"  |  HAPPY: 100%', C_GOLD)

        draw_formula_banner(canvas, "if (user.happy == true)  ==>  world.execute(me);", stage_top + 1, C_GOLD if bloom > 0.5 else C_ECYAN)
        if t >= 69.20:
            draw_kinetic_text(canvas, "EXECUTION", cy, C_WHITE, t, 69.20, 0.75, style="slam_impact", compact=False, size=5, beat=beat, accent_rgb=C_GOLD, shadow_rgb=C_ROSE, bg_rgb=(14, 10, 20))
        return

    # 70.08 - 74.05 SIMULATION: 紫色 3D 二十面体沙盒内的 [ME] 与 [YOU] 双核温柔共舞
    proj = [project_3d(v, t * 0.9, t * 1.2, 0.3, pcx, pcy, ph * (0.46 + 0.05 * beat)) for v in ICO_VERTS]
    for a, b in ICO_EDGES:
        braille.draw_line(proj[a][0], proj[a][1], proj[b][0], proj[b][1], C_VIOLET)

    # 双核绕中心对称公转 + 短拖尾
    orb_rx, orb_ry = ph * 0.24, ph * 0.15
    for who, phase_off, col_orb in ((0, 0.0, C_ECYAN), (1, math.pi, C_GOLD)):
        prev_o = None
        for k in range(8):
            tk = t - (7 - k) * 0.06
            ak = tk * 2.4 + phase_off
            ox = pcx + math.cos(ak) * orb_rx * 1.2
            oy = pcy + math.sin(ak) * orb_ry
            if prev_o is not None:
                braille.draw_line(prev_o[0], prev_o[1], ox, oy, scale_rgb(col_orb, 0.3 + 0.1 * k))
            prev_o = (ox, oy)
        braille.draw_circle(prev_o[0], prev_o[1], 4.2, col_orb, steps=12)
        braille.draw_circle(prev_o[0], prev_o[1], 2.0, C_WHITE, steps=8)

    braille.blit_to(canvas, 0, stage_top)
    canvas.draw_centered_text(stage_bot - 6, "SANDBOX_M^3: { ME, YOU } // CO-EXIST", C_VIOLET)
    draw_formula_banner(canvas, "Manifold M^3: ||p|| <= R_sandbox  //  CONTAINED", stage_top + 1, C_VIOLET)
    if t >= 73.00:
        draw_kinetic_text(canvas, "SIMULATION", stage_bot - 4, C_VIOLET, t, 73.00, 0.9, style="cage_glitch", compact=True, beat=beat, accent_rgb=C_ECYAN, shadow_rgb=C_SLATE, bg_rgb=(7, 11, 22))
