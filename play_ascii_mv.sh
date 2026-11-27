#!/usr/bin/env bash
set -euo pipefail

DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$DIR"

# 仅在 macOS 且本机存在 swiftc 时自动编译原生 AVAudioPlayer 时钟；
# 编译不可用或失败时继续执行，由 Python 自动回退至 mpv / ffplay / pygame / 内置时钟
if [[ "$(uname -s)" == "Darwin" ]] && command -v swiftc >/dev/null 2>&1 && [[ -f "ascii_mv/audio_clock.swift" ]]; then
  if [[ ! -x "ascii_mv/bin/audio_clock" ]] || [[ "ascii_mv/audio_clock.swift" -nt "ascii_mv/bin/audio_clock" ]]; then
    echo "正在编译 macOS 原生 Swift 音频时钟..."
    mkdir -p ascii_mv/bin
    if ! swiftc -O ascii_mv/audio_clock.swift -o ascii_mv/bin/audio_clock; then
      echo "[提示] Swift 音频时钟编译未成功，将自动切换至跨平台音频后端。"
    fi
  fi
fi

# 数据缺失时自动尝试生成
if [[ ! -f "ascii_mv/data/spectrum.bin" ]] || [[ ! -f "ascii_mv/data/lyrics.json" ]]; then
  echo "正在生成音频频谱与双语歌词数据..."
  python3 ascii_mv/build_data.py
fi

exec python3 -m ascii_mv "$@"
