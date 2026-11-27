"""
跨平台终端控制模块（支持 macOS / Linux / Windows）：
备用屏、隐藏光标、VT100 TrueColor、UTF-8 编码、非阻塞键盘、窗口缩放与 CJK 宽字符宽度计算。
"""

import os
import shutil
import signal
import sys
import unicodedata
from functools import lru_cache

IS_WINDOWS = os.name == "nt"

if IS_WINDOWS:
    import ctypes
    import msvcrt
else:
    import select
    import termios
    import tty


@lru_cache(maxsize=4096)
def char_width(ch: str) -> int:
    """返回单个 Unicode 字符在等宽终端下的显示列宽（0/1/2）"""
    if not ch:
        return 0
    o = ord(ch)
    if o < 32 or o == 0x7F:
        return 0
    # ASCII 快速通道
    if 0x20 <= o <= 0x7E:
        return 1
    # Braille、Box-Drawing、Block Elements、常见几何标点一律为单宽 1
    if (0x2500 <= o <= 0x259F) or (0x2800 <= o <= 0x28FF) or (0x2190 <= o <= 0x21FF):
        return 1
    if ch in ("·", "×", "π", "²", "³", "°", "✦", "✓", "—"):
        # 注意部分终端把 ✦/— 当单宽或双宽，为防 CJK 宽度歧义，画布里仅使用严格确定的单宽/全角汉字
        if ch in ("—", "✦", "✓"):
            return 1 if unicodedata.east_asian_width(ch) not in ("W", "F") else 2
        return 1
    ea = unicodedata.east_asian_width(ch)
    if ea in ("W", "F"):
        return 2
    if unicodedata.category(ch) in ("Mn", "Me", "Cf"):
        return 0
    return 1


def display_width(text: str) -> int:
    """计算字符串在终端占据的真实总列数"""
    return sum(char_width(c) for c in text)


def truncate_to_width(text: str, max_cols: int) -> str:
    """按显示列宽安全截断字符串，绝不截断半个双宽汉字"""
    if max_cols <= 0:
        return ""
    out = []
    acc = 0
    for ch in text:
        w = char_width(ch)
        if acc + w > max_cols:
            break
        out.append(ch)
        acc += w
    return "".join(out)


class TerminalController:
    """管理跨平台终端原始输入模式、VT100 备用屏幕与窗口缩放事件"""

    def __init__(self):
        self.is_tty = sys.stdin.isatty() and sys.stdout.isatty()
        self.fd = sys.stdin.fileno() if not IS_WINDOWS and self.is_tty else -1
        self._old_termios = None
        self._old_win_mode = None
        self._win_stdout_handle = None
        self.resized = False
        self._entered = False

    def _write_raw(self, data: bytes):
        if not self.is_tty:
            return
        if IS_WINDOWS:
            sys.stdout.buffer.write(data)
            sys.stdout.buffer.flush()
        else:
            os.write(sys.stdout.fileno(), data)

    def _enable_windows_vt(self):
        """在 Windows 控制台启用 VT100 24-bit TrueColor 与 UTF-8 编码"""
        try:
            kernel32 = ctypes.windll.kernel32
            # 设置输入输出代码页为 UTF-8 (65001)
            kernel32.SetConsoleOutputCP(65001)
            kernel32.SetConsoleCP(65001)
            # STD_OUTPUT_HANDLE = -11
            handle = kernel32.GetStdHandle(-11)
            if handle and handle != -1:
                mode = ctypes.c_uint32()
                if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
                    self._win_stdout_handle = handle
                    self._old_win_mode = mode.value
                    # ENABLE_PROCESSED_OUTPUT (0x0001) | ENABLE_VIRTUAL_TERMINAL_PROCESSING (0x0004)
                    kernel32.SetConsoleMode(handle, mode.value | 0x0001 | 0x0004)
        except Exception:
            pass

    def _restore_windows_vt(self):
        if self._win_stdout_handle is not None and self._old_win_mode is not None:
            try:
                ctypes.windll.kernel32.SetConsoleMode(self._win_stdout_handle, self._old_win_mode)
            except Exception:
                pass
            self._win_stdout_handle = None
            self._old_win_mode = None

    def enter(self):
        if self._entered:
            return
        if self.is_tty:
            if IS_WINDOWS:
                self._enable_windows_vt()
            else:
                self._old_termios = termios.tcgetattr(self.fd)
                tty.setcbreak(self.fd)
                if hasattr(signal, "SIGWINCH"):
                    signal.signal(signal.SIGWINCH, self._on_winch)
            # 进入备用屏、隐藏光标、关闭自动换行并清屏复位
            self._write_raw(b"\x1b[?1049h\x1b[?25l\x1b[?7l\x1b[2J\x1b[H")
        self._entered = True

    def _on_winch(self, _signum, _frame):
        self.resized = True

    def leave(self):
        if not self._entered:
            return
        if self.is_tty:
            try:
                self._write_raw(b"\x1b[0m\x1b[?7h\x1b[?25h\x1b[?1049l")
            except OSError:
                pass
            if IS_WINDOWS:
                self._restore_windows_vt()
            elif self._old_termios is not None:
                try:
                    termios.tcsetattr(self.fd, termios.TCSADRAIN, self._old_termios)
                except termios.error:
                    pass
                self._old_termios = None
        self._entered = False

    def get_size(self) -> tuple[int, int]:
        sz = shutil.get_terminal_size((120, 36))
        return max(60, sz.columns), max(20, sz.lines)

    def check_resize(self, cur_w: int, cur_h: int) -> tuple[bool, int, int]:
        """跨平台窗口缩放检测：POSIX 结合 SIGWINCH，Windows 实时轮询终端尺寸"""
        if IS_WINDOWS:
            nw, nh = self.get_size()
            if (nw, nh) != (cur_w, cur_h):
                return True, nw, nh
            return False, cur_w, cur_h
        if self.resized:
            self.resized = False
            nw, nh = self.get_size()
            if (nw, nh) != (cur_w, cur_h):
                return True, nw, nh
        return False, cur_w, cur_h

    def write_frame(self, ansi_bytes: bytes):
        """输出整帧 ANSI 缓冲（含 DEC 同步更新序列以消除闪屏）"""
        if self.is_tty:
            self._write_raw(ansi_bytes)

    def poll_key(self) -> str | None:
        """跨平台非阻塞读取单次按键，解析方向键为 LEFT/RIGHT/UP/DOWN"""
        if not self.is_tty:
            return None
        if IS_WINDOWS:
            if not msvcrt.kbhit():
                return None
            ch = msvcrt.getwch()
            if ch in ("\x00", "\xe0"):
                if not msvcrt.kbhit():
                    return None
                ext = msvcrt.getwch()
                return {"K": "LEFT", "M": "RIGHT", "H": "UP", "P": "DOWN"}.get(ext)
            if ch == "\x03":
                raise KeyboardInterrupt
            if ch == "\x1b":
                return "ESC"
            return ch

        r, _, _ = select.select([self.fd], [], [], 0)
        if not r:
            return None
        data = os.read(self.fd, 16)
        if not data:
            return None
        if data in (b"\x1b[D", b"\x1bOD"):
            return "LEFT"
        if data in (b"\x1b[C", b"\x1bOC"):
            return "RIGHT"
        if data in (b"\x1b[A", b"\x1bOA"):
            return "UP"
        if data in (b"\x1b[B", b"\x1bOB"):
            return "DOWN"
        if data == b"\x1b":
            return "ESC"
        try:
            text = data.decode("utf-8", errors="ignore")
            return text[0] if text else None
        except IndexError:
            return None
