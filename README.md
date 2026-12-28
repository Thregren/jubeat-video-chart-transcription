# jubeat 实机视频抄谱

这个 Codex 技能用于从 4×4 面板的实机录像还原谱面，校准音乐与判定时间，并记录每个音符的画面依据。遇到遮挡、弱闪或时序冲突时，保留待确认项。

## 安装

将仓库克隆到个人技能目录。仓库根目录直接包含 [SKILL.md](SKILL.md)。

```sh
git clone https://github.com/Thregren/jubeat-video-chart-transcription.git ~/.agents/skills/jubeat-video-chart-transcription
```

在新会话里附上录像，输入以下请求。也可以直接把 [技能入口](SKILL.md) 交给支持读取技能的助手。

> 请用 $jubeat-video-chart-transcription 抄录这段 EXT 录像。复核同押、长押和音乐起点，导出播放器谱面、精确事件和待复核清单。

## Marker 校对

内置 [10,048 帧的离线校对库](markers/README.md)，可在单格截图上查询设计、动画帧和标准提示时窗。[下载逐帧 PNG 及不同分辨率素材](https://github.com/Thregren/jubeat-video-chart-transcription/releases/tag/markers-v1)。运行完整测试前请先执行 `python3 -m pip install -r requirements.txt`。

## 工作流程

1. 核对面板方向、视频时间戳和音轨。逐帧提取候选，结合完整动画检查键位及同押。
2. 对齐音频与判定时间，按难度核实节拍。参阅[同押与音频细则](references/chords-and-audio.md)和 [Marker 时序标准](SKILL.md#marker-时序标准化)。
3. 导出并读回谱面、事件和校准记录。入库时参阅[目录格式](docs/browser-library.md)。

视频处理由助手结合本地工具完成，通常需要 FFmpeg 和 ffprobe。附带的 Python 工具支持面板图像匹配、[游戏拍手提示音检测与减弱](references/guide-claps.md)和 MIDI 核验。

## 可选的 MIDI 核验

在仓库根目录使用 Python 3.10 或更新版本运行，核验工具仅依赖标准库。

```sh
python3 -m workflows.video_chart_audit --midi reference.mid --events EXT.events.json --difficulty ext --output audit.json
python3 -m unittest discover -s tests -v
```

使用前核对 MIDI 轨名、音高与面板的对应关系。默认从 MIDI 音高 36 映射到面板 0。事件文件需含正数 `tick_hz` 和 `events` 数组，参与比较的 PLAY、LONG 事件需在 `value` 中提供 0–15 的面板号。长押编码包含其他信息时，先在副本中解码。工具按顺序比较音符头，漏键可能引起后续错位，长押尾判需另行复核。

## 来源与许可

独立整理自 [Thregren/jubeat-extract-tools 的技能目录](https://github.com/Thregren/jubeat-extract-tools/tree/6c9c0c036233b54908bf540ed5f3d733d7c23197/.agents/skills/jubeat-video-chart-transcription)，沿用 [MIT 许可证](LICENSE)。测试数据由代码合成。请将录像、音频和实际曲包保存在仓库外。
