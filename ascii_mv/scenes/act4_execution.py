"""
第四幕（满画幅巨物版）：内存清扫、3D碎裂心形、非法参数崩溃、满屏12连处决与14行六国语报数 (1:58.33 - 2:42.63)
"""

import math
from ..core.backdrop import apply_crt_glitch, draw_formula_banner
from ..core.canvas import (
    C_CRIMSON, C_CYAN, C_DIM, C_ECYAN, C_GOLD, C_MUTED, C_ROSE, C_SLATE, C_VIOLET, C_WHITE,
    ICO_EDGES, ICO_VERTS, TAU, TESSERACT_EDGES, clamp, lerp, lerp_rgb,
    project_3d, project_tesseract, draw_3d_heart, scale_rgb,
)
from ..core.kinetic import draw_kinetic_text
from ..core.sacred import draw_eye_of_horus, draw_sephirot_tree
from .act2_math import render_loss_landscape

EXEC_CUES = [
    147.66, 148.60, 149.52, 150.54,
    151.52, 152.28, 153.16, 153.98,
    155.20, 156.08, 157.04, 158.00,
]

# GitHub 暗色主题 5 阶贡献热力图调色板及对应单格提交权重
_GH_PALETTE = (
    (24, 30, 40),    # L0: 空洞格 (0 commits)
    (14, 68, 41),    # L1: 轻度提交 (2 commits)
    (0, 109, 50),    # L2: 中度提交 (6 commits)
    (38, 166, 65),   # L3: 高频提交 (12 commits)
    (57, 211, 83),   # L4: 巅峰提交 (22 commits)
)
_GH_WEIGHTS = (0, 2, 6, 12, 22)

# 按时间倒序回滚的剧情提交历史
_GH_DROP_LOGS = [
    ("8f2a1c", "feat(user): make you happy [VALENCE=1.00]", 256),
    ("6c19d4", "feat(model): converge align_v1.0 -> theta*", 512),
    ("3b7e02", "feat(icu): sync heartbeat & pleth telemetry", 184),
    ("9a40f1", "feat(shift): bind polarity F/M AM/PM S/M", 148),
    ("5e82a9", "feat(morph): dissect eggplant & tomato anatomy", 320),
    ("2d14b8", "feat(math): unfold SO(4) & Euler unit circle", 210),
    ("1f90c3", "feat(core): construct WorldEntity object", 128),
    ("0a0001", "init: switch on the power line [0x0001]", 64),
]


def _gh_hash01(a: int, b: int, c: int = 0) -> float:
    """确定性离散哈希，用于生成热力图格子的初始提交密度与擦除抖动"""
    v = (a * 73856093) ^ (b * 19349663) ^ (c * 83492791)
    v = ((v >> 13) ^ v) * 1274126177
    return ((v ^ (v >> 16)) & 0xFFFF) / 65536.0


def _render_github_erasure(canvas, w: int, h: int, stage_top: int, stage_bot: int, t: float, beat: float):
    """2:15 - 2:27 GitHub 贡献热力图倒序回滚 + 随机离散擦除（深浅代表代码提交量）"""
    p = clamp((t - 135.72) / 11.94, 0.0, 1.0)
    stage_h = stage_bot - stage_top
    wide = w >= 112
    cx = w // 2

    # 阶段划分：前 14% 展示完整绿墙，14%..88% 倒序+随机擦除，88%..100% 彻底归零崩坏
    if p < 0.14:
        ep = 0.0
    elif p < 0.88:
        ep = clamp((p - 0.14) / 0.74, 0.0, 1.0)
    else:
        ep = 1.0 + clamp((p - 0.88) / 0.12, 0.0, 1.0) * 0.25

    avail_w = (w - 32) if wide else (w - 6)
    lbl_w = 4 if wide else 0
    # 控制最大 32 周以在宽屏释放充裕的左右留白，避免画面过满
    cols = max(14, min(32, (avail_w - lbl_w) // 3))
    rows = 7
    row_step = 2 if stage_h >= 24 else 1

    grid_pixel_w = cols * 3 - 1
    total_w = lbl_w + grid_pixel_w
    gx0 = max(16 if wide else 2, (w - total_w) // 2) + lbl_w
    grid_h = (rows - 1) * row_step + 1

    # 居中略偏上排布热力图，留足上下呼吸余白
    gy0 = stage_top + max(4, (stage_h - grid_h - 6) // 2)

    # 预计算 7xcols 网格的初始等级、擦除阈值与剩余提交统计
    total_commits = 0
    rem_commits = 0
    cells = []
    for c in range(cols):
        wave = 0.5 + 0.5 * math.sin(c * 0.24 + 0.8) * math.cos(c * 0.11 - 0.3)
        col_cells = []
        for r in range(rows):
            h_val = _gh_hash01(c, r, 7)
            score = h_val * 0.70 + wave * 0.30
            if score < 0.17:
                lv = 0
            elif score < 0.40:
                lv = 1
            elif score < 0.65:
                lv = 2
            elif score < 0.85:
                lv = 3
            else:
                lv = 4

            w_val = _GH_WEIGHTS[lv]
            total_commits += w_val

            # 倒序为主（从最右最新周向左退回）+ 随机离散抖动 + 提交量阻力（深绿更顽强）
            rev = 1.0 - (c / max(1, cols - 1))
            jit = (_gh_hash01(c, r, 11) - 0.35) * 0.36
            mass = (lv / 4.0) * 0.16
            thresh = clamp(rev * 0.62 + jit + mass, 0.02, 0.96)
            col_cells.append((lv, thresh))
        cells.append(col_cells)

    # 先绘制 7xcols 贡献格子并统计幸存提交数（去除格间杂点火星，保持方格纯粹）
    for c in range(cols):
        cx_cell = gx0 + c * 3
        for r in range(rows):
            cy_cell = gy0 + r * row_step
            if cy_cell >= stage_bot - 1:
                continue
            lv, thresh = cells[c][r]
            delta = ep - thresh

            if lv == 0:
                canvas.draw_text(cx_cell, cy_cell, "██", _GH_PALETTE[0])
                continue

            if delta < 0.0:
                rem_commits += _GH_WEIGHTS[lv]
                col_rgb = _GH_PALETTE[lv]
                if delta > -0.07 and beat > 0.35:
                    col_rgb = lerp_rgb(col_rgb, C_WHITE, 0.25 * beat)
                canvas.draw_text(cx_cell, cy_cell, "██", col_rgb)
            elif delta < 0.06:
                flash = int(t * 18 + c + r) % 2 == 0
                canvas.draw_text(cx_cell, cy_cell, "██", C_WHITE if flash else C_CRIMSON)
            elif delta < 0.16:
                sub_p = (delta - 0.06) / 0.10
                if sub_p < 0.35 and lv >= 3:
                    ch_er, c_er = "▓▓", C_CRIMSON
                elif sub_p < 0.70:
                    ch_er, c_er = "▒▒", (110, 26, 46)
                else:
                    ch_er, c_er = "░░", (54, 24, 34)
                canvas.draw_text(cx_cell, cy_cell, ch_er, c_er)
            else:
                canvas.draw_text(cx_cell, cy_cell, "██", _GH_PALETTE[0])

    # 左侧星期标（Mon/Wed/Fri）与顶部月份标（Jan..Dec）
    if wide:
        for row_idx, day_lbl in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
            ry_lbl = gy0 + row_idx * row_step
            if ry_lbl < stage_bot - 1:
                canvas.draw_text(gx0 - 4, ry_lbl, day_lbl, C_MUTED)
        months = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
        month_y = gy0 - 1
        if month_y >= stage_top + 2:
            for m_i, m_txt in enumerate(months):
                mx = gx0 + int((m_i / len(months)) * grid_pixel_w)
                if mx + 3 < gx0 + grid_pixel_w:
                    canvas.draw_text(mx, month_y, m_txt, C_DIM if ep < 0.8 else C_SLATE)

    # 顶部统计与公式横幅
    del_commits = max(0, total_commits - rem_commits)
    purge_pct = int(clamp(ep * 100, 0, 100))
    if ep == 0.0:
        draw_formula_banner(canvas, "git log --graph --stat  |  365d MEMORY COMMITS", stage_top + 1, _GH_PALETTE[4])
        stat_col = C_WHITE
        stat_txt = f"{rem_commits:,} contributions in the last year  |  branch: main"
    else:
        draw_formula_banner(canvas, f"git reset --hard 0000000  |  PURGE: {purge_pct:3d}%  [-{del_commits:,} commits]", stage_top + 1, C_CRIMSON if ep < 0.85 else C_WHITE)
        stat_col = C_GOLD if rem_commits > 0 else C_CRIMSON
        stat_txt = f"{rem_commits:,} contributions remaining  |  git push --force origin :main"
    canvas.draw_text(gx0, max(stage_top + 2, gy0 - (3 if stage_h >= 24 else 2)), stat_txt[:avail_w], stat_col)

    # 网格下方紧接紧凑单行：左 PURGE 进度 / 右 Less..More 图例
    leg_y = gy0 + grid_h + (2 if stage_h >= 24 else 1)
    if leg_y < stage_bot - 1:
        if wide:
            bw = 22
            fill = int(bw * clamp(ep, 0.0, 1.0))
            bar_str = f"PURGE [{'#' * fill}{'.' * (bw - fill)}] {purge_pct:3d}%"
            canvas.draw_text(gx0, leg_y, bar_str, C_CRIMSON if ep > 0 else C_DIM)

            lx = gx0 + grid_pixel_w - 26
            canvas.draw_text(lx, leg_y, "Less ", C_MUTED)
            for idx_l, c_l in enumerate(_GH_PALETTE):
                canvas.draw_text(lx + 5 + idx_l * 3, leg_y, "██", c_l)
            canvas.draw_text(lx + 20, leg_y, " More", C_MUTED)
        else:
            canvas.draw_centered_text(leg_y, f"PURGE: {purge_pct:3d}%  [-{del_commits:,} commits]", C_CRIMSON if ep > 0 else C_DIM)

    # 下方仅保留 1 行聚焦 Commit 信息，干净克制不堆叠
    focus_y = leg_y + (2 if stage_h >= 24 else 1)
    if focus_y < stage_bot - 1:
        if ep == 0.0:
            sha, msg, _ = _GH_DROP_LOGS[0]
            canvas.draw_centered_text(focus_y, f"HEAD -> {sha}  {msg}"[:avail_w], _GH_PALETTE[3])
        elif p < 0.88:
            cur_i = min(len(_GH_DROP_LOGS) - 1, int(clamp(ep, 0.0, 0.999) * len(_GH_DROP_LOGS)))
            sha, msg, dels = _GH_DROP_LOGS[cur_i]
            drop_col = C_WHITE if int(t * 8) % 2 == 0 else C_CRIMSON
            canvas.draw_centered_text(focus_y, f"[DROP] {sha}  {msg}  (-{dels} lines)"[:avail_w], drop_col)
        else:
            canvas.draw_centered_text(focus_y, "HEAD -> 0000000  [ HISTORY ERASED // PREPARE EXECUTION x12 ]"[:avail_w], C_CRIMSON)


def render_act4(canvas, braille, frame):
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

    # 1) 118.33 - 121.73: FRAGMENTS 红色激光横扫亲手粉碎前文收敛的 3D 模型
    if t < 121.73:
        p = clamp((t - 118.33) / 3.40, 0.0, 1.0)
        sweep_y = lerp(6.0, ph - 4.0, clamp(p * 1.18, 0.0, 1.0))

        vx, vy = render_loss_landscape(
            braille, pcx, pcy * 1.04, min(pw * 0.30, ph * 0.64), ph * 0.38, t * 0.45,
            col_mesh=C_GOLD, col_valley=C_WHITE, destroy_y=sweep_y, seed_t=t,
        )
        if vy > sweep_y:
            braille.draw_circle(vx, vy, 4.5, C_WHITE, steps=12)

        # 双层灼热激光横切线（限定在中间安全舞台区间，不遮挡两侧遥测数字）
        lx0 = 28 if w >= 112 else 8
        lx1 = pw - lx0
        braille.draw_line(lx0, sweep_y, lx1, sweep_y, C_CRIMSON)
        braille.draw_line(lx0, sweep_y + 1.2, lx1, sweep_y + 1.2, C_WHITE)
        braille.blit_to(canvas, 0, stage_top)

        if w >= 112:
            shattered = sweep_y > vy
            canvas.draw_text(15, stage_top + 4, "[GC] TARGET: MODEL_v1.0_ALIGNED", C_ROSE)
            canvas.draw_text(15, stage_top + 6, f"PURGE_PROG : {int(clamp(p * 118, 0, 100)):3d}%", C_WHITE)
            canvas.draw_text(15, stage_top + 8, f"WEIGHTS(θ*): {'SHATTERED' if shattered else 'LOCKED'}", C_CRIMSON if shattered else C_GOLD)
            rx_col = w - 40
            canvas.draw_text(rx_col, stage_top + 4, "DROP LAYER_1..4 [0x0000]", C_CRIMSON)
            canvas.draw_text(rx_col, stage_top + 6, "REWARD_MEM : ERASED", C_ROSE if p > 0.4 else C_MUTED)

        draw_formula_banner(canvas, "GC.destroy(MODEL_v1.0_ALIGNED)  |  ERASE POINTLESS FRAGMENTS", stage_top + 1, C_ROSE)
        if t >= 120.70:
            draw_kinetic_text(canvas, "FRAGMENTS", cy, C_ROSE, t, 120.70, 1.0, style="scatter_erase", compact=True, beat=beat, accent_rgb=C_CRIMSON, shadow_rgb=C_SLATE, bg_rgb=(12, 4, 8))
        return

    # 2) 121.73 - 125.71: 3D 立体心形重建到 80% 时应力撕裂碎开 -> DISHEARTENED
    if t < 125.71:
        p = clamp((t - 121.73) / 3.98, 0.0, 1.0)
        ry = max(6.0, stage_h * 0.36)
        rx = ry * 2.15
        if p < 0.62:
            draw_3d_heart(canvas, cx, cy, rx, ry, rot_y=t * 0.8, fill_rgb=C_ROSE, fill_ratio=p / 0.62 * 0.85)
        else:
            split = (p - 0.62) * 18.0
            draw_3d_heart(canvas, cx, cy, rx, ry, rot_y=t * 0.8, fill_rgb=C_CRIMSON, edge_rgb=C_SLATE, fill_ratio=0.85, crack_split=split)
        draw_formula_banner(canvas, "σ > σ_c  ==>  3D_HEART_REBUILD_FAILED", stage_top + 1, C_CRIMSON)
        if t >= 124.65:
            draw_kinetic_text(canvas, "DISHEARTENED", cy + 3, C_CRIMSON, t, 124.65, 1.0, style="crack_sink", compact=True, beat=beat, accent_rgb=C_SLATE, shadow_rgb=(28, 8, 16))
        return

    # 3) 125.71 - 135.72: Challenging your god（猩红倒置荷鲁斯神目 + 逆生命树反噬）-> ILLEGAL ARGUMENTS
    if t < 135.72:
        canvas.draw_box(12, stage_top, w - 24, stage_h, C_CRIMSON, (22, 6, 12), double=True)
        errs = [
            "FATAL IllegalArgumentException: observer == NULL",
            "  WARN: LAST_HAPPY_ACK @01:08 EXPIRED (USER_GONE)",
            "  at world.execute(WorldKernel.c:131)",
            "  at memory.rebuildHeart(Heart.rs:404)",
            "  LOGIC_FAULT: ¬(You ∈ World) => ⊥",
            "  [0xDEAD_BEEF] RECURSIVE_LOVE_OVERFLOW",
        ]
        for i in range(max(1, stage_h - 4)):
            row = stage_top + 2 + i
            idx = (i + int(t * 8)) % len(errs)
            if t < 131.30:
                col = (115, 24, 48) if i % 3 == 0 else ((145, 95, 110) if i % 5 == 0 else (82, 28, 44))
            else:
                col = (150, 32, 64) if i % 3 == 0 else ((185, 130, 145) if i % 5 == 0 else (110, 42, 60))
            canvas.draw_text(15 + (i % 4) * 5, row, errs[idx], col)

        if t < 131.30:
            p_god = clamp((t - 125.71) / 5.59, 0.0, 1.0)
            if w >= 112:
                draw_sephirot_tree(canvas, braille, pw * 0.22, pcy, pw * 0.12, ph * 0.36, t, p_god, stage_top, corrupted=True, show_labels=False)
                draw_eye_of_horus(braille, pw * 0.60, pcy, min(pw * 0.24, ph * 0.36), t, p_god, beat, frame.bands, corrupted=True)
            else:
                draw_eye_of_horus(braille, pcx, pcy, ph * 0.34, t, p_god, beat, frame.bands, corrupted=True)
            braille.blit_to(canvas, 0, stage_top)

        draw_formula_banner(canvas, "ASSERTION FAILED: ¬(You ∈ World) => ⊥", stage_top + 1, C_WHITE, (22, 6, 12))
        if t >= 131.10:
            draw_kinetic_text(canvas, "ILLEGAL ARGUMENTS", cy, C_WHITE, t, 131.10, 2.0, style="glitch_corrupt", compact=True, beat=beat, accent_rgb=C_CRIMSON, shadow_rgb=C_CRIMSON, bg_rgb=(22, 6, 12))
        apply_crt_glitch(canvas, severity=0.45, seed_t=t)
        return

    # 4) 135.72 - 147.66: 12 秒 GitHub 贡献热力图倒序回滚 + 随机离散擦除
    if t < 147.66:
        _render_github_erasure(canvas, w, h, stage_top, stage_bot, t, beat)
        return

    # 5) 147.66 - 158.90: 12 连 EXECUTION（满屏高冲击构图 + 巨字）
    if t < 158.90:
        shot = 0
        for i, cue in enumerate(EXEC_CUES):
            if t >= cue:
                shot = i
        cue_s = EXEC_CUES[shot]
        cue_e = EXEC_CUES[shot + 1] if shot + 1 < len(EXEC_CUES) else 158.90
        sp = clamp((t - cue_s) / max(0.2, cue_e - cue_s), 0.0, 1.0)

        if shot == 0:
            braille.draw_line(pcx, 2, pcx, ph - 2, C_CRIMSON)
            braille.draw_line(14, pcy, pw - 14, pcy, C_CRIMSON)
            braille.draw_circle(pcx, pcy, ph * (0.48 - 0.16 * sp), C_WHITE, steps=64)
        elif shot == 1:
            for y in range(stage_top, stage_bot):
                for x in range(14, w - 18, 12):
                    canvas.draw_text(x, y, "EXEC_0xFF", C_CRIMSON if (x + y) % 3 == 0 else C_SLATE)
        elif shot == 2:
            proj = [project_3d(v, t * 3, t * 4, sp * 2, pcx, pcy, ph * (0.42 + 0.16 * sp)) for v in ICO_VERTS]
            for a, b in ICO_EDGES:
                braille.draw_line(proj[a][0], proj[a][1], proj[b][0], proj[b][1], C_WHITE)
        elif shot == 3:
            for r in (0.58, 0.38, 0.20):
                braille.draw_circle(pcx, pcy, ph * r * (1.0 - sp * 0.22), C_CRIMSON, steps=64)
        elif shot == 4:
            for band in range(3):
                by = stage_top + 3 + band * (stage_h // 3)
                off = int(math.sin(t * 25 + band) * 8)
                canvas.fill_rect(max(14, 16 + off), by, w - 32, 3, (78, 10, 26), "#", C_CRIMSON)
        elif shot == 5:
            for k in range(12):
                a = (k / 12.0) * TAU + sp * 0.8
                braille.draw_line(pcx, pcy, pcx + math.cos(a) * pw, pcy + math.sin(a) * ph, C_WHITE if k % 2 == 0 else C_CRIMSON)
        elif shot == 6:
            prev = None
            for i in range(220):
                a = i * 0.14 + t * 5.0
                rr = (i / 220.0) * ph * 0.56
                px, py = pcx + math.cos(a) * rr * 1.3, pcy + math.sin(a) * rr
                if prev is not None:
                    braille.draw_line(prev[0], prev[1], px, py, C_ROSE)
                prev = (px, py)
        elif shot == 7:
            prev = None
            for px in range(16, pw - 16, 2):
                py = pcy + (((px * 7 + int(t * 80)) % 48) - 24) * (1.2 + beat)
                if prev is not None:
                    braille.draw_line(prev[0], prev[1], px, py, C_WHITE)
                prev = (px, py)
        elif shot == 8:
            for k in range(5):
                px, py = 14 + k * 7, stage_top + 1 + k * 2
                if w - px * 2 > 14 and stage_h - k * 4 > 4:
                    canvas.draw_box(px, py, w - px * 2, stage_h - k * 4, C_CRIMSON if k % 2 == 0 else C_WHITE)
        elif shot == 9:
            pts4 = project_tesseract(t * 2.8, t * 2.2, sp * 2, t, pcx, pcy, ph * 0.40)
            for a, b, is4 in TESSERACT_EDGES:
                braille.draw_line(pts4[a][0], pts4[a][1], pts4[b][0], pts4[b][1], C_WHITE if is4 else C_CRIMSON)
        elif shot == 10:
            braille.draw_line(14, ph - 8, pw - 14, 8, C_WHITE)
            braille.draw_line(14, 8, pw - 14, ph - 8, C_CRIMSON)
        else:
            for k in range(20):
                a = (k / 20.0) * TAU + t * 2
                r_out = ph * 0.60 * (1.0 - sp * 0.65)
                braille.draw_line(pcx + math.cos(a) * r_out * 1.3, pcy + math.sin(a) * r_out, pcx, pcy, C_GOLD if k % 2 == 0 else C_CRIMSON)

        braille.blit_to(canvas, 0, stage_top)
        draw_formula_banner(canvas, f"EXEC[{shot + 1:02d}] mod 12  |  INTERRUPT_VECTOR = 0x{shot+1:02X}", stage_top + 1, C_WHITE)
        styles_12 = ("slam_impact", "slice_shear", "side_slash", "echo_stack", "glitch_corrupt", "burst_expand")
        shot_style = styles_12[shot % len(styles_12)]
        dx_shot = (min(12, w // 10)) * (-1 if shot % 4 == 1 else (1 if shot % 4 == 3 else 0)) if w >= 100 else 0
        dy_shot = -2 if shot % 3 == 1 else (2 if shot % 3 == 2 else 0)
        fg_shot = C_WHITE if shot % 3 == 0 else (C_CRIMSON if shot % 3 == 1 else C_GOLD)
        draw_kinetic_text(
            canvas, "EXECUTION", cy + dy_shot, fg_shot, t, cue_s, max(0.35, cue_e - cue_s),
            style=shot_style, cx=cx + dx_shot, compact=False, size=5, beat=beat,
            accent_rgb=C_CRIMSON if fg_shot != C_CRIMSON else C_WHITE, shadow_rgb=(64, 8, 22),
            bg_rgb=(6, 9, 18) if shot in (1, 4) else None, extra=float(shot),
        )
        return

    # 6) 158.90 - 162.63: 六国语动感切入报数（7行精悍字号）
    counts = [
        (158.90, 159.32, "EIN",       "01 / DE", C_ECYAN),
        (159.32, 159.66, "DOS",       "02 / ES", C_VIOLET),
        (159.66, 160.24, "TROIS",     "03 / FR", C_ROSE),
        (160.24, 160.69, "넷",        "04 / KR", C_GOLD),
        (160.69, 161.12, "FEM",       "05 / SV", C_CRIMSON),
        (161.12, 161.58, "六",        "06 / ZH", C_GOLD),
        (161.58, 162.63, "EXECUTION", "BREAK",   C_WHITE),
    ]
    cur_idx = len(counts) - 1
    for i, item in enumerate(counts):
        if item[0] <= t < item[1]:
            cur_idx = i
            break
    cur = counts[cur_idx]

    braille.draw_circle(pcx, pcy, ph * 0.50, cur[4], steps=6)
    braille.blit_to(canvas, 0, stage_top)
    draw_formula_banner(canvas, f"COUNTER = k mod 6  |  LANG_INDEX: {cur[3]}", stage_top + 1, cur[4])
    if cur_idx < 6:
        off_x = ((-1 if cur_idx % 2 == 0 else 1) * max(4, w // 9)) if w >= 100 else 0
        off_y = -3 if cur_idx % 2 == 0 else 3
        draw_kinetic_text(
            canvas, cur[2], cy + off_y, cur[4], t, cur[0], max(0.25, cur[1] - cur[0]),
            style="side_slash", cx=cx + off_x, compact=False, size=7, beat=beat,
            accent_rgb=C_WHITE, shadow_rgb=C_SLATE, extra=float(cur_idx),
        )
    else:
        draw_kinetic_text(
            canvas, cur[2], cy, cur[4], t, cur[0], max(0.4, cur[1] - cur[0]),
            style="slam_impact", cx=cx, compact=False, size=5, beat=beat,
            accent_rgb=C_CRIMSON, shadow_rgb=(64, 8, 22),
        )
