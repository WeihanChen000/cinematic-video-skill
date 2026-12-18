# 本地制作和交付命令

在工程下工作。让 `$S` 指向本技能 SKILL.md 旁的 scripts 绝对目录。以下是 PowerShell 示例，按实机、项目和帧率调整。所有参数在各工具的 `--help` 中可查。

## 1. 确认环境

- 查已有工程入口、依赖锁、字体、解码器、可用空间、GPU 实际渲染后端和显存。优先复用已安装工具，先做 1 帧冒烟测试。不要在不明工程中盲跑预装脚本。默认不改系统设置。
- 使用 Python 3.10+、FFmpeg 5.1+。查 `FFMPEG`、PATH、已有虚拟环境的 imageio_ffmpeg。合成图序列另需 Pillow。不要假设有 ffprobe。用 `ffmpeg -hide_banner -encoders` 确认编码器。确认本机可用后再给命令。
- WebGL 入口用 Node 20+、Playwright、Chromium，可指定 `PLAYWRIGHT_MODULE` 和 `CHROME_PATH`。Three.js、纹理、字体均从项目加载。离线页面不依赖 CDN。Blender 用现有场景运行一个含材质、镜头和动效的试帧，确认设备，逐镜头后台渲染。保留原有引擎、调色和音频流程。
- 用真实试跑的每帧耗时和体积估算全段开销。显存约 8GB 时先试单进程、按镜头释放场景和渲染目标、合批重复几何，分离视口和最终贴图。降测试分辨率和样本数，保留主角轮廓、反射、影子、景深及运动规律。

先在当前项目中检查需要的工具。下面的命令只读环境。按实际路线选择其中几条即可。若 FFmpeg 未加到 PATH，可将绝对路径传给支持 `--ffmpeg` 的脚本，或仅在当前终端设置 `FFMPEG`。使用 Playwright 时先确认项目依赖已安装。

~~~powershell
python --version
Get-Command ffmpeg, blender, node -ErrorAction SilentlyContinue
python -c "import shutil; print(shutil.which('ffmpeg'))"
node -p "require.resolve('playwright')"
~~~

## 2. 编制时间轴

```powershell
python "$S/timeline.py" init edit.json --fps 24 --size 1920x1080 --rate 48000
```

新建命令只写一个双镜头模板。把示例全部改成实际计划后再用。已有项目可直接读取其原生镜头表，也可派生一份只读核对用的 JSON。

| 字段 | 填法 |
| --- | --- |
| fps、size、rate、frames | 如 "24000/1001" 或 "24"、[1920,1080]、48000、总帧数。全片按恒定帧率计算 |
| locked | 记录锁定内容、版本、例外和用户原话，逐项人工核查 |
| mix、mix_inputs | 最终 PCM WAV 文件或 null，另列乐谱、录音和混音代码输入。来源变更会提示复核声音 |
| shots | 按成片顺序排列，转场单设已合成的区间，每帧只占一次 |
| id、start、frames、local | 唯一名称，全局首帧，正整数长度，局部首帧。起点从零计，终点不含在内 |
| pattern | 相对于清单的序列文件名，如 frames/a/{frame:06d}.png 或 Frames/{frame:03d}.jpg |
| sources | 列出所有影响画面的实际文件，包括脚本、共用模型、纹理、事件表、随机种子配置、渲染工具和依赖锁。路径相对清单或绝对。不可填目录或通配符 |
| params、depends | 记录镜头、快门、采样、版本和导出参数。depends 列出用作输入的其他镜头 id，先渲染上游，勿把单纯先后关系列成依赖 |
| global_clock、action | 用全局帧驱动状态才设置 true。action 记录镜头目的、运动和接缝锚点 |

```powershell
python "$S/timeline.py" plan edit.json
python "$S/timeline.py" plan edit.json --baseline approved-v1.json --save pending-v2.json
```

第一遍无基线，全部标为待渲。相对可信基线，render 指内容变化和依赖传导，moved 指起点改变，两者可能重叠。局部时钟未变且单纯顺延时可复用。review_mix 提示重排或混音输入改变。比对来源只覆盖声明的文件，无法发现漏列资产或判断旧图是不是新渲出来的。保留渲染日志和输出哈希，未验收的 pending 不能充当下一轮基线。签名中若改了输出路径，会保守地判为重渲。序列可用版本目录隔离，未改镜头继续指向原目录。

## 3. 节拍、动作与音乐

需要卡点时编写 score.json。beat 从 0 起，tempo 分段恒速，origin_frame 可为小数。例中第 4 拍变速。

```json
{"origin_frame":0,"tempo":[{"beat":0,"bpm":120},{"beat":4,"bpm":60}],
 "events":[{"id":"note-A","beat":3,"beats":2,"lead_frames":1.5,"midi":57,"velocity":0.8},{"id":"latch","beat":4}]}
```

```powershell
python "$S/cues.py" edit.json score.json events.json
```

将 events.json 送给动画与混音两边。frame_exact、prepare_frame、release_frame 是全局连续时间，local_frame 是最近落点的局部整数帧，sample、end_sample 是每声道从零起的采样位置。例中 24 fps 下，第 4 拍为 48 帧，对应 96000 采样。变速跨拍按分段积分。提前动作可能在前一镜，勿直接截掉。工具只映射时间，按项目自备或写声音合成器、音色和混音。加长乐句按小节重写并顺延画面、音效和字幕，不循环一张画面。混响可跨剪点，切口听是否有咔声或半拍空白。

## 4. 试镜到帧序列

页面在加载完本地资源后提供 `window.renderFrame(frame, seconds, width, height)`。每次按传入时间计算姿态、灯光与相机，返回实际尺寸相符的 HTMLCanvasElement 或其 Promise。处理小数帧，禁止依赖墙钟、上一帧次数或未固定的噪声。粒子模拟先烘焙，或从种子和出生时间解析求值。先把非浏览器模块打包成本地 JS。离线根目录限制于素材目录，勿夹带私人数据。

```powershell
node "$S/render_webgl.cjs" --html scene/index.html --out proof/a --pick 0,1,23,46,47 --width 960 --height 540 --fps 24 --samples 2
node "$S/render_webgl.cjs" --html scene/index.html --out frames/a --first 0 --last 47 --width 1920 --height 1080 --fps 24 --samples 4 --shutter 0.4
```

first 和 last 均包含。工具输出六位 PNG，默认拒绝覆盖。每个页面要实际读取对应镜头的相机设置，命令不会自动解析 params。可用不同入口页共享同一场景模块。指定小数帧率时 Node 参数传精确浮点值如 `23.976023976023978`，时间轴和 FFmpeg 保留有理数。按需提高采样，避免再次给已含运动模糊的画面叠模糊。对首、中、末帧做跳选与顺序渲染比对。

## 5. 合成和检查

```powershell
python "$S/timeline.py" plan edit.json --check-frames --save candidate-v2.json
python "$S/timeline.py" assemble edit.json film-v2.mp4 --crf 17
python "$S/check_cut.py" film-v2.mp4 --fps 24 --frames 96 --size 1920x1080 --rate 48000 --seams 48 --report qc-v2.json
```

按真实规格替换示例的 96、48 等数字。assemble 用同格式、同尺寸、已合成不透明的全范围 SDR PNG 或常规 JPEG，加可选等长 PCM WAV，输出 H.264、AAC、BT.709、faststart。先在场景或合成器完成叠化、字幕、调色和透明层合成。对 HDR、EXR、广色域、非方形像素及项目已有特定曲线，走原生色彩流程。确认通过后保留候选快照作为基线。所有命令检查退出码，失败不可把残留文件当交付。

check_cut 全解码首条画面和首条音轨。无声片显式加 `--silent`。检查起点、结束、音频采样连续性和帧数。超过一帧的音画偏差报错。重点动作再用事件表对照声音起音。亮度差排名和近静止区段只列复看候选，静帧笑点、硬切和淡出不自动修改。采样峰值与真实峰值不同，需要时另测响度与真峰值，耳机和普通扬声器各试听。

## 6. 复看与分发

常速看开头、高潮和结尾。对重点接缝先静音看、再单听、最后合看，检查补偿退出后和修改范围外的画面与声音。循环片首尾连播两遍。数值异常只提示复看，说明未能验证的部分。

```powershell
python "$S/review.py" strip film-v2.mp4 seam.jpg --start 44 --count 8 --columns 4 --fps 24
python "$S/review.py" clip film-v2.mp4 context.mp4 --start 24 --count 48 --fps 24
python "$S/review.py" ab film-v2.mp4 compare.mp4 --old film-v1.mp4 --start 24 --old-start 24 --count 48 --fps 24
python "$S/review.py" proxy film-v2.mp4 small.mp4 --width 1280 --fps 24
```

这些命令面向同帧率、零起点、同步、方形像素的 SDR 成片。并排对比左旧右新，只取新版声音。片段默认保留原起落，试听版可加 --fade。新增段落后用不同起点对齐同一动作。如无音轨，clip、ab、proxy 加 `--silent`。左右画幅不同时先各自归一。海报制作与剧照质检分开处理。复查每个交付版帧数、声音、文字尺寸、色阶和实际可访问性，按需附完整工程及重建说明。
