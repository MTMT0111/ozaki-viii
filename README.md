# OZAKI VIII

**A first-person anthology** · 62 seconds · 24 fps · 1920 × 864 · stereo

![从八个章节各抽取一帧的索引](OZAKI-VIII-Contact.jpg)

从峡谷激流进入云层，最后在水下抬头回望。影片使用八个独立的第一人称场景，靠视线、速度和声音串联动作。正片保留可跳转的英文章节，12 秒版将八段动作各压缩为 36 帧，另做剪辑和声音混合。

## 观看和编辑

在仓库的 **Releases → v5.0.0** 下载成品。正片为 `OZAKI-VIII-Film.mp4`，快剪为 `OZAKI-VIII-12s.mp4`。独立章节均带声音。将 `Blender-Scenes.zip` 解压至仓库根目录后，各镜头目录下会出现对应的工程。

| 起点 | 章节 | 动作与拍摄 | 工程目录 |
|---|---|---|---|
| 00:00 | Whitewater | 穿过松林峡谷，贴着翻滚的水舌冲下跌水 | [river](river) |
| 00:06 | Freefall | 等待跳灯转绿，离开飞机，穿云俯看礁湖，抬头看见翼伞充气 | [air](air) |
| 00:18 | The Sinkhole | 从标有深度的跳台进入垂直天坑，掠过岩壁和鸟群 | [abyss](abyss) |
| 00:27 | The Barrel | 切入卷浪，浪唇在头顶翻落，出口逐渐收窄 | [sea](sea) |
| 00:33 | Wingsuit | 沿着红砂岩狭缝飞行，穿出天然拱门 | [flight](flight) |
| 00:39 | The Couloir | 沿蓝调雪槽下滑，远处峡湾映出暖色天光 | [ski](ski) |
| 00:45 | Knife Edge | 沿固定绳攀上冰雪山脊，回头俯看风雪里的山谷 | [mountain](mountain) |
| 00:53 | The Plunge | 从海蚀崖跃出，掠过拱门，入海后透过气泡回望水面 | [coast](coast) |

## 制作方法

八个场景均用 Python 在 Blender 中建模、布光和制作相机动画，使用 Cycles 渲染。保留上一版的滑雪镜头。跳伞的飞机与翼伞、海岛为两个同步的 Blender 工程，跳水的水面上方与下方为两个连续工程，共十个文件。相机在机身和伞具两套局部坐标系间切换。直接打开单个文件只能看到对应的三维层，完整成片还需要运行合成脚本。

云雾、浪花、透光、水下光束、部分雪粉和镜头效果由 Python 与 GLSL 计算。配乐和环境声由 [score.py](score.py) 合成。全部镜头为原创计算机动画，未使用电影片段、游戏模型、实拍贴图或外部录音。翼伞采用形态键、受力褶皱和悬挂线动画，水面采用动态网格与程序化着色。运动以视觉表现为目标，未进行完整流固耦合求解。地貌、时间、落差和速度经过艺术化处理，请勿据此判断现实路线和运动条件。

## 从代码构建

使用干净的工作副本。制作环境为 Windows、Blender 5.2.3 LTS、NVIDIA OptiX、Python 3.12、ModernGL 桌面 OpenGL 上下文、带 libx264 的 FFmpeg 与 FFprobe。将 `blender`、`ffmpeg`、`ffprobe`、`curl` 加入 PATH。首次生成两个雪山镜头需要联网下载高程数据。准备充足空间保存中间帧。

```powershell
python -m pip install -r requirements.txt
python build.py --dry-run
python build.py
```

默认在各镜头目录生成工程和中间帧，在 `release/` 写入正片、快剪、索引图和八个独立视频。脚本会写入同名工程，并可跳过部分已有帧。修改镜头前请另存改过的工程，并在新的工作副本渲染，避免复用旧帧。单独重建某一组镜头可以运行以下命令。

```powershell
python build.py air coast
python build.py sound edit
```

第二条命令要求八段无声画面均已生成。下载的成品不需要运行这些脚本。验证脚本可单独使用。

```powershell
python verify.py release
blender -b --factory-startup --disable-autoexec --python-exit-code 2 -P verify_blends.py
```

第一条会读取正片、快剪和 Chapters 文件夹，检查章节顺序、时长、音轨和所有画面的解码。第二条打开解压后的十个工程，核对相机、关键物体、帧范围和外部依赖。滑雪段另有 [雪板贴地采样](ski/fit.json) 和 [板头遮挡检查](ski/visibility.json)。

## 地形与视觉研究

雪山远景采用 [Mapzen Terrain Tiles on AWS](https://registry.opendata.aws/terrain-tiles/) 的 Skadi 公开高程样本，覆盖珠峰区域 N27–28、E086–087 和挪威 N68E017。地貌经过旋转、插值、缩放及局部重塑。详见 [Terrain Tiles 署名说明](https://github.com/tilezen/joerd/blob/master/docs/attribution.md) 和 [数据来源](https://github.com/tilezen/joerd/blob/master/docs/data-sources.md)。

Norway terrain data © Kartverket. European relief uses Copernicus EU-DEM data and information funded by the European Union. SRTM and GMTED2010 courtesy of the U.S. Geological Survey. ETOPO1 courtesy of NOAA. Regional relief has been modified for this production.

画面研究包括 [翼伞配色与轮廓](https://www.performancedesigns.com/pd-creative-series)、[燕子洞](https://www.businessinsider.com/cave-of-swallows-mexico-2016-5)、[Teahupoʻo 浪管](https://gopro.com/de/at/news/five-epic-gopro-moments-from-teahupoo)、[珠峰登顶摄影](https://www.nationalgeographic.com/adventure/article/everest-2011-dave-hahn-on-the-summit-photos-eventually-we-had-the-top-to-ourselves-and-enjoyed-the-q) 和 [海崖跳水摄影](https://www.redbull.com/ph-en/galleries/red-bull-cliff-diving-polignano-a-mare-italy-final-day)。
