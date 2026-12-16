# jubeat 网页曲库目录格式

以下摘自[原仓库的导出说明](https://github.com/Thregren/jubeat-extract-tools/blob/main/docs/browser-library.md)。视频抄谱只交付可核验的文件。没有原生谱时省略 original 目录。

```text
output/browser/
  data/library.json                    顶层版本索引清单
  data/versions/<版本>.json             该版本新增或改谱条目
  data/sources/<版本>.json              从统一库保留的来源索引（含被早版去重的观察记录）
  data/export.json                     总数、各版本条目数及导出状态
  songs/<版本>/<分类>/<身份>/
    song.json                          格式标识、素材路径、missing、未知元数据标志
    provenance.json                    原始来源证明
    bgm.wav / preview.wav / cover.png  仅在源库存在时提供
    charts/BSC.json                    开放JSON，现有播放器兼容结构
    charts/BSC.events.json             精确事件，原样保留各自tick_hz
    original/BSC.eve 或 BSC.seq         原始谱面，ADV/EXT同理
```

索引格式标识是 `jubeat-directory-v1`。`assets` 指定相对路径：`audio`、`preview`、`cover`、`thumb`、`chart:BSC`、`exact:BSC`；没有该素材就不声明路径。`resourceOnly: true` 表示没有可玩谱面。`missing` 保留统一库字段，例如 `bgm`、`preview`、`cover`、`chart:BSC`。`titleKnown`、`charts[].levelKnown` 避免把未知曲名/等级误写为可靠值。

`charts[].notes` 使用查看器连击口径（头数＋长押数，长押头尾各判一次），`heads` 则保留统一库的音符头数。零音符谱面若存在也会保留，不因为物量为 0 直接扔掉。

`BSC.json` 是统一库 `.mc` 内容的原样开放 JSON，移除的是 MCZ 容器依赖，底层播放数据结构仍为 `meta/time/note/extra`。当前兼容拍点存在原流程的换算量化；精确时间研究应使用旁边保留的 `events.json` 和原谱（原游戏一般300Hz；音乐魔方视频抄谱保留自己的tick_hz，分辨率不等于观测准确度），不应声称网页已经直接按原 tick 播放。
