[回到作品和快速开始](../README.md)

# 让一个人晚一秒出现在画面里

你在拍一个 5 秒的竖屏镜头。相机从柱子旁横移，观众发现走廊里站着一个人。设想第一秒先听到脚步，第二秒再看见他。这里只验证画面，输出的 MP4 没有脚步声或其他音轨。这个练习只调整相机运动的时序。柱子、灯光、人物和总时长都不变。

## 1　先算，不用装 Blender

在解压后的仓库根目录打开终端。先确认 Python 版本为 3.10 或更高。以下命令每条都可以单独复制到 PowerShell、macOS 或 Linux 终端，按实际环境把 `python` 换成 `py -3` 或 `python3`。

```bash
python --version
python examples/try_camera.py demo-output/test01
```

所有步骤都使用同一轮目录。重复练习时，请从第一条命令开始，把所有 `test01` 统一换成 `test02`。如果之前省略了目录参数，请用终端里打印的实际目录代替下文的 `demo-output/test01`。脚本使用 [原始方案](../.agents/skills/make-cinematic-video/references/reveal.json) 和 [轨迹计算器](../.agents/skills/make-cinematic-video/scripts/bake_path.py)，不联网、不上传文件。

| 读取结果 | A 版 | B 版 |
| --- | --- | --- |
| 开始横移 | 从第 0 帧开始 | 在原地等 24 帧 |
| 面部中心首次可见 | 第 24 帧 / 1 秒 | 第 48 帧 / 2 秒 |
| 抵达相同终点 | 第 96 帧，此后停住 | 第 119 帧，片尾刚到 |
| 要观察的代价 | 看见得是否太早 | 结尾是否需要留出停顿 |

打开 `demo-output/test01/B/report.csv`。找 `Face` 的第 47 和 48 帧，状态应该从 `blocked:Column` 变成 `visible`。这是从镜头到面部中心的一条视线。画面边缘可能已经露出半张脸。

- `A.json`、`B.json` 是原始走位方案。继续改它们的副本。
- `A/shot.json`、`B/shot.json` 是逐帧采样结果，适合交接给渲染环节。
- `A/report.csv`、`B/report.csv` 记录屏幕坐标、深度、中心点可见状态和相机速度。

想再试一次，可以把这段话给 Codex。

```text
$design-camera-motion 请复制 demo-output/test01/B.json 为 C.json。
保留 120 帧、24 fps、原有机位端点和主体位置。
让面部中心尽量在第 48 帧露出，结尾再留出 12 帧停顿。
重算后对比 B、C 的首次可见帧和峰值速度。做不到就解释代价，不要覆盖旧文件。
```

也可以直接试 [C 版走位方案](../examples/reveal-hold.json)。镜头从开头就开始慢移，在露出人物之后加速，再提前停住。对比 B、C 两份报告的 `camera_speed_m_s` 列，看看结尾停顿换来了多大的速度变化。

```bash
python -B .agents/skills/make-cinematic-video/scripts/bake_path.py examples/reveal-hold.json demo-output/test01/C
```

## 2　再看几何预演

这一步需要 Blender。下面的命令在独立后台进程中按出厂场景新建工程，示范使用 CPU 低采样。这里用几何体代表人物，方便看走位和遮挡。运行前先确认 `blender --version` 可用。如果它没有加入 PATH，可以让 Codex 改用本机已安装的 Blender 可执行文件的完整路径。

```bash
blender -b --factory-startup -t 3 --python-exit-code 1 -P .agents/skills/make-cinematic-video/scripts/blockout.py -- demo-output/test01/B.json demo-output/test01/layout-b --audit --render
```

运行完成后，`demo-output/test01/layout-b` 里应有 `layout.blend`、轨迹、报告和 `frames` 目录下从 `000000.png` 到 `000119.png` 的 120 张图。只要工程时去掉 `--render`。如果 Blender 报输出目录已存在，换一个新名字，后续命令也一起改。

## 3　导出 5 秒无声 MP4

这一步需要带 libx264 编码器的 FFmpeg。先检查 `ffmpeg -version`，然后从原来的根目录继续。PowerShell 和 Bash 可直接使用下列格式。Windows 批处理文件中要把 `%` 写成 `%%`。

```bash
ffmpeg -v error -n -framerate 24 -i "demo-output/test01/layout-b/frames/%06d.png" -c:v libx264 -crf 18 -pix_fmt yuv420p -movflags +faststart demo-output/test01/reveal.mp4
python -B .agents/skills/make-cinematic-video/scripts/check_cut.py demo-output/test01/reveal.mp4 --fps 24 --frames 120 --size 270x480 --silent --report demo-output/test01/report.json
python -B .agents/skills/make-cinematic-video/scripts/review.py strip demo-output/test01/reveal.mp4 demo-output/test01/seam.jpg --fps 24 --start 44 --count 8 --width 150
```

打开 `demo-output/test01/reveal.mp4` 看一遍，再看 `seam.jpg`。对比第 44 至 51 帧。报告给出了面部中心露出的时刻，逐帧图能看见球体边缘更早出现。最后问自己，在正常速度下有没有足够的时间看清人。

[对照本次导出的画面与检查报告](checks.md)

这个例子在 Windows 上使用 Python 3.12、Blender 4.2 和 FFmpeg 6.1 验证过。它验证的是这条预演流程。其他操作系统、软件组合、第三方生成平台和任意外部项目需要各自试跑。

## 4　换到多人调度

```bash
python -B .agents/skills/make-cinematic-video/scripts/check_blocking.py .agents/skills/make-cinematic-video/references/relay.json
```

预期看到 `PASS: 2 handoffs`。4 秒的样例中，镜头先跟球，再转向接球人，最后看楼上的同伴。这条检查能发现「应该进画的人还在画外」，不能判断演员的眼神和声音有没有把观众带过去。[查看规划方法](../.agents/skills/make-cinematic-video/references/blocking.md)

<a id="tools"></a>

## 按任务准备工具

先从当前要做的那一行开始。需要额外软件或服务时，用可信来源安装，实际付费、联网检索和上传范围由你决定。

| 要做的事 | 用到的工具 | 对应入口 |
| --- | --- | --- |
| 分镜、提示词、局部返修建议 | 支持本地技能的 Codex 和你给的上下文 | [运镜](../.agents/skills/make-cinematic-video/references/camera.md) · [材质](../.agents/skills/make-cinematic-video/references/shotcraft.md) |
| 算相机轨迹、同框、遮挡 | Python 3.10+ 标准库 | `bake_path.py` · `check_blocking.py` · [相机参数](../.agents/skills/make-cinematic-video/references/camera-path.md) |
| 分段与剪辑余量 | Python 标准库 | `segments.py` · [预演与交接](../.agents/skills/make-cinematic-video/references/previs.md) |
| 核对镜头表、变速节拍与音频采样 | Python 标准库 | `timeline.py` · `cues.py` · [制作命令](../.agents/skills/make-cinematic-video/references/production.md) |
| 生成可编辑几何预演 | Blender，建议先用 4.2 验证 | `blockout.py` |
| 本地 WebGL 图序列 | Node.js 20+、Playwright、Chromium、实现了 `window.renderFrame` 的本地场景 | [render_webgl.cjs](../.agents/skills/make-cinematic-video/scripts/render_webgl.cjs) |
| 通过镜头表组装图序列 | Python、Pillow、FFmpeg 5.1+ | `timeline.py assemble` |
| 解码检查、抽帧、新旧对照 | Python、FFmpeg 5.1+ | `check_cut.py` · `review.py` · [返修方法](../.agents/skills/make-cinematic-video/references/repair.md) |

<a id="local-references"></a>
## 用自己的选题表和配乐

这是可选的离线检索。脚本只读本地文件，不下载音乐。用自己信任的工作簿和有权使用的音频，建议放在仓库外。以下命令从仓库根目录运行，把 `选题.xlsx` 换成实际路径。

```text
python -X utf8 .agents/skills/make-cinematic-video/scripts/find_inspiration.py --book 选题.xlsx 同形 转场
python -X utf8 .agents/skills/make-cinematic-video/scripts/find_inspiration.py --book 选题.xlsx --kind 本地配乐 --limit 2 赛车 漂移
```

不传 `--book` 时，先用环境变量 `CINEMATIC_REFERENCE_BOOK`，再找当前目录的 `抖音选题记录表.xlsx`。任选一个工作表即可，首行写列名，每行填好编号和主题。

| 工作表 | 必填列 | 按需补充 |
| --- | --- | --- |
| 技巧积累 | 编号、技巧 | 什么时候用、具体做法、怎么检查效果、参考原片与时间 |
| 采风灵感库 | 编号、原片 | 类别、值得借鉴的做法、我的试拍方案、原片里值得回看的片段 |
| 抖音选题 | 编号、选题 | 共鸣点、开场、转场设计、结尾反转 |
| 配乐备选 | 编号、曲目 | 情绪、适用场景、试剪方法、来源、参考项目、状态 |

例如在「技巧积累」填 `T01` 和「同形转场」，在「具体做法」写「用表盘圆心接车轮轮毂」。运行第一条命令应能找到这条记录。

要在「配乐备选」匹配试听文件，按表中顺序排列各列，在 F 列插入指向 `https://www.douyin.com/video/数字作品号` 的超链接。把音频放到表格旁的 `Music/Douyin/数字作品号.mp3`。脚本只取编号，输出匹配的本地路径。实际试听、版本与授权范围仍需自行核对。

<details>
<summary>已有独立曲库时，也可以用 JSON 索引</summary>

在工作簿旁准备 `Music/index.json`，没有工作簿时使用当前目录。文件内容为数组，下面是一条示例。将 `sha256` 换成源文件实际的 64 位十六进制摘要。时间均用秒，`duration` 为全曲长度，`start` 是可选试听片段 `Music/cuts/M01.mp3` 在原曲里的起点，`cue` 为原曲中的动作落点。

```json
[{
  "id": "M01", "file": "tracks/M01.mp3", "title": "示例曲", "artist": "作者",
  "group": "紧张", "tags": ["赛车", "漂移"], "cue": 14, "start": 10, "duration": 96,
  "tip": "低鼓对准甩尾", "rights": "待核实", "proof": "试剪记录", "sha256": "替换为源文件摘要"
}]
```

把对应源文件放在 `Music/tracks/M01.mp3`，运行第二条命令。仅有索引时省略 `--book 选题.xlsx`。文件缺失或摘要不符的曲目将从本地配乐推荐中跳过。

</details>

## 常见卡点

- **找不到技能**　检查当前打开的目录能否直接看到 `.agents/skills/make-cinematic-video/SKILL.md`。只复制一个 Markdown 文件会丢掉脚本和参考资料。
- **从别的目录运行**　切回含有 `examples` 的项目根目录，或给脚本和输入文件使用完整路径。全局安装单个技能后，示例和说明仍在仓库下载包内。
- **报告显示失败**　先看 `errors`，检查是否有帧数、分辨率、音轨或采样率不一致。`--silent` 仅用于允许没有音轨的版本。近静止与突变提示也可能对应有意的停顿或切镜。
- **已有成片只有 MP4**　先拿拷贝做局部试剪。遇到镜头背面、遮挡物后面的内容或独立材质问题，要重新找源工程或补素材。
- **算力有限**　先做动作最复杂的 1 至 2 秒。锁定随机种子、帧率和画幅，降低分辨率与采样，把节省下来的时间留给下一轮比较。

[记录这轮取舍](iteration.md) · [回到作品页](../README.md)
