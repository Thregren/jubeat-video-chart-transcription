# Marker 校对库

从仓库根目录运行。准备几张同一面板的连续截图，先校正透视，再沿发光区域边缘裁成正方形，保留帧时间戳。

```sh
python3 -m pip install -r requirements.txt
python3 -m workflows.marker_match --channel MA panel-*.png
python3 -m workflows.marker_match --design tm0004 --channel MA --limit 3 panel-*.png
```

每张图输出一行 JSON。先统计跨面板、跨时段反复出现的设计，再指定设计复查连续帧。MA 为接近动画，H1–H4 为命中反馈，FR 为边框。补充素材通道名见索引。相似度是亮度分布与色差特征的余弦相似度。遮挡、反光和相似画面会导致误判。索引保留空白帧以维持帧号，零特征帧不参与相似度排名。Stealth 的 MA 帧没有可辨识图案，改用 `--channel H4` 等查看连续反馈。

标准 MA 的 `cue_ms` 表示该帧相对谱面判定点的理论显示区间，负值表示提前。若校准后的画面时刻为 t 毫秒、区间为 [a,b)，候选判定点在 (t−b,t−a]。多帧区间相互矛盾时检查漏帧、时钟和遮挡。禁止直接取最高分覆盖谱面。H 动画受实际击打影响。甜品站 tm1001 的 MA30 是查看器适配锚点。补充素材的 estimated_anchor 是估计值。上述情况以及额外美术帧均不输出标准 MA 时窗。

## 文件与来源

- [index.json](index.json) 记录名称、时序及各帧的设计 ID、通道、帧号、包内路径、SHA-256。features.npy 每行对应同序帧，包含 112 个 int8 特征。离线匹配只需仓库和依赖。
- [主包](https://github.com/Thregren/jubeat-video-chart-transcription/releases/download/markers-v1/marker-frames.zip) 含官方设计 59 套共 5,614 帧、补充 marker 12 套共 338 帧、45 套 mini 共 3,976 帧、长押与首末特效 110 帧、补充特效 10 帧。官方设计计入 Stealth 各版本。festo 额外 MA24、H416 仅供比对。
- [补充包](https://github.com/Thregren/jubeat-video-chart-transcription/releases/download/markers-v1/marker-variants.zip) 含查看器 96px 副本 5,524 帧、占位贴图 352 张、横幅 51 张和图标 26 张。为免重复计票，不参与默认匹配。tm0041 主库采用恢复版。tm0043 只有替代图，未作为真实设计收录。
- 两包各自带 SHA256SUMS，请分别解压。可在主包解压后运行 `python3 -m workflows.build_marker_bank unpacked/marker unpacked/extract rebuilt` 重建校对库。

素材来自本地 jubeat 查看器和 marker 提取目录。补充素材的来源链接见索引。图像权利归各自权利人，仓库代码的 MIT 许可不涵盖这些图像。
