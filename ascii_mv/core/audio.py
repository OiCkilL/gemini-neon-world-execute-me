"""
跨平台多后端音频时钟控制器（支持 macOS / Linux / Windows）：
- 探测优先级（auto 模式）：
  1. swift  : macOS 原生 AVAudioPlayer（毫秒级双向 IPC 时钟）
  2. mpv    : 跨平台 mpv JSON-IPC 双向控时（POSIX AF_UNIX socket）
  3. ffplay : 跨平台 ffmpeg/ffplay（基于 monotonic 锚点精确随播与跳转）
  4. pygame : 可选 Python pygame.mixer 音频后端
  5. none   : 零依赖内置 monotonic 静音演播时钟
- 所有后端统一通过 `_anchor_audio_t` + `time.monotonic()` 线性插值输出平滑时间，
  并在退出时保证清理音频子进程与临时 socket 文件。
"""

import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time

SUPPORTED_BACKENDS = ("auto", "swift", "mpv", "ffplay", "pygame", "none")


def _terminate_proc(proc: subprocess.Popen | None):
    if proc is None:
        return
    if proc.poll() is None:
        try:
            proc.terminate()
            proc.wait(timeout=0.5)
        except subprocess.TimeoutExpired:
            try:
                proc.kill()
                proc.wait(timeout=0.5)
            except Exception:
                pass
        except Exception:
            pass


class AudioClock:
    def __init__(
        self,
        mp3_path: str | None = None,
        clock_bin: str | None = None,
        duration_fallback: float = 211.93,
        no_audio: bool = False,
        backend: str = "auto",
        volume: float = 0.9,
    ):
        self.mp3_path = mp3_path or ""
        self.clock_bin = clock_bin or ""
        self.duration = duration_fallback
        self.no_audio = no_audio
        self.requested_backend = backend if backend in SUPPORTED_BACKENDS else "auto"
        self.backend_name = "none"

        self.proc: subprocess.Popen | None = None
        self._reader_thread: threading.Thread | None = None
        self._lock = threading.Lock()
        self._stop_event = threading.Event()

        # mpv IPC 资源
        self._mpv_ipc_path: str | None = None
        self._mpv_sock: socket.socket | None = None
        self._mpv_req_id = 1

        # pygame 模块缓存
        self._pygame = None

        self.playing = False
        self.ended = False
        self.volume = max(0.0, min(1.0, float(volume)))
        self.muted = self.volume <= 0.0

        # 时钟插值锚点与 seek 竞态屏蔽窗口
        self._anchor_audio_t = 0.0
        self._anchor_mono = time.monotonic()
        self._seek_ignore_until = 0.0

    def start(self, start_sec: float = 0.0, autoplay: bool = True):
        self._stop_event.clear()
        clamped_start = max(0.0, min(self.duration - 0.05, start_sec))
        self._anchor_audio_t = clamped_start
        self._anchor_mono = time.monotonic()

        has_file = bool(self.mp3_path) and os.path.isfile(self.mp3_path)
        if self.no_audio or self.requested_backend == "none" or not has_file:
            self._start_none(clamped_start, autoplay)
            return

        if self.requested_backend == "auto":
            candidates = ("swift", "mpv", "ffplay", "pygame", "none")
        else:
            candidates = (self.requested_backend, "none")

        for cand in candidates:
            ok = False
            if cand == "swift":
                ok = self._try_start_swift(clamped_start, autoplay)
            elif cand == "mpv":
                ok = self._try_start_mpv(clamped_start, autoplay)
            elif cand == "ffplay":
                ok = self._try_start_ffplay(clamped_start, autoplay)
            elif cand == "pygame":
                ok = self._try_start_pygame(clamped_start, autoplay)
            elif cand == "none":
                self._start_none(clamped_start, autoplay)
                ok = True
            if ok:
                return

        self._start_none(clamped_start, autoplay)

    # ------------------------------------------------------------------
    # 1) 纯内置 monotonic 静音时钟（零依赖兜底）
    # ------------------------------------------------------------------
    def _start_none(self, start_sec: float, autoplay: bool):
        self.backend_name = "none"
        self.no_audio = True
        with self._lock:
            self._anchor_audio_t = start_sec
            self._anchor_mono = time.monotonic()
            self.playing = autoplay
            self.ended = False

    # ------------------------------------------------------------------
    # 2) macOS 原生 Swift AVAudioPlayer 后端
    # ------------------------------------------------------------------
    def _try_start_swift(self, start_sec: float, autoplay: bool) -> bool:
        if sys.platform != "darwin":
            return False
        if not self.clock_bin or not os.path.isfile(self.clock_bin) or not os.access(self.clock_bin, os.X_OK):
            return False

        proc = None
        try:
            proc = subprocess.Popen(
                [self.clock_bin, self.mp3_path],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                text=True,
                bufsize=1,
            )
            got_ready = False
            deadline = time.monotonic() + 4.0
            while time.monotonic() < deadline:
                if proc.poll() is not None:
                    break
                line = proc.stdout.readline() if proc.stdout else ""
                if not line:
                    continue
                line = line.strip()
                if line.startswith("READY "):
                    try:
                        self.duration = float(line.split()[1])
                    except ValueError:
                        pass
                    got_ready = True
                    break
            if not got_ready:
                _terminate_proc(proc)
                return False

            self.proc = proc
            self.backend_name = "swift"
            self.no_audio = False
            self._reader_thread = threading.Thread(target=self._swift_read_loop, daemon=True)
            self._reader_thread.start()

            self._swift_send(f"VOL {0.0 if self.muted else self.volume:.2f}")
            if start_sec > 0.05:
                self.seek(start_sec)
            if autoplay:
                self.play()
            return True
        except Exception:
            _terminate_proc(proc)
            self.proc = None
            return False

    def _swift_read_loop(self):
        if not self.proc or not self.proc.stdout:
            return
        for raw in self.proc.stdout:
            if self._stop_event.is_set():
                break
            line = raw.strip()
            if not line:
                continue
            if line.startswith("T "):
                parts = line.split()
                if len(parts) >= 3:
                    try:
                        t_val = float(parts[1])
                        is_p = parts[2] == "1"
                    except ValueError:
                        continue
                    with self._lock:
                        now = time.monotonic()
                        est = self._estimate_unlocked(now)
                        if now < self._seek_ignore_until and abs(t_val - est) > 1.0:
                            continue
                        # 仅当误差 > 35ms 或播放态变化时重锚，防止轻微跳变
                        if abs(t_val - est) > 0.035 or is_p != self.playing:
                            self._anchor_audio_t = t_val
                            self._anchor_mono = now
                        self.playing = is_p
            elif line == "END":
                with self._lock:
                    self.playing = False
                    self.ended = True
                    self._anchor_audio_t = self.duration
                    self._anchor_mono = time.monotonic()

    def _swift_send(self, cmd: str):
        if not self.proc or self.proc.poll() is not None or not self.proc.stdin:
            return
        try:
            self.proc.stdin.write(cmd + "\n")
            self.proc.stdin.flush()
        except OSError:
            pass

    # ------------------------------------------------------------------
    # 3) 跨平台 mpv JSON-IPC 后端（Linux / macOS / 支持 AF_UNIX 的环境）
    # ------------------------------------------------------------------
    def _try_start_mpv(self, start_sec: float, autoplay: bool) -> bool:
        if not shutil.which("mpv"):
            return False
        if not hasattr(socket, "AF_UNIX"):
            return False

        ipc_path = os.path.join(
            tempfile.gettempdir(),
            f"wem_mpv_{os.getpid()}_{int(time.monotonic() * 1000)}.sock",
        )
        if os.path.exists(ipc_path):
            try:
                os.unlink(ipc_path)
            except OSError:
                pass

        proc = None
        sock = None
        try:
            cmd = [
                "mpv",
                "--no-video",
                "--no-terminal",
                "--really-quiet",
                "--keep-open=yes",
                "--pause=yes",
                f"--volume={0.0 if self.muted else self.volume * 100.0:.1f}",
                f"--input-ipc-server={ipc_path}",
                self.mp3_path,
            ]
            proc = subprocess.Popen(
                cmd,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )

            deadline = time.monotonic() + 3.0
            while time.monotonic() < deadline:
                if proc.poll() is not None:
                    break
                if os.path.exists(ipc_path):
                    try:
                        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
                        s.settimeout(0.5)
                        s.connect(ipc_path)
                        sock = s
                        break
                    except OSError:
                        pass
                time.sleep(0.03)

            if sock is None:
                _terminate_proc(proc)
                if os.path.exists(ipc_path):
                    try:
                        os.unlink(ipc_path)
                    except OSError:
                        pass
                return False

            sock.settimeout(0.25)
            self.proc = proc
            self._mpv_sock = sock
            self._mpv_ipc_path = ipc_path
            self.backend_name = "mpv"
            self.no_audio = False

            # 注册属性监听并请求总时长
            self._mpv_send(["observe_property", 1, "time-pos"])
            self._mpv_send(["observe_property", 2, "pause"])
            self._mpv_send(["observe_property", 3, "eof-reached"])
            self._mpv_send(["get_property", "duration"], req_id=99)

            self._reader_thread = threading.Thread(target=self._mpv_read_loop, daemon=True)
            self._reader_thread.start()

            if start_sec > 0.05:
                self.seek(start_sec)
            if autoplay:
                self.play()
            return True
        except Exception:
            if sock is not None:
                try:
                    sock.close()
                except OSError:
                    pass
            _terminate_proc(proc)
            if os.path.exists(ipc_path):
                try:
                    os.unlink(ipc_path)
                except OSError:
                    pass
            self.proc = None
            self._mpv_sock = None
            self._mpv_ipc_path = None
            return False

    def _mpv_send(self, command: list, req_id: int | None = None):
        sock = self._mpv_sock
        if sock is None:
            return
        if req_id is None:
            self._mpv_req_id += 1
            req_id = self._mpv_req_id
        payload = json.dumps({"command": command, "request_id": req_id}) + "\n"
        try:
            sock.sendall(payload.encode("utf-8"))
        except OSError:
            pass

    def _mpv_read_loop(self):
        sock = self._mpv_sock
        if sock is None:
            return
        buf = b""
        while not self._stop_event.is_set():
            try:
                chunk = sock.recv(4096)
                if not chunk:
                    break
                buf += chunk
            except socket.timeout:
                continue
            except OSError:
                break

            while b"\n" in buf:
                line_bytes, buf = buf.split(b"\n", 1)
                raw = line_bytes.decode("utf-8", errors="ignore").strip()
                if not raw:
                    continue
                try:
                    msg = json.loads(raw)
                except json.JSONDecodeError:
                    continue

                if msg.get("request_id") == 99 and msg.get("error") == "success":
                    dur = msg.get("data")
                    if isinstance(dur, (int, float)) and dur > 1.0:
                        with self._lock:
                            self.duration = float(dur)
                    continue

                if msg.get("event") == "property-change":
                    name = msg.get("name")
                    data = msg.get("data")
                    if name == "time-pos" and isinstance(data, (int, float)):
                        t_val = float(data)
                        with self._lock:
                            now = time.monotonic()
                            est = self._estimate_unlocked(now)
                            if now < self._seek_ignore_until and abs(t_val - est) > 1.0:
                                continue
                            if abs(t_val - est) > 0.045:
                                self._anchor_audio_t = t_val
                                self._anchor_mono = now
                    elif name == "pause" and isinstance(data, bool):
                        with self._lock:
                            now = time.monotonic()
                            self._anchor_audio_t = self._estimate_unlocked(now)
                            self._anchor_mono = now
                            self.playing = not data
                    elif name == "eof-reached" and data is True:
                        with self._lock:
                            self.playing = False
                            self.ended = True
                            self._anchor_audio_t = self.duration
                            self._anchor_mono = time.monotonic()

    # ------------------------------------------------------------------
    # 4) 跨平台 ffplay 后端（Linux / Windows / macOS）
    # ------------------------------------------------------------------
    def _try_start_ffplay(self, start_sec: float, autoplay: bool) -> bool:
        if not shutil.which("ffplay"):
            return False
        self.backend_name = "ffplay"
        self.no_audio = False
        with self._lock:
            self._anchor_audio_t = start_sec
            self._anchor_mono = time.monotonic()
            self.playing = False
            self.ended = False
        if autoplay:
            self.play()
        return True

    def _ffplay_spawn(self, start_sec: float):
        _terminate_proc(self.proc)
        self.proc = None
        if self.muted or self.volume <= 0.0:
            return
        vol_int = max(0, min(100, int(round(self.volume * 100))))
        cmd = [
            "ffplay",
            "-nodisp",
            "-autoexit",
            "-loglevel",
            "quiet",
            "-ss",
            f"{max(0.0, start_sec):.3f}",
            "-volume",
            str(vol_int),
            self.mp3_path,
        ]
        try:
            self.proc = subprocess.Popen(
                cmd,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except OSError:
            self.proc = None

    # ------------------------------------------------------------------
    # 5) 可选 pygame.mixer 后端（无命令行工具时的 Windows/Linux 回退）
    # ------------------------------------------------------------------
    def _try_start_pygame(self, start_sec: float, autoplay: bool) -> bool:
        try:
            import pygame  # type: ignore
        except ImportError:
            return False

        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init()
            pygame.mixer.music.load(self.mp3_path)
            pygame.mixer.music.set_volume(0.0 if self.muted else self.volume)
            self._pygame = pygame
            self.backend_name = "pygame"
            self.no_audio = False
            with self._lock:
                self._anchor_audio_t = start_sec
                self._anchor_mono = time.monotonic()
                self.playing = False
                self.ended = False
            if autoplay:
                self.play()
            return True
        except Exception:
            self._pygame = None
            return False

    # ------------------------------------------------------------------
    # 统一时钟查询与播放控制接口
    # ------------------------------------------------------------------
    def _estimate_unlocked(self, now: float) -> float:
        if not self.playing:
            return self._anchor_audio_t
        return min(self.duration, self._anchor_audio_t + max(0.0, now - self._anchor_mono))

    def current_time(self) -> float:
        with self._lock:
            now = time.monotonic()
            t = self._estimate_unlocked(now)
            if self.playing and t >= self.duration:
                self.playing = False
                self.ended = True
                self._anchor_audio_t = self.duration
                if self.backend_name == "ffplay":
                    _terminate_proc(self.proc)
                    self.proc = None
            return t

    def play(self):
        with self._lock:
            self.ended = False
            t_cur = self._anchor_audio_t
            self._anchor_mono = time.monotonic()
            self.playing = True

        if self.backend_name == "swift":
            self._swift_send("PLAY")
        elif self.backend_name == "mpv":
            self._mpv_send(["set_property", "pause", False])
        elif self.backend_name == "ffplay":
            self._ffplay_spawn(t_cur)
        elif self.backend_name == "pygame" and self._pygame is not None:
            try:
                if t_cur > 0.05:
                    self._pygame.mixer.music.play(start=t_cur)
                elif self._pygame.mixer.music.get_busy():
                    self._pygame.mixer.music.unpause()
                else:
                    self._pygame.mixer.music.play()
            except Exception:
                pass

    def pause(self):
        with self._lock:
            now = time.monotonic()
            self._anchor_audio_t = self._estimate_unlocked(now)
            self._anchor_mono = now
            self.playing = False

        if self.backend_name == "swift":
            self._swift_send("PAUSE")
        elif self.backend_name == "mpv":
            self._mpv_send(["set_property", "pause", True])
        elif self.backend_name == "ffplay":
            _terminate_proc(self.proc)
            self.proc = None
        elif self.backend_name == "pygame" and self._pygame is not None:
            try:
                self._pygame.mixer.music.pause()
            except Exception:
                pass

    def toggle_play(self):
        if self.playing:
            self.pause()
        else:
            if self.ended or self.current_time() >= self.duration - 0.1:
                self.seek(0.0)
            self.play()

    def seek(self, target_sec: float):
        clamped = max(0.0, min(self.duration - 0.05, target_sec))
        with self._lock:
            now = time.monotonic()
            self._anchor_audio_t = clamped
            self._anchor_mono = now
            self._seek_ignore_until = now + 0.35
            self.ended = False
            is_playing = self.playing

        if self.backend_name == "swift":
            self._swift_send(f"SEEK {clamped:.4f}")
        elif self.backend_name == "mpv":
            self._mpv_send(["seek", clamped, "absolute"])
        elif self.backend_name == "ffplay":
            if is_playing:
                self._ffplay_spawn(clamped)
            else:
                _terminate_proc(self.proc)
                self.proc = None
        elif self.backend_name == "pygame" and self._pygame is not None:
            try:
                if is_playing:
                    self._pygame.mixer.music.play(start=clamped)
                else:
                    self._pygame.mixer.music.stop()
            except Exception:
                pass

    def seek_delta(self, delta: float):
        self.seek(self.current_time() + delta)

    def toggle_mute(self) -> bool:
        with self._lock:
            now = time.monotonic()
            t_cur = self._estimate_unlocked(now)
            self._anchor_audio_t = t_cur
            self._anchor_mono = now
            self.muted = not self.muted
            is_playing = self.playing
            is_muted = self.muted

        if self.backend_name == "swift":
            self._swift_send(f"VOL {0.0 if is_muted else self.volume:.2f}")
        elif self.backend_name == "mpv":
            self._mpv_send(["set_property", "volume", 0.0 if is_muted else self.volume * 100.0])
        elif self.backend_name == "ffplay":
            if is_muted:
                _terminate_proc(self.proc)
                self.proc = None
            elif is_playing:
                self._ffplay_spawn(t_cur)
        elif self.backend_name == "pygame" and self._pygame is not None:
            try:
                self._pygame.mixer.music.set_volume(0.0 if is_muted else self.volume)
            except Exception:
                pass
        return is_muted

    def close(self):
        self._stop_event.set()

        if self.backend_name == "swift" and self.proc:
            self._swift_send("QUIT")
            try:
                self.proc.wait(timeout=0.6)
            except subprocess.TimeoutExpired:
                _terminate_proc(self.proc)
            self.proc = None
        elif self.backend_name == "mpv":
            self._mpv_send(["quit"])
            if self._mpv_sock is not None:
                try:
                    self._mpv_sock.close()
                except OSError:
                    pass
                self._mpv_sock = None
            if self.proc is not None:
                try:
                    self.proc.wait(timeout=0.6)
                except subprocess.TimeoutExpired:
                    _terminate_proc(self.proc)
                self.proc = None
            if self._mpv_ipc_path and os.path.exists(self._mpv_ipc_path):
                try:
                    os.unlink(self._mpv_ipc_path)
                except OSError:
                    pass
                self._mpv_ipc_path = None
        elif self.backend_name == "ffplay":
            _terminate_proc(self.proc)
            self.proc = None
        elif self.backend_name == "pygame" and self._pygame is not None:
            try:
                self._pygame.mixer.music.stop()
                self._pygame.mixer.quit()
            except Exception:
                pass
            self._pygame = None
        else:
            _terminate_proc(self.proc)
            self.proc = None
