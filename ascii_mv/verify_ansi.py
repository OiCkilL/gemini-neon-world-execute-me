#!/usr/bin/env python3
"""
跨平台自动化校验脚本（兼容 macOS / Linux / Windows 及无音频 CI 环境）：
1. 校验纯内置 monotonic 静音时钟（backend="none"）的播放/暂停/跳转/完结逻辑
2. 自动探测本地音频及可用播放后端（swift / mpv / ffplay），执行静音冒烟校验
3. 全曲 0.0 - 212.0s 按 0.25s 步进扫描，确保 1698 帧零异常崩溃
4. 在 80x24、120x36、176x46 三档分辨率下校验全部 36 关键帧显示列宽对齐与渲染性能
5. 传入 --export-html <dir> 时导出 176x46 仿真审片 HTML
"""

import argparse
import html
import os
import re
import shutil
import sys
import time

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(BASE_DIR)
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from ascii_mv.core.audio import AudioClock
from ascii_mv.core.spectrum import SpectrumReader
from ascii_mv.core.terminal import display_width
from ascii_mv.player import LyricBook, render_single_frame, resolve_audio_path

KEY_MOMENTS = [
    ("00_power_on",           1.60,   "00 0:01 指数高压上电 + Hex内存点亮"),
    ("01_shield",             5.60,   "01 六角护盾 + PROTECTION"),
    ("01b_obj_create",        7.50,   "01b OBJECT CREATION 3D核心 + 参数注入"),
    ("01c_init_horizon",      13.80,  "01c INITIALIZATION 透视星海地面"),
    ("02_title_execute",      17.20,  "02 WORLD.EXECUTE(ME); 动态代码字"),
    ("02b_god_eye",           25.50,  "02b 巨幅全视数字之眼 + 棱柱走廊"),
    ("03_dimension_4d",       32.90,  "03 巨型4D超立方体 + DIMENSION"),
    ("04_circumference",      36.50,  "04 欧拉单位圆 + 圆弧 CIRCUMFERENCE"),
    ("05_tangents",           40.25,  "05 正弦导数切线 + 乘波 TANGENTS"),
    ("06_limits",             43.65,  "06 渐近极限 + 刹车 LIMITATIONS"),
    ("06b_ac_dc",             46.50,  "06b AC->DC 整流双轨示波器"),
    ("07_so_dizzy",           50.20,  "07 对数螺线 + 公转 SO DIZZY"),
    ("07b_ad_bc",             53.80,  "07b A.D<->B.C 宏大时空表盘"),
    ("07c_unite",             57.50,  "07c UNITE 利萨如双螺旋纠缠"),
    ("08_train_3d",           61.95,  "08 0:59 3D 损失曲面梯度下降训练"),
    ("09_converge_3d",        65.50,  "09 1:03 同一3D模型收敛至暖金极小值"),
    ("10_user_happy",         68.15,  "10 1:08 暖金谐振光花 + 用户愉悦回执"),
    ("11_sandbox_duo",        73.20,  "11 1:13 ME/YOU 双核心沙盒共舞"),
    ("12_eggplant_cut",       74.65,  "12 紫茄激光纵切扫描瞬间"),
    ("13_eggplant_split",     76.95,  "13 紫茄四层爆炸分解 + 动态引线 + NUTRIENTS"),
    ("14_tomato_cut",         78.15,  "14 番茄赤道横切 + 五芒激光扫描"),
    ("15_tomato_split",       80.65,  "15 番茄五瓣辐射爆裂 + 动态引线 + ANTIOXIDANTS"),
    ("15b_tabby_cat",         83.80,  "15b 虎斑猫 + 26Hz 呼噜声浪谱"),
    ("16_god_sephirot_horus", 87.85,  "16 卡巴拉生命树 + 荷鲁斯之眼具象神格"),
    ("17_fm_venus",           89.30,  "17 F 维纳斯之镜 + XX 染色体"),
    ("18_fm_mars",            90.90,  "18 M 玛尔斯之盾矛 + XY 染色体"),
    ("19_am_sunrise",         92.95,  "19 AM 破晓海面朝阳 + 黄道弧轨"),
    ("20_pm_moon",            94.70,  "20 PM 环形山盈亏弯月 + 星座星图"),
    ("21_s_crown",            96.50,  "21 S 五尖峰荆棘帝王冠 + 长鞭力场"),
    ("22_m_marionette",       98.35,  "22 M 立体木偶十字架 + 铁链囚笼"),
    ("22b_trance",            101.80, "22b TRANCE 迷离幻境"),
    ("23_icu_150",            110.35, "23 1:50 全宽三舱 ICU 监护仪 (真频谱同步)"),
    ("24_icu_tachy",          115.20, "24 1:55 断联心动过速失律告警"),
    ("25_gc_destroy",         119.90, "25 1:59 GC 激光扫落摧毁 1:03 金色模型"),
    ("26_disheartened",       125.15, "26 3D碎裂心形 + 裂解 DISHEARTENED"),
    ("27_challenge_god",      128.00, "27 质问神明：猩红倒置崩裂神目"),
    ("27b_github_full",       136.60, "27b 2:16 GitHub 贡献绿墙初现"),
    ("27c_github_erase",      141.60, "27c 2:21 GitHub 倒序+随机离散擦除"),
    ("27d_github_zero",       146.60, "27d 2:26 GitHub 历史清零归零态"),
    ("28_exec12_shot",        151.70, "28 12连 EXECUTION 动态错切切镜"),
    ("28b_count_kr_zh",       161.35, "28b 六国语报数原文：六"),
    ("29_final_self",         164.20, "29 2:44 自我意识核世界封锁 + 他者清除"),
    ("30_final_trapped",      175.50, "30 2:55 双核拉回 + 4D牢笼共囚 TRAPPED"),
    ("31_ml_attn",            179.90, "31 2:59 深网 + Loss爆炸 + Attention矩阵"),
    ("32_ml_eval",            183.70, "32 3:03 深网 + LLM 情感考问控制台"),
    ("32b_taubin_heart",      187.20, "32b 3:07 Taubin 3D 立体旋转心"),
    ("33_free_vs_trap",       192.40, "33 3:12 YOU 粒子逃逸天际 vs ME 囚禁"),
    ("34_99_discharge",       201.00, "34 3:21 99% 死锁 + 指数放电 0.01V"),
    ("35_soul_exec",          206.95, "35 3:27 终极 EXECUTION 碎裂灵魂与内存清零"),
    ("36_crt_collapse",       209.25, "36 3:29 CRT 关机水平坍缩至星芒"),
    ("36b_void_end",          210.80, "36b 3:31 虚空终幕 + 0x0001 循环余烬"),
]


def test_silent_clock():
    """校验纯内置静音时钟的播放、跳转、暂停与尾帧边界行为"""
    clock = AudioClock(duration_fallback=211.93, no_audio=True, backend="none")
    clock.start(start_sec=10.0, autoplay=True)
    assert clock.backend_name == "none"
    time.sleep(0.12)
    t1 = clock.current_time()
    assert 10.05 < t1 < 10.50, f"unexpected silent clock time: {t1}"
    clock.pause()
    t_paused = clock.current_time()
    time.sleep(0.08)
    assert abs(clock.current_time() - t_paused) < 0.01
    clock.seek(211.88)
    clock.play()
    time.sleep(0.10)
    assert clock.current_time() >= 211.90
    assert clock.ended is True
    clock.close()
    print("[PASS] 跨平台内置静音时钟 (none) 校验通过")


def test_available_audio_backends():
    """若本机存在本地音频，则对所有可用音频后端执行静音启停校验"""
    audio_path = resolve_audio_path(None)
    if not audio_path:
        print("[SKIP] 未发现本地音频文件，跳过实机音频后端校验（可放入 audio/ 目录启用）")
        return

    clock_bin = os.path.join(BASE_DIR, "bin", "audio_clock")
    candidates = []
    if sys.platform == "darwin" and os.path.isfile(clock_bin) and os.access(clock_bin, os.X_OK):
        candidates.append("swift")
    if shutil.which("mpv"):
        candidates.append("mpv")
    if shutil.which("ffplay"):
        candidates.append("ffplay")

    if not candidates:
        print("[SKIP] 本机未检测到可用音频播放器后端 (swift/mpv/ffplay)，已使用内置时钟兜底")
        return

    for be in candidates:
        clock = AudioClock(audio_path, clock_bin, no_audio=False, backend=be, volume=0.0)
        try:
            clock.start(start_sec=0.0, autoplay=True)
            assert clock.backend_name == be, f"期望后端 {be}，实际回退为 {clock.backend_name}"
            time.sleep(0.15)
            clock.seek(30.0)
            time.sleep(0.15)
            t_cur = clock.current_time()
            assert 29.5 < t_cur < 31.5, f"[{be}] seek 后时间异常: {t_cur}"
            clock.pause()
            print(f"[PASS] 音频后端 {be} 静音启停与跳转校验通过 (duration={clock.duration:.2f}s)")
        finally:
            clock.close()


def verify_full_timeline_smoke(spec: SpectrumReader, book: LyricBook):
    """按 0.25s 步进扫描 0.0 - 212.0s，捕获所有边界与早/晚期分支异常"""
    n_steps = 849
    for w, h in ((176, 46), (80, 24)):
        for i in range(n_steps):
            sec = i * 0.25
            c = render_single_frame(w, h, sec, spec, book)
            assert len(c.chars) == h, f"[{w}x{h} t={sec}] rows={len(c.chars)} != {h}"
    print(f"[PASS] 全曲 0.0-212.0s (步进 0.25s, {n_steps}x2={n_steps * 2} 帧) 零异常冒烟扫描通过")


def verify_canvas_layout(spec: SpectrumReader, book: LyricBook):
    for w, h in ((80, 24), (120, 36), (176, 46)):
        t0 = time.perf_counter()
        for _, sec, _ in KEY_MOMENTS:
            c = render_single_frame(w, h, sec, spec, book)
            ansi = c.render_ansi()
            assert len(ansi) > 0
            for y in range(h):
                line_str = "".join(ch for ch in c.chars[y] if ch != "")
                dw = display_width(line_str)
                assert dw == w, f"[{w}x{h} t={sec}] row {y} display_width={dw} != {w}"
        avg_ms = (time.perf_counter() - t0) * 1000.0 / len(KEY_MOMENTS)
        print(f"[PASS] {w}x{h} 全部 {len(KEY_MOMENTS)} 关键帧对齐 & ANSI 校验通过 (平均 {avg_ms:.2f} ms/帧)")
        assert avg_ms < 25.0, f"Render too slow at {w}x{h}: {avg_ms:.2f}ms"


def canvas_to_html_pre(canvas) -> str:
    lines = []
    for y in range(canvas.h):
        spans = []
        cur_style = None
        buf = []
        for x in range(canvas.w):
            ch = canvas.chars[y][x]
            if ch == "":
                continue
            fg = canvas.fg[y][x]
            bg = canvas.bg[y][x]
            style = f"color:rgb({fg[0]},{fg[1]},{fg[2]});background:rgb({bg[0]},{bg[1]},{bg[2]})"
            if style != cur_style:
                if buf:
                    spans.append(f'<span style="{cur_style}">{html.escape("".join(buf))}</span>')
                    buf.clear()
                cur_style = style
            buf.append(ch)
        if buf:
            spans.append(f'<span style="{cur_style}">{html.escape("".join(buf))}</span>')
        lines.append("".join(spans))
    return "\n".join(lines)


def export_preview_html(spec: SpectrumReader, book: LyricBook, out_dir: str):
    os.makedirs(out_dir, exist_ok=True)
    cards = []
    for slug, sec, title in KEY_MOMENTS:
        c = render_single_frame(176, 46, sec, spec, book)
        pre_html = canvas_to_html_pre(c)
        cards.append(
            f'<section class="term-card" id="{slug}">'
            f'<h2>{html.escape(title)} (t = {sec:.2f}s | 176x46)</h2>'
            f'<pre class="term-pre">{pre_html}</pre>'
            f'</section>'
        )

    doc = f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>world.execute(me); 176x46 大屏满画幅终端仿真审片</title>
<style>
  body {{ margin: 0; padding: 16px; background: #05070d; color: #e2e8f0; font-family: system-ui, sans-serif; }}
  .term-card {{ margin: 0 auto 28px; width: fit-content; }}
  .term-card h2 {{ margin: 0 0 6px; font-size: 14px; color: #38bdf8; font-family: ui-monospace, monospace; }}
  pre.term-pre {{
    margin: 0; padding: 10px 12px; border-radius: 10px;
    border: 1px solid #1e293b; background: #060912;
    font-family: 'Menlo', 'Monaco', 'SF Mono', 'PingFang SC', monospace;
    font-size: 10.5px; line-height: 1.15; letter-spacing: 0;
  }}
</style>
</head>
<body>
{''.join(cards)}
</body>
</html>"""
    out_path = os.path.join(out_dir, "preview.html")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(doc)
    print(f"[PASS] 176x46 大屏终端仿真审片 HTML 已导出: {out_path}")


def verify_english_stage_and_lyrics_toggle(spec: SpectrumReader, book: LyricBook):
    """校验主画面与状态/控制栏零中文字符，且双语歌词支持默认显示与一键隐藏"""
    cjk_re = re.compile(r"[\u4e00-\u9fff]")
    w, h = 176, 46
    for slug, sec, _ in KEY_MOMENTS:
        c = render_single_frame(w, h, sec, spec, book, show_lyrics=True)
        for y in range(h):
            if y in (h - 4, h - 3):
                continue
            row_txt = "".join(ch for ch in c.chars[y] if ch != "")
            assert not cjk_re.search(row_txt), f"[{slug} row {y}] 主画面/UI 存在残留中文: {row_txt!r}"

    # 校验关键词句（如 t=3.20s PROTECTION）与常规句（t=68.15s）底部均稳定显示中英双语且支持隐藏
    for tw, th in ((176, 46), (80, 24)):
        c_kw = render_single_frame(tw, th, 3.20, spec, book, show_lyrics=True)
        kw_en = "".join(ch for ch in c_kw.chars[th - 4] if ch != "")
        kw_zh = "".join(ch for ch in c_kw.chars[th - 3] if ch != "")
        assert "PROTECTION" in kw_en, f"关键词句底部缺少英文: {kw_en!r}"
        assert "绝缘防护" in kw_zh, f"关键词句底部缺少中文: {kw_zh!r}"

        c_on = render_single_frame(tw, th, 68.15, spec, book, show_lyrics=True)
        en_row = "".join(ch for ch in c_on.chars[th - 4] if ch != "")
        zh_row = "".join(ch for ch in c_on.chars[th - 3] if ch != "")
        assert "happy" in en_row.lower(), f"默认开启歌词未渲染英文: {en_row!r}"
        assert cjk_re.search(zh_row), f"默认开启歌词未渲染中文: {zh_row!r}"

        c_off = render_single_frame(tw, th, 68.15, spec, book, show_lyrics=False)
        for ry in (th - 4, th - 3):
            off_row = "".join(ch for ch in c_off.chars[ry] if ch != "")
            assert off_row.strip() == "", f"隐藏歌词时 row {ry} 未清空: {off_row!r}"
            assert display_width(off_row) == tw

        # 校验六国语报数原文像素渲染（160.45s 韩语 넷, 161.35s 中文 六）
        for cnt_t in (160.45, 161.35):
            c_cnt = render_single_frame(tw, th, cnt_t, spec, book, show_lyrics=True)
            stage_text = "\n".join("".join(ch for ch in c_cnt.chars[y] if ch != "") for y in range(2, th - 5))
            assert "█" in stage_text, f"[{tw}x{th} t={cnt_t}] 六国语像素字未渲染"
            for y in range(th):
                line_str = "".join(ch for ch in c_cnt.chars[y] if ch != "")
                assert display_width(line_str) == tw
    print("[PASS] 主画面零中文 + 关键词句双语完整 + 六国语原文 (넷/六) + 歌词开关校验通过")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="world.execute(me); 跨平台 ASCII MV 自动化校验脚本")
    parser.add_argument("--export-html", default="", help="可选：导出 176x46 HTML 审片页面的目标目录")
    args = parser.parse_args()

    spec = SpectrumReader(os.path.join(BASE_DIR, "data", "spectrum.bin"))
    book = LyricBook(os.path.join(BASE_DIR, "data", "lyrics.json"))
    test_silent_clock()
    test_available_audio_backends()
    verify_full_timeline_smoke(spec, book)
    verify_canvas_layout(spec, book)
    verify_english_stage_and_lyrics_toggle(spec, book)
    if args.export_html:
        export_preview_html(spec, book, args.export_html)
