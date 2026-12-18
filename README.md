<div align="center">

**CINEMATIC VIDEO SKILL　/　CODEX 短片制作与运镜**

<h1>把一块手表开上赛道</h1>

<p><strong>先有作品，后有 Skill。</strong>这 8 段 GIF 来自我之前的本地项目，原片没有用这套公开版 Skill 生成。</p>

<a href="examples/watch-to-race.gif"><img src="examples/preview/watch-to-race.webp" alt="镜头从机械表的指针拉开，表盘成了方向盘，车架和红色车壳依次合拢，赛车驶上赛道" width="760"></a>

<p><b>先盯住秒针的轴心。等你看清方向盘，车架已经从镜头两边长出来了。</b></p>

<a href="https://github.com/WeihanChen000/cinematic-video-skill/archive/refs/heads/main.zip"><strong>下载 ZIP</strong></a>　·　<a href="#updates"><strong>更新记录</strong></a>　·　<a href="#workflow">我的工作流</a>　·　<a href="#gallery">作品</a>　·　<a href="#start">安装与使用</a>　·　<a href="#prompts">提示词</a>　·　<a href="docs/origins.md">来源</a>　·　<a href="docs/checks.md">实测记录</a>

</div>

> **主播本人正在用，持续更新中。** 我会根据试片和返修效果继续改进。下面的历史片段是经验来源，以后用这套 Skill 做完并公开的成片会单独标注。

<a id="updates"></a>

<!-- skill-history -->
<!-- snapshot 18bbdb892f7e813edef7634b4550c3eaab16c304324d44c25bd12f07de51ca52 65077e41bef974681578a980cfcb49b0dd7f005329a682153878730d2146b766 -->

**最近更新　2026-12-18**　·　**按当前任务查制作方法**

精简制作入口，合并重复的样片复盘和运镜说明。只写提示词可直达对应章节，只取旧版先核实文件，确需试镜或返修时再查相关方法。保留五行简报、制作工具和历史案例。已检查文档链接与典型请求，未重渲影片。

<details>
<summary><strong>展开全部 20 条更新记录</strong></summary>


#### 2026-12-18

- **按当前任务查制作方法**　精简制作入口，合并重复的样片复盘和运镜说明。只写提示词可直达对应章节，只取旧版先核实文件，确需试镜或返修时再查相关方法。保留五行简报、制作工具和历史案例。已检查文档链接与典型请求，未重渲影片。
- **把参考图、运镜和跨段动作写清楚**　生成前先分清外观图与路径图的用途，按秒写出动作原因、持物关系和承接状态。短提示词可用前后两段试读，检查同一动作是否重复。新增标题字分层与缩图核对方法。文字检查不能证明实际生成的动作和字形正确。
- **让光线交代动作和空间**　选光时可按方向、软硬、明暗、人脸和环境查 15 个示例。用同一机位只改一项，观察远处影边和贴地处的变化。白模已对照硬光和柔光，动态接缝与真实材质仍需回到本片验证。
- **新片主动推荐本地配乐**　初稿阶段先听本地音源，把声音变化与具体动作一起写进分镜。可用 `python -X utf8 scripts/find_inspiration.py --kind 本地配乐 --limit 2 赛车 漂移` 查找候选。已指定曲目或无配乐时沿用创作者的选择。
- **从选曲找到本地试听片段**　配乐记录能按原帖编号匹配本地音频。先听最有辨识度的一句，再试动作和音乐的切点。只有文件存在才显示试听路径。
- **制作时按场景查灵感库**　分镜、转场和配乐可以从创作者自己的选题表里查一到三条参考。人物反应可先用方块角色试演，转场静音看视线，换曲单听接缝。可用“方块人 反应”“同形 转场”“尾拍 回声”核对结果。没有合适记录就继续原创，曲目需要另行核对音源和使用范围。
- **用五行创作简报校准方向**　每部片用一份短简报保留整体构思和最新要求。“先试试”只影响本轮，已认可的细节继续保留。接手、批量制作前和看关键样片时，按同一动作或声音对照新旧版，检查改动是否奏效、原来喜欢的部分有没有退步。连续微调不反复读，未看片的效果仍待验证。

#### 2026-12-17

- **机械变形与匿名盲审**　赛车变潜艇时，先用零件表写清轮毂、轮辐和车壳的去向，再用简模试拍。新增工具能定位平移时的穿插和离缝，还能把两版静帧或等长静音片段随机排成 A/B。旋转件仍要看真实网格，节奏和声音要回到原片复核。
- **每次更新都有记录**　现在可以从 Skill 入口回看每次改了什么。下载包也保留同一份记录，离线时能查到手上这一版包含哪些改动。

#### 2026-12-16

- **先看样片，再定下一步**　给一个想法就能先试最难的几秒。每版样片附上值得保留的细节、最影响观感的问题和改法。你选好方向后，再按需要分阶段制作。
- **海面什么时候变成琴盖**　补上了水滴、倒影和琴键出现的先后关系。试剪时只改变拉远的时机，比较哪一版让观众更晚发现钢琴，又不会错过重音。
- **用停顿制造落差**　新增动作蓄力、声音留白和延后切镜三种试法。配套练习让镜头跨过两个剪点，检查指针回弹是否还落在原来的重音上。

#### 2026-12-15

- **公开版增加实测记录**　补充 12 项检查和一段 5 秒白模的逐帧结果，展示人物边缘和面部中心先后露出的差别。历史作品与这套工具的试验结果分开标注。
- **作品预览更轻**　作品页先加载轻量动图，点开仍可查看原来的 8 段 GIF。想先看转场效果，不必一次加载全部原图。
- **两套 Skill 首次公开**　一起发布短片制作和运镜设计两套工具、8 段作品选段，以及一个不需要自备素材的运镜练习。
- **开发｜多人走位与视线交接**　把角色动作、画外声和视线转移放在同一条时间线上，检查接手的角色会不会提前露出，交物时两只手有没有接上。
- **开发｜运镜接入短片流程**　做分镜和转场时一起安排机位、焦点与遮挡。逐帧计算主体中心何时进入画面、何时从遮挡物后面露出。
- **开发｜七种运镜示范**　整理七种运镜的起幅、运动和落幅，补上三维走位示例。选镜头前，先说清观众跟着相机移动能发现什么。
- **开发｜可编辑白模与分段交接**　可以在 Blender 里预演镜头。长段拆开制作时，为前后片段留出衔接余量，并用声音或动作确定交接点。

#### 2026-12-13

- **开发｜第一版短片制作流程**　把构思、分镜、制作、逐镜返修和本地成片检查串起来。发现接缝跳动时，可以定位问题片段，保留其余已经满意的镜头。

[单独打开更新记录](.agents/skills/make-cinematic-video/references/updates.md)

</details>

<!-- /skill-history -->

<a id="workflow"></a>

## 我是怎么和 Codex 一起做片的

我经常只有一个画面。比如海面慢慢平静下来，最后一圈涟漪还没散，镜头一拉开，观众才发现那是一架钢琴。

1. **我给想法，Codex 写初稿、出 Demo。** 先做最难判断的几秒。这一镜，我想看水面究竟在哪一刻变成了琴盖。
2. **Codex 先看自己的样片。** 哪一帧露馅了，哪一处值得留，怎么改，改了又会牺牲什么？它得先给出自己的判断。
3. **我做取舍，再看下一版。** 我可以只要 A 版的水纹、B 版的运镜，也可以两个都不要。保留我喜欢的部分，把同一段放在一起对照，直到效果对了。
4. **方向定了，我再让它列分阶段计划。** 每个阶段都出样片、复盘、再改。只想打磨第一阶段时，就留在第一阶段。

我说“水纹别动，试试晚半拍拉远”，Codex 会把水纹记在「必须保留」，把晚半拍放进「本轮验证」。这份[五行创作简报](docs/iteration.md#五行创作简报)由它维护。下次接着剪，先看我认准了什么、还有什么没定。

[看一轮完整复盘](.agents/skills/make-cinematic-video/references/workflow.md#一个复盘示例)　·　[怎样用停顿制造落差](.agents/skills/make-cinematic-video/references/impact.md)　·　[复制自己的试片记录](docs/iteration.md)

## 这套 Skill 是怎么来的

我在自己电脑上和 Codex 一起做了很多条视频。**创意、转场怎么接、哪些细节得推倒重来，由我决定。** 做完这些项目，我再让 Codex 翻回源工程、试片和一轮轮修改记录，把亲自试过的做法蒸馏成分镜、运镜、预演、剪辑和返修步骤，配上能在本地运行的脚本。

上面这个转场就改过很多次。手表和方向盘明明都在画面中间，切过去怎么还会跳？把叠化前后的画面放到一起，才发现两个圆心在竖直方向上差了约 **22 个像素**。后来我把「先对齐圆心，再检查纠偏退出后的几帧」留在了[返修手册](.agents/skills/make-cinematic-video/references/repair.md#tibo-的实际例子)里。

后续补充的运镜、多人调度和节奏处理方法，也参考了公开教程。[作品版本、原片时间码和公开参考](docs/origins.md)分开列出。这里说的「蒸馏」指整理制作经验，没有训练新模型。

仓库里有 [13 项自动化检查、白模试渲与匿名对照记录](docs/checks.md)。工具能检查遮挡、帧数和节拍。片子是不是好看，还得自己看样片、听声音、做选择。

<a id="gallery"></a>

## 01　让观众一路跟下去

**《可 Tibo 拒绝失败》 · Dolce 版**　从表盘出发，最后再回到表盘。看第二遍时，可以试着找每一镜留给下一镜的东西。

<table>
<tr>
<td width="50%" valign="top"><a href="examples/race-to-sub.gif"><img src="examples/preview/race-to-sub.webp" width="100%" alt="赛车拆解，镜头钻入轮毂，推进器和潜艇重新合拢"></a><br><b>赛车 → 潜艇</b><br>车壳散开时，画面里到处都是零件。让轮毂留在视线中央，观众就知道接下来该看哪儿。</td>
<td width="50%" valign="top"><a href="examples/whale-breach.gif"><img src="examples/preview/whale-breach.webp" width="100%" alt="镜头从水下跟随鲸鱼冲破海面，鲸身翻起后回落，激起浪花"></a><br><b>深海 → 鲸跃</b><br>有一版切完镜头，连胸鳍的形状都变了。后来让两镜共用同一个鲸鱼模型，先接上姿态，再换水面光影。</td>
</tr>
<tr>
<td width="50%" valign="top"><a href="examples/sea-to-piano.gif"><img src="examples/preview/sea-to-piano.webp" width="100%" alt="海面起伏的白色倒影慢慢拉直，一滴水打出涟漪，镜头拉远露出黑色钢琴"></a><br><b>海面 → 钢琴</b><br>我想让观众晚一点才认出钢琴。先把海上的反光拉成一道直线，趁最后一圈涟漪还在，拉开镜头露出琴键。</td>
<td width="50%" valign="top"><a href="examples/piano-to-watch.gif"><img src="examples/preview/piano-to-watch.webp" width="100%" alt="镜头推向琴槌侧面的红色轴心，进入机械表齿轮后再拉远至整块表"></a><br><b>琴槌 → 机芯</b><br>回到手表的入口藏在琴槌侧面。把那颗红色轴心放大，下一镜的齿轮就能接住视线。</td>
</tr>
</table>

## 02　同一辆车，两个世界

**《尼伯龙根·雨夜》 · V11**　先让人跟着尾灯走。等镜头撤远，车还在原来的路上，天上却多了一座城。

<p align="center">
<a href="examples/rain-taxi.gif"><img src="examples/preview/rain-taxi.webp" width="49%" alt="雨夜低机位跟拍红色出租车，霓虹沿湿路面掠过"></a>
<a href="examples/inverted-city.gif"><img src="examples/preview/inverted-city.webp" width="49%" alt="从出租车尾灯拉远，桥面和头顶倒悬的城市同时出现"></a>
</p>

## 03　谁停下来，谁继续动

<table>
<tr>
<td width="32%"><a href="examples/ginkgo-glass.gif"><img src="examples/preview/ginkgo-glass.webp" alt="银杏叶触碰车窗，玻璃荡开涟漪，叶片悬停而另一列车从身后掠过" width="270"></a></td>
<td valign="middle">

**《等你一起走》 · 银杏穿窗 / 镜头预演**

我想让时间停在叶片穿过车窗的那一刻。

如果整幅画面一起停，观众很容易以为视频卡了。于是只让叶子悬在原地，玻璃上的涟漪继续向外走，旁边的列车照常飞驰。

这也是我做预演的原因。先确定观众能不能看懂这个动作，再决定要花多少时间去磨玻璃的反光和叶脉。

[看如何安排遮挡与运动](.agents/skills/make-cinematic-video/references/previs.md)

</td>
</tr>
</table>

<sub>以上 8 段均截自我的本地视频。页面使用轻量动态预览，点击每段可看对应的 GIF。预览和 GIF 均无声，已缩小尺寸和帧率，赛车拆解一段以 1.5 倍速展示。下载包不含原片工程、模型权重、音乐或第三方服务额度。</sub>

<a id="start"></a>

## 第一次使用

**最快的办法是直接打开下载后的项目。** 不会写代码也可以先从分镜和转场方案开始。

1. [下载 ZIP](https://github.com/WeihanChen000/cinematic-video-skill/archive/refs/heads/main.zip) 并解压。进入能看到 `README.md` 和 `examples` 的那层目录。
2. 在本地 Codex 中打开这个文件夹。两套技能已经放在项目的 `.agents/skills/` 下。这个目录可能被文件管理器隐藏。
3. 在 Codex CLI 或 IDE 输入 `$`，选择 `make-cinematic-video`。也可以用 `/skills` 检查列表。登录 Codex 后，先试下面这段，不需要额外的视频模型密钥、素材或渲染软件。

```text
$make-cinematic-video 我想做一个 6 秒横屏镜头。雨点落在咖啡杯里，
波纹慢慢变成正在旋转的黑胶唱片。先只做分镜，不联网、不渲染。
按秒写出画面、相机和声音。告诉我最容易穿帮的半秒在哪里，
再给一个只改这一处的备选方案。
```

拿到方案后，先看它有没有交代杯沿和唱片在画面里有多大、圆心在哪里、从哪一帧开始转。说得清楚，再让它做最难的两秒。

<details>
<summary><b>想装到已有项目，或者让所有项目都能用？</b></summary>

只复制完整的技能文件夹，保留里面的 `SKILL.md`、`agents`、`references` 和 `scripts`。主技能已经包含运镜流程，只装它就能开始。

| 使用范围 | 复制后应能找到这个文件 |
| --- | --- |
| 一个项目 | `<你的项目>/.agents/skills/make-cinematic-video/SKILL.md` |
| Windows 当前用户 | `%USERPROFILE%\.agents\skills\make-cinematic-video\SKILL.md` |
| macOS / Linux 当前用户 | `~/.agents/skills/make-cinematic-video/SKILL.md` |

也可以把下面整句交给能读取 GitHub 的 Codex。

```text
$skill-installer 请从 https://github.com/WeihanChen000/cinematic-video-skill/tree/main/.agents/skills/make-cinematic-video 安装主技能。若已有同名版本，先列出路径和差异，不要覆盖。
```

如果只需要运镜，把末尾目录换成 `design-camera-motion`。手动安装后若列表没更新，检查有没有多套一层目录、同名旧版或禁用配置，再从目标目录新开会话。更新前先备份自己改过的文件。[Codex 官方使用说明](https://developers.openai.com/codex/skills/)

</details>

<details>
<summary><b>用 Git 获取或更新</b></summary>

```bash
git clone https://github.com/WeihanChen000/cinematic-video-skill.git
cd cinematic-video-skill
```

在这个目录启动 Codex。后续先用 `git status` 检查本地修改，干净时可以运行 `git pull --ff-only`。复制到其他项目的技能需要单独更新。自己的视频和工程请放在独立工作目录，避免误提交到公开仓库。

</details>

<a id="prompts"></a>

## 从想法到返修，怎么和 Codex 说

| 你现在要做什么 | 选哪个 |
| --- | --- |
| 只有想法，想做分镜、试镜、剪辑、合成或返修 | [`$make-cinematic-video`](.agents/skills/make-cinematic-video/SKILL.md) |
| 已有故事，只想解决机位、走位、遮挡或起落幅 | [`$design-camera-motion`](.agents/skills/design-camera-motion/SKILL.md) |

只想解决一个问题，可以直接看[怎么选光](.agents/skills/make-cinematic-video/references/lighting.md)、[分段提示词怎么接](.agents/skills/make-cinematic-video/references/prompts.md)、[标题字怎么排](.agents/skills/make-cinematic-video/references/shotcraft.md#标题字与动态海报)，或[用自己的选题表和配乐](docs/workshop.md#local-references)。

**手上只有一个想法时**，把下面第一句换成你自己最想拍的画面。

~~~text
$make-cinematic-video 我想拍一场雨。雨停了，路面上的霓虹倒影里游过一条鱼。
镜头退开，才发现这里是深夜便利店的鱼缸。
先写短剧本，做一段能看清这个变化的低清 Demo。自己看完，告诉我
哪一刻最容易穿帮、你推荐怎么改、会损失什么。等我选完再试下一版。
先用本地工具，不上传素材，不调用付费服务。
~~~

选好方向后，可以接着说「这版感觉对了。按制作难点列分阶段计划，每阶段告诉我能看到什么、怎么判断有没有做好。先只给计划。」

下面这组提示词假设你手上已有两段素材。把片名、帧率和要保留的细节换成自己的。只想先体验的读者可以跳到[无素材练习](docs/workshop.md)。

**第一轮 · 只试最容易失败的动作**

```text
$make-cinematic-video 我把两个 24 fps 镜头放在素材目录里，A 是海面，B 是钢琴。
请先核对实际帧率，找能接上的反光。各取接缝前后 1 秒，做两个低清版本。
A 版直接匹配剪辑，B 版只多留一圈逐渐变小的水纹。总时长和音乐落点保持一致。
缺素材先说明。别改原片，不上传素材，不调用付费服务。
```

**第二轮 · 保住满意的地方**

```text
$make-cinematic-video 保留 B 版的水纹、色调和琴键出现的时刻。
我觉得反光在钢琴出现前突然向右跳了。先给我接缝前后各 6 帧的对照，
找到最早跳动的帧。这轮只修横向位置，再给我同一时段的新旧并排版。
```

**第三轮 · 放回整片看**

```text
$make-cinematic-video 把通过的转场放回整片，另存新版本。
先静音看视线有没有断，再听音乐重拍和尾音，最后合起来看。
给我成片、还没解决的问题和下一轮能接着改的记录。
没有实际试听或看过的地方直接标明。
```

**只需要运镜时**

```text
$design-camera-motion 竖屏 5 秒，观众先看到空走廊。
相机横移，第 2 秒才从柱子后看到等车的人，最后画面右侧留出空位。
给我机位、主体走位、遮挡检查和一段能直接使用的提示词。
```

## 在自己的电脑上试一次

在仓库根目录执行下面这条命令。只用 Python 3.10+ 标准库，macOS 或 Linux 可将 `python` 改成 `python3`。

```bash
python examples/try_camera.py
```

脚本会在 `demo-output` 的新子目录里生成两份相机方案、逐帧轨迹和 CSV 报告。两版镜头都长 5 秒，24 fps。A 版第 24 帧看见人物面部中心，B 版第 48 帧才看见。**中心点露出和观众认出一张脸之间还有时间差。** 下一步可以用 Blender 看实际画面。

[跟着实操指南导出 5 秒 MP4 →](docs/workshop.md)　·　[查看脚本与依赖 →](docs/workshop.md#tools)　·　[复制一份返修记录 →](docs/iteration.md)

## 使用边界与后续更新

- **分镜和提示词**可以直接从文字开始。**真正导出视频**要有素材或可生成的场景，还需要相应的本地工具、磁盘和算力。画面效果取决于模型、资产、灯光、动作和你的取舍。
- 已经剪平的 MP4 很难单独修改被遮住的物体。需要换角度、重做手部接触或改变反射时，尽量保留源工程、分层和相机数据。
- 即梦、可灵等外部服务是可选路线，账号、可用模型、费用和素材上传权限由你掌握。使用别人的音乐、肖像和素材前，请先确认授权。
- **我会持续跟进、优化和更新这套 Skill。** 每次做新片，先保留旧版，再用同一段画面比较修改效果。有效的做法和失效条件都会记下来。欢迎在 [Issues](https://github.com/WeihanChen000/cinematic-video-skill/issues) 里附上可公开的短片、时间码和你想保住的细节。

<p align="center"><a href="https://github.com/WeihanChen000/cinematic-video-skill/archive/refs/heads/main.zip"><b>下载完整项目</b></a>　·　<a href="https://github.com/WeihanChen000/cinematic-video-skill/commits/main/">查看提交明细</a>　·　<a href=".agents/skills/make-cinematic-video/references/updates.md">完整更新记录</a></p>
