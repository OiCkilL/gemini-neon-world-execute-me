# 音频文件目录 / Audio Directory

本目录用于存放伴奏音频文件（仓库默认不包含原曲版权音频）。

## 使用方法

将你合法获取的 **Mili - `world.execute(me);`** 音频文件（支持 `.mp3` / `.flac` / `.wav` / `.m4a` / `.ogg`）复制到此目录下，例如：

```text
audio/world.execute(me).mp3
```

随后运行播放器即可自动发现并实现音画同步播放：

```bash
python3 -m ascii_mv
```

也可以直接通过 `--audio` 参数指定任意本地路径：

```bash
python3 -m ascii_mv --audio /path/to/world.execute(me).mp3
```

> 原曲与原歌词版权归 **Mili (ProjectMili)** 所有。本项目仅提供开源终端可视化渲染代码及预提取的 60Hz 公开节拍/频谱特征与双语时间轴数据。
