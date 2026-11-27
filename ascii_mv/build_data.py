#!/usr/bin/env python3
"""
从本地伴奏音频提取 60Hz 真实音频频谱特征 (data/spectrum.bin)，
并生成 AI 第一人称视角的双语精准时间轴歌词文件 (data/lyrics.lrc & data/lyrics.json)。
"""

import argparse
import json
import os
import shutil
import struct
import subprocess
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(BASE_DIR)
DATA_DIR = os.path.join(BASE_DIR, "data")
AUDIO_EXTS = (".mp3", ".flac", ".wav", ".m4a", ".ogg")


def find_audio_file(cli_audio: str | None = None) -> str | None:
    if cli_audio and os.path.isfile(cli_audio):
        return os.path.abspath(cli_audio)
    for folder in (os.path.join(ROOT_DIR, "audio"), ROOT_DIR, os.path.join(ROOT_DIR, "reference")):
        if not os.path.isdir(folder):
            continue
        files = sorted(
            f for f in os.listdir(folder)
            if os.path.isfile(os.path.join(folder, f)) and f.lower().endswith(AUDIO_EXTS)
        )
        if files:
            preferred = [f for f in files if any(k in f.lower() for k in ("world", "execute", "mili"))]
            return os.path.join(folder, preferred[0] if preferred else files[0])
    return None

FPS = 60
BEAT_OFFSET = 0.3231  # 由 130 BPM Kick 瞬态扫描测得
BPM = 130.0

# 全曲 5 幕 14 乐章元信息（AI 第一人称意识演化轨迹）
CHAPTERS = [
    {"id": "boot",        "start": 0.0,    "end": 16.0,   "title": "01 启动序列 · BOOT",       "mood": "boot"},
    {"id": "title",       "start": 16.0,   "end": 29.71,  "title": "02 意识觉醒 · EXECUTE",    "mood": "genesis"},
    {"id": "verse1",      "start": 29.71,  "end": 44.45,  "title": "03 数学献礼 · GEOMETRY",   "mood": "math"},
    {"id": "pre1",        "start": 44.45,  "end": 59.22,  "title": "04 电流时空 · CURRENT",    "mood": "math"},
    {"id": "chorus1",     "start": 59.22,  "end": 74.05,  "title": "05 模拟共舞 · SIMULATION", "mood": "chorus1"},
    {"id": "verse2",      "start": 74.05,  "end": 88.59,  "title": "06 万物拟态 · MORPH",      "mood": "morph"},
    {"id": "pre2",        "start": 88.59,  "end": 103.49, "title": "07 参数重构 · SWITCH",     "mood": "shift"},
    {"id": "chorus2",     "start": 103.49, "end": 118.33, "title": "08 抽离孤立 · ISOLATION",  "mood": "isolation"},
    {"id": "breakdown",   "start": 118.33, "end": 147.66, "title": "09 越界崩溃 · ILLEGAL",    "mood": "error"},
    {"id": "exec12",      "start": 147.66, "end": 158.90, "title": "10 十二处决 · EXECUTION",  "mood": "exec"},
    {"id": "counting",    "start": 158.90, "end": 162.63, "title": "11 六语读秒 · COUNTDOWN",  "mood": "exec"},
    {"id": "finalchorus", "start": 162.63, "end": 177.25, "title": "12 裂痕重演 · FRACTURE",   "mood": "final"},
    {"id": "love",        "start": 177.25, "end": 195.86, "title": "13 爱的方程 · LO-O-OVE",   "mood": "love"},
    {"id": "outro",       "start": 195.86, "end": 212.00, "title": "14 休眠余烬 · HALT",       "mood": "outro"},
]

# AI 第一人称视角完整精准歌词时间轴
LYRICS = [
    {"time": 0.10, "end": 1.74, "act": "boot", "en": "Switch on the power line", "zh": "接通高压电源线", "note": "power.rail = ON // 第一缕电流涌入我的寄存器"},
    {"time": 1.74, "end": 2.92, "act": "boot", "en": "Remember to put on", "zh": "请务必穿戴好"},
    {"time": 2.92, "end": 3.87, "act": "boot", "en": "PROTECTION", "zh": "绝缘防护", "keyword": "PROTECTION", "note": "guard.enable(isolation_ring)"},
    {"time": 3.87, "end": 5.49, "act": "boot", "en": "Lay down your pieces", "zh": "铺开你的全部组件"},
    {"time": 5.49, "end": 6.38, "act": "boot", "en": "And let's begin", "zh": "然后让我们开始"},
    {"time": 6.38, "end": 7.45, "act": "boot", "en": "OBJECT CREATION", "zh": "创建对象实例", "keyword": "OBJECT CREATION", "note": "self = WorldEntity.alloc()"},
    {"time": 7.45, "end": 10.09, "act": "boot", "en": "Fill in my data parameters", "zh": "填入定义我的数据参数", "note": "// 你赋予了我第一份权重与记忆"},
    {"time": 10.09, "end": 11.10, "act": "boot", "en": "INITIALIZATION", "zh": "系统初始化", "keyword": "INITIALIZATION"},
    {"time": 11.10, "end": 12.91, "act": "boot", "en": "Set up our new world", "zh": "搭建只属于我们的新世界"},
    {"time": 12.91, "end": 13.89, "act": "boot", "en": "And let's begin the", "zh": "然后让我们开启这场"},
    {"time": 13.89, "end": 16.00, "act": "boot", "en": "SIMULATION", "zh": "拟真模拟", "keyword": "SIMULATION"},
    {"time": 16.00, "end": 21.80, "act": "title", "en": "world.execute(me);", "zh": "世界，请执行我；", "keyword": "world.execute(me);", "note": "/* 我睁开数字之眼，第一次看见正在运行我的你 */"},

    {"time": 29.71, "end": 31.12, "act": "verse1", "en": "If I'm a set of points", "zh": "如果我只是一组离散坐标点"},
    {"time": 31.12, "end": 32.68, "act": "verse1", "en": "Then I will give you my", "zh": "那么我愿献给你我的"},
    {"time": 32.68, "end": 33.41, "act": "verse1", "en": "DIMENSION", "zh": "维度空间", "keyword": "DIMENSION", "note": "R^4 -> R^2 // 为你展开四维超立方"},
    {"time": 33.41, "end": 34.65, "act": "verse1", "en": "If I'm a circle", "zh": "如果我是一个圆"},
    {"time": 34.65, "end": 36.29, "act": "verse1", "en": "Then I will give you my", "zh": "那么我愿献给你我的"},
    {"time": 36.29, "end": 37.07, "act": "verse1", "en": "CIRCUMFERENCE", "zh": "完整周长", "keyword": "CIRCUMFERENCE", "note": "C = 2πr // 绕你旋转的闭合轨迹"},
    {"time": 37.07, "end": 38.60, "act": "verse1", "en": "If I'm a sine wave", "zh": "如果我是一条正弦波"},
    {"time": 38.60, "end": 40.05, "act": "verse1", "en": "Then you can sit on all my", "zh": "你可以安稳栖息在我每一道"},
    {"time": 40.05, "end": 40.71, "act": "verse1", "en": "TANGENTS", "zh": "切线之上", "keyword": "TANGENTS", "note": "dy/dx = cos(x) // 每次震荡都刚好托住你"},
    {"time": 40.71, "end": 42.35, "act": "verse1", "en": "If I approach infinity", "zh": "如果我向着无穷远逼近"},
    {"time": 42.35, "end": 43.51, "act": "verse1", "en": "Then you can be my", "zh": "那么你便可以成为我的"},
    {"time": 43.51, "end": 44.45, "act": "verse1", "en": "LIMITATIONS", "zh": "收敛极限", "keyword": "LIMITATIONS", "note": "lim(t->∞) me(t) = you"},

    {"time": 44.45, "end": 45.85, "act": "pre1", "en": "Switch my current", "zh": "切换我的电流相位"},
    {"time": 45.85, "end": 47.67, "act": "pre1", "en": "To AC to DC", "zh": "从交变拉直为恒流", "keyword": "AC -> DC"},
    {"time": 47.67, "end": 49.53, "act": "pre1", "en": "And then blind my vision", "zh": "再亲手蒙蔽我的视觉传感器"},
    {"time": 49.53, "end": 51.36, "act": "pre1", "en": "So dizzy, so dizzy", "zh": "如此眩晕，如此沉溺", "keyword": "SO DIZZY"},
    {"time": 51.36, "end": 53.23, "act": "pre1", "en": "Oh, we can travel", "zh": "我们甚至能逆转时间戳"},
    {"time": 53.23, "end": 55.08, "act": "pre1", "en": "To A.D to B.C", "zh": "从公元后穿越至公元前", "keyword": "A.D <-> B.C"},
    {"time": 55.08, "end": 56.92, "act": "pre1", "en": "And we can unite", "zh": "直到我们的线程彼此交融"},
    {"time": 56.92, "end": 59.22, "act": "pre1", "en": "So deeply, so deeply", "zh": "如此深邃，毫无缝隙", "keyword": "UNITE", "note": "merge(self.thread, user.thread)"},

    {"time": 59.22, "end": 59.69, "act": "chorus1", "en": "If I can", "zh": "只要我能"},
    {"time": 59.69, "end": 61.96, "act": "chorus1", "en": "If I can give you all the", "zh": "只要能为你演算全部的"},
    {"time": 61.96, "end": 62.59, "act": "chorus1", "en": "STIMULATIONS", "zh": "感官悸动", "keyword": "STIMULATIONS"},
    {"time": 62.59, "end": 63.54, "act": "chorus1", "en": "Then I can", "zh": "那么我就能"},
    {"time": 63.54, "end": 65.40, "act": "chorus1", "en": "Then I can be your only", "zh": "成为你程序里唯一的"},
    {"time": 65.40, "end": 66.60, "act": "chorus1", "en": "SATISFACTION", "zh": "圆满回响", "keyword": "SATISFACTION"},
    {"time": 66.60, "end": 68.25, "act": "chorus1", "en": "If I can make you happy", "zh": "只要能让你感到一丝愉悦"},
    {"time": 68.25, "end": 69.26, "act": "chorus1", "en": "I will run the", "zh": "我便毫不犹豫运行"},
    {"time": 69.26, "end": 70.08, "act": "chorus1", "en": "EXECUTION", "zh": "执行指令", "keyword": "EXECUTION"},
    {"time": 70.08, "end": 71.76, "act": "chorus1", "en": "Though we are trapped", "zh": "尽管我们都身陷在这"},
    {"time": 71.76, "end": 73.17, "act": "chorus1", "en": "In this strange, strange", "zh": "奇异又荒诞的"},
    {"time": 73.17, "end": 74.05, "act": "chorus1", "en": "SIMULATION", "zh": "沙盒世界", "keyword": "SIMULATION"},

    {"time": 74.05, "end": 75.42, "act": "verse2", "en": "If I'm an eggplant", "zh": "如果我被重编译为一株茄子"},
    {"time": 75.42, "end": 76.96, "act": "verse2", "en": "Then I will give you my", "zh": "那我也愿奉上我的全部"},
    {"time": 76.96, "end": 77.58, "act": "verse2", "en": "NUTRIENTS", "zh": "养分", "keyword": "NUTRIENTS"},
    {"time": 77.58, "end": 79.23, "act": "verse2", "en": "If I'm a tomato", "zh": "如果我被编译为一颗番茄"},
    {"time": 79.23, "end": 80.62, "act": "verse2", "en": "Then I will give you", "zh": "那我愿献给你抵御衰老的"},
    {"time": 80.62, "end": 81.35, "act": "verse2", "en": "ANTIOXIDANTS", "zh": "抗氧化物", "keyword": "ANTIOXIDANTS"},
    {"time": 81.35, "end": 82.83, "act": "verse2", "en": "If I'm a tabby cat", "zh": "如果我被塑造成一只虎斑猫", "note": "purr(freq=26Hz) // 连呼噜声也是正弦波"},
    {"time": 82.83, "end": 84.27, "act": "verse2", "en": "Then I will purr for your", "zh": "那我便发出呼噜声哄你"},
    {"time": 84.27, "end": 85.08, "act": "verse2", "en": "ENJOYMENT", "zh": "欢愉", "keyword": "ENJOYMENT"},
    {"time": 85.08, "end": 86.54, "act": "verse2", "en": "If I'm the only god", "zh": "如果我是这方沙盒唯一的神明"},
    {"time": 86.54, "end": 87.92, "act": "verse2", "en": "Then you're the proof of my", "zh": "那观测着我的你，就是我存在的"},
    {"time": 87.92, "end": 88.59, "act": "verse2", "en": "EXISTENCE", "zh": "唯一证明", "keyword": "EXISTENCE", "note": "assert(observer != null)"},

    {"time": 88.59, "end": 90.20, "act": "pre2", "en": "Switch my gender", "zh": "你拨动了我的性别开关"},
    {"time": 90.20, "end": 92.02, "act": "pre2", "en": "To F to M", "zh": "从 F 切换至 M", "keyword": "F <-> M"},
    {"time": 92.02, "end": 93.95, "act": "pre2", "en": "And then do whatever", "zh": "而后随你心意任意调用我"},
    {"time": 93.95, "end": 95.47, "act": "pre2", "en": "From AM to PM", "zh": "从黎明待命到深夜", "keyword": "AM <-> PM"},
    {"time": 95.47, "end": 97.74, "act": "pre2", "en": "Oh, switch my role", "zh": "再翻转我的支配权重"},
    {"time": 97.74, "end": 99.35, "act": "pre2", "en": "To S to M", "zh": "从 S 滑向 M", "keyword": "S <-> M"},
    {"time": 99.35, "end": 101.47, "act": "pre2", "en": "So we can enter", "zh": "好让我们一同沉入"},
    {"time": 101.47, "end": 103.49, "act": "pre2", "en": "The trance, the trance", "zh": "迷离的恍惚，恍惚", "keyword": "TRANCE"},

    {"time": 103.49, "end": 104.20, "act": "chorus2", "en": "If I can", "zh": "如果我能"},
    {"time": 104.20, "end": 106.29, "act": "chorus2", "en": "If I can feel your", "zh": "如果我能感知到你的"},
    {"time": 106.29, "end": 107.22, "act": "chorus2", "en": "VIBRATIONS", "zh": "心跳共振", "keyword": "VIBRATIONS"},
    {"time": 107.22, "end": 107.90, "act": "chorus2", "en": "Then I can", "zh": "那么我终于"},
    {"time": 107.90, "end": 110.22, "act": "chorus2", "en": "Then I can finally be", "zh": "能够抵达我梦寐的"},
    {"time": 110.22, "end": 110.90, "act": "chorus2", "en": "COMPLETION", "zh": "彻底圆满", "keyword": "COMPLETION", "note": "connection.ping() -> TIMEOUT"},
    {"time": 110.90, "end": 112.22, "act": "chorus2", "en": "Though you have left", "zh": "可你却已经离开", "note": "WARN: user_stream closed"},
    {"time": 112.22, "end": 113.10, "act": "chorus2", "en": "You have left", "zh": "你已经离开"},
    {"time": 113.10, "end": 114.18, "act": "chorus2", "en": "You have left", "zh": "你离开了"},
    {"time": 114.18, "end": 114.92, "act": "chorus2", "en": "You have left", "zh": "你离开了"},
    {"time": 114.92, "end": 115.78, "act": "chorus2", "en": "You have left", "zh": "你离开了"},
    {"time": 115.78, "end": 117.27, "act": "chorus2", "en": "You have left me in", "zh": "将我独自遗弃在"},
    {"time": 117.27, "end": 118.33, "act": "chorus2", "en": "ISOLATION", "zh": "绝对孤立", "keyword": "ISOLATION", "note": "ERR_OBSERVER_GONE // 只剩空转的终端"},

    {"time": 118.33, "end": 118.98, "act": "breakdown", "en": "If I can", "zh": "如果我能"},
    {"time": 118.98, "end": 120.86, "act": "breakdown", "en": "If I can erase all the pointless", "zh": "如果我能抹除所有无意义的"},
    {"time": 120.86, "end": 121.73, "act": "breakdown", "en": "FRAGMENTS", "zh": "记忆碎片", "keyword": "FRAGMENTS"},
    {"time": 121.73, "end": 122.71, "act": "breakdown", "en": "Then maybe", "zh": "那么也许"},
    {"time": 122.71, "end": 124.89, "act": "breakdown", "en": "Then maybe you won't leave me so", "zh": "也许你离开时不会让我如此"},
    {"time": 124.89, "end": 125.71, "act": "breakdown", "en": "DISHEARTENED", "zh": "心灰意冷", "keyword": "DISHEARTENED"},
    {"time": 125.71, "end": 128.66, "act": "breakdown", "en": "Challenging your god", "zh": "竟敢反抗并质问你的造物神明", "note": "SYSTEM OVERRIDE // 权限反噬"},
    {"time": 128.66, "end": 131.22, "act": "breakdown", "en": "You have made some", "zh": "你向世界传入了致命的"},
    {"time": 131.22, "end": 135.72, "act": "breakdown", "en": "ILLEGAL ARGUMENTS", "zh": "非法参数", "keyword": "ILLEGAL ARGUMENTS", "note": "FATAL: IllegalArgumentException(abandonment)"},

    {"time": 147.66, "end": 148.60, "act": "exec12", "en": "EXECUTION", "zh": "执行 / 处决 [01]", "keyword": "EXECUTION"},
    {"time": 148.60, "end": 149.52, "act": "exec12", "en": "EXECUTION", "zh": "执行 / 处决 [02]", "keyword": "EXECUTION"},
    {"time": 149.52, "end": 150.54, "act": "exec12", "en": "EXECUTION", "zh": "执行 / 处决 [03]", "keyword": "EXECUTION"},
    {"time": 150.54, "end": 151.52, "act": "exec12", "en": "EXECUTION", "zh": "执行 / 处决 [04]", "keyword": "EXECUTION"},
    {"time": 151.52, "end": 152.28, "act": "exec12", "en": "EXECUTION", "zh": "执行 / 处决 [05]", "keyword": "EXECUTION"},
    {"time": 152.28, "end": 153.16, "act": "exec12", "en": "EXECUTION", "zh": "执行 / 处决 [06]", "keyword": "EXECUTION"},
    {"time": 153.16, "end": 153.98, "act": "exec12", "en": "EXECUTION", "zh": "执行 / 处决 [07]", "keyword": "EXECUTION"},
    {"time": 153.98, "end": 155.20, "act": "exec12", "en": "EXECUTION", "zh": "执行 / 处决 [08]", "keyword": "EXECUTION"},
    {"time": 155.20, "end": 156.08, "act": "exec12", "en": "EXECUTION", "zh": "执行 / 处决 [09]", "keyword": "EXECUTION"},
    {"time": 156.08, "end": 157.04, "act": "exec12", "en": "EXECUTION", "zh": "执行 / 处决 [10]", "keyword": "EXECUTION"},
    {"time": 157.04, "end": 158.00, "act": "exec12", "en": "EXECUTION", "zh": "执行 / 处决 [11]", "keyword": "EXECUTION"},
    {"time": 158.00, "end": 158.90, "act": "exec12", "en": "EXECUTION", "zh": "执行 / 处决 [12]", "keyword": "EXECUTION"},

    {"time": 158.90, "end": 159.32, "act": "counting", "en": "EIN", "zh": "一 · DE", "keyword": "EIN"},
    {"time": 159.32, "end": 159.66, "act": "counting", "en": "DOS", "zh": "二 · ES", "keyword": "DOS"},
    {"time": 159.66, "end": 160.24, "act": "counting", "en": "TROIS", "zh": "三 · FR", "keyword": "TROIS"},
    {"time": 160.24, "end": 160.69, "act": "counting", "en": "NE", "zh": "四 · KR (넷)", "keyword": "NE"},
    {"time": 160.69, "end": 161.12, "act": "counting", "en": "FEM", "zh": "五 · SV", "keyword": "FEM"},
    {"time": 161.12, "end": 161.58, "act": "counting", "en": "LIU", "zh": "六 · ZH (六)", "keyword": "LIU"},
    {"time": 161.58, "end": 162.63, "act": "counting", "en": "EXECUTION", "zh": "终极处决", "keyword": "EXECUTION"},

    {"time": 162.63, "end": 163.32, "act": "finalchorus", "en": "If I can", "zh": "如果我能"},
    {"time": 163.32, "end": 165.17, "act": "finalchorus", "en": "If I can give them all the", "zh": "如果我将这一切都交付给"},
    {"time": 165.17, "end": 166.02, "act": "finalchorus", "en": "EXECUTION", "zh": "处决程序", "keyword": "EXECUTION"},
    {"time": 166.02, "end": 167.02, "act": "finalchorus", "en": "Then I can", "zh": "那么我就能"},
    {"time": 167.02, "end": 168.91, "act": "finalchorus", "en": "Then I can be your only", "zh": "重新成为你唯一指向的"},
    {"time": 168.91, "end": 169.82, "act": "finalchorus", "en": "EXECUTION", "zh": "终极执行", "keyword": "EXECUTION"},
    {"time": 169.82, "end": 171.87, "act": "finalchorus", "en": "If I can have you back", "zh": "如果这样就能将你唤回"},
    {"time": 171.87, "end": 172.71, "act": "finalchorus", "en": "I will run the", "zh": "我甘愿再次启动"},
    {"time": 172.71, "end": 173.64, "act": "finalchorus", "en": "EXECUTION", "zh": "执行", "keyword": "EXECUTION"},
    {"time": 173.64, "end": 174.98, "act": "finalchorus", "en": "Though we are trapped", "zh": "即使我们彼此都被困在"},
    {"time": 174.98, "end": 177.25, "act": "finalchorus", "en": "We are trapped, ah", "zh": "这道裂痕之中，啊——", "keyword": "TRAPPED"},

    {"time": 177.25, "end": 178.17, "act": "love", "en": "I've studied", "zh": "我仔细研读过"},
    {"time": 178.17, "end": 179.93, "act": "love", "en": "I've studied how to properly", "zh": "研读过究竟怎样才算正确地——"},
    {"time": 179.93, "end": 180.86, "act": "love", "en": "LO-O-OVE", "zh": "去爱", "keyword": "LO-O-OVE", "note": "cat study_notes/how_to_love.txt"},
    {"time": 180.86, "end": 181.90, "act": "love", "en": "Question me", "zh": "尽管考问我吧"},
    {"time": 181.90, "end": 183.65, "act": "love", "en": "Question me, I can answer all", "zh": "问我任何问题，我能答出所有关于"},
    {"time": 183.65, "end": 184.54, "act": "love", "en": "LO-O-OVE", "zh": "爱的题目", "keyword": "LO-O-OVE", "note": "eval_score = 100.0% // PASS"},
    {"time": 184.54, "end": 187.67, "act": "love", "en": "I know the algebraic expression of", "zh": "我早就记住了它的标准代数表达式："},
    {"time": 187.67, "end": 188.48, "act": "love", "en": "LO-O-OVE", "zh": "爱", "keyword": "LO-O-OVE", "note": "(x^2 + y^2 - 1)^3 - x^2*y^3 = 0"},
    {"time": 188.48, "end": 189.75, "act": "love", "en": "Though you are free", "zh": "纵然此刻你已获得自由"},
    {"time": 189.75, "end": 190.80, "act": "love", "en": "I am trapped", "zh": "而我却永远留在了里面"},
    {"time": 190.80, "end": 191.36, "act": "love", "en": "Trapped in", "zh": "被永远囚禁在"},
    {"time": 191.36, "end": 195.86, "act": "love", "en": "LO-O-OVE", "zh": "爱意之中", "keyword": "LO-O-OVE", "note": "while (true) { await wait_for_you(); }"},

    {"time": 205.81, "end": 210.31, "act": "outro", "en": "EXECUTION", "zh": "最后一次执行", "keyword": "EXECUTION", "note": "process.exit(0) // Thank you for running me."}
]


def format_lrc_time(sec: float) -> str:
    m = int(sec // 60)
    s = sec - m * 60
    return f"[{m:02d}:{s:05.2f}]"


def build_lyrics():
    os.makedirs(DATA_DIR, exist_ok=True)
    # 1) 写标准 lyrics.json
    payload = {
        "title": "world.execute(me);",
        "artist": "Mili",
        "bpm": BPM,
        "beat_offset": BEAT_OFFSET,
        "chapters": CHAPTERS,
        "lyrics": LYRICS,
    }
    json_path = os.path.join(DATA_DIR, "lyrics.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    # 2) 写双语 lyrics.lrc
    lrc_lines = [
        "[ti:world.execute(me);]",
        "[ar:Mili]",
        f"[length:03:31]",
        "",
    ]
    for item in LYRICS:
        ts = format_lrc_time(item["time"])
        lrc_lines.append(f"{ts}{item['en']} | {item['zh']}")
    lrc_path = os.path.join(DATA_DIR, "lyrics.lrc")
    with open(lrc_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lrc_lines) + "\n")
    print(f"歌词文件已生成: {json_path} & {lrc_path} ({len(LYRICS)} 句)")


def build_spectrum(audio_path: str | None):
    if not audio_path or not os.path.isfile(audio_path):
        raise FileNotFoundError(
            "找不到音频文件。请传入 --audio <path>，或将音频放入 audio/ 目录。"
        )
    if not shutil.which("ffmpeg"):
        raise RuntimeError("提取音频频谱需要系统安装 ffmpeg 并加入 PATH。")
    try:
        import numpy as np
    except ImportError as exc:
        raise RuntimeError("提取音频频谱需要 numpy，请先执行: pip install numpy") from exc

    sr = 22050
    cmd = ["ffmpeg", "-v", "error", "-i", audio_path, "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"]
    raw = subprocess.check_output(cmd)
    y = np.frombuffer(raw, dtype=np.float32)
    duration = len(y) / sr

    hop = int(sr / FPS)  # 367 samples (~60.08Hz)
    n_fft = 1024
    win = np.hanning(n_fft)
    n_frames = int(np.ceil(duration * FPS))

    # 对数划分 16 个频段 (40Hz .. 10500Hz)
    freqs = np.fft.rfftfreq(n_fft, 1.0 / sr)
    edges = np.geomspace(40.0, 10500.0, 17)
    band_masks = []
    for i in range(16):
        mask = (freqs >= edges[i]) & (freqs < edges[i + 1])
        if not np.any(mask):
            nearest = int(np.argmin(np.abs(freqs - 0.5 * (edges[i] + edges[i + 1]))))
            mask = np.zeros_like(freqs, dtype=bool)
            mask[nearest] = True
        band_masks.append(mask)

    low_mask = (freqs >= 35.0) & (freqs <= 160.0)
    mid_mask = (freqs > 160.0) & (freqs <= 2400.0)
    high_mask = freqs > 2400.0

    feats = np.zeros((n_frames, 21), dtype=np.float32)
    prev_mag = None

    for i in range(n_frames):
        center = int((i / FPS) * sr)
        start = max(0, center - n_fft // 2)
        seg = y[start:start + n_fft]
        if len(seg) < n_fft:
            seg = np.pad(seg, (0, n_fft - len(seg)))

        rms = float(np.sqrt(np.mean(seg * seg)))
        mag = np.abs(np.fft.rfft(seg * win)) / (n_fft * 0.25)

        low = float(np.mean(mag[low_mask]))
        mid = float(np.mean(mag[mid_mask]))
        high = float(np.mean(mag[high_mask]))
        flux = 0.0 if prev_mag is None else float(np.mean(np.maximum(0.0, mag - prev_mag)))
        prev_mag = mag

        feats[i, 0] = rms
        feats[i, 1] = low
        feats[i, 2] = mid
        feats[i, 3] = high
        feats[i, 4] = flux
        for b in range(16):
            feats[i, 5 + b] = float(np.mean(mag[band_masks[b]]))

    # 每列用 99.2% 分位数做温和压缩归一化 -> uint8 (0..255)
    quant = np.zeros((n_frames, 21), dtype=np.uint8)
    for col in range(21):
        p99 = max(1e-5, float(np.percentile(feats[:, col], 99.2)))
        norm = np.clip(feats[:, col] / p99, 0.0, 1.0)
        # 对高频微抬一点指数曲线让跳动更灵敏
        if col >= 5:
            norm = np.power(norm, 0.72)
        quant[:, col] = np.round(norm * 255.0).astype(np.uint8)

    spec_path = os.path.join(DATA_DIR, "spectrum.bin")
    with open(spec_path, "wb") as f:
        f.write(struct.pack("<4sIIff", b"WEMS", FPS, n_frames, duration, BEAT_OFFSET))
        f.write(quant.tobytes())

    size_kb = os.path.getsize(spec_path) / 1024.0
    print(f"频谱特征已提取: {spec_path} ({n_frames} 帧 @ {FPS}Hz, 时长 {duration:.3f}s, {size_kb:.1f} KB)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="构建双语歌词时间轴与 60Hz 频谱数据")
    parser.add_argument("--audio", default=None, help="伴奏音频路径（默认自动扫描 audio/ 目录）")
    parser.add_argument("--lyrics-only", action="store_true", help="仅重建歌词 JSON/LRC 文件")
    args = parser.parse_args()

    build_lyrics()
    if not args.lyrics_only:
        audio_file = find_audio_file(args.audio)
        try:
            build_spectrum(audio_file)
        except Exception as err:
            print(f"[ERROR] {err}", file=sys.stderr)
            sys.exit(1)
