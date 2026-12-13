# FramePeak by Shotfoil

**离线对比两版视频。** FramePeak 对两版画面同步采样，按差异大小列出峰值。点击峰值，两条视频就会同步跳到对应画面。全程本地处理，不上传视频。

**[下载 FramePeak.html（2.32 MiB）](https://github.com/lateyoungcrypto/shotfoil/releases/download/v0.2.0/FramePeak.html)** · **[15 秒操作演示（MP4）](https://raw.githubusercontent.com/lateyoungcrypto/shotfoil/main/docs/FramePeak-by-Shotfoil-15s.mp4)** · [English](README.md) · [方法与操作](renderdiff/README.md)

用支持 H.264 的桌面版 Chrome 或 Edge 打开这个文件，不用安装或登录。

[![FramePeak 15 秒操作演示：分屏显示 B 版铜色星环穿过月面，差异峰值在第 40 帧。](docs/FramePeak-by-Shotfoil.webp)](https://raw.githubusercontent.com/lateyoungcrypto/shotfoil/main/docs/FramePeak-by-Shotfoil-15s.mp4)

- **先试内置样片。** 点「试看示例，找出变化帧」。本应被月球挡住的铜色星环穿到了前面，只持续了 5 帧。把分隔线拖过月面，再打开「差值图」，就能单独看到变化的那段弧线。
- **再看自己的片子。** 拖入两条构图一致、恒定帧率相同的视频，**手动选择实际帧率**（24、25、30、50 或 60 fps），再点「分析两版」。默认值是 24 fps，不会自动识别。

FramePeak 最多采样 720 个位置，长片可能漏掉短暂变化。峰值表示像素有差异，是否穿帮由你判断。[五帧样片说明](renderdiff/demo/README.md) · [下载源码 ZIP](https://github.com/lateyoungcrypto/shotfoil/archive/refs/heads/main.zip)（解压后打开 `renderdiff/index.html`）

## 制作镜头

[《潮汐星仪》MP4](explorer/orrery.mp4) · [看 C++ 源码](examples/tidal-orrery/main.cpp) · [智能体工作流](skills/shotfoil/SKILL.md) · [版本说明](docs/RELEASE_NOTES.md)

**挑风格，写分镜，改代码再拍一条。** Shotfoil 把本地风格浏览器和 C++ 渲染工具放在一起。先试试下面这段 6 秒原创短片，也可以接入 [C++ 3D Styles](https://github.com/petergpt/cpp-3d-styles) 的 630 种风格。

[![《潮汐星仪》双版本对照：左侧月球半径 0.185，右侧 0.115，右侧能看到更多后方星环。](docs/eclipse-ab.webp)](explorer/orrery.mp4)

《潮汐星仪》｜机位和时序不动，只改了 `MOON_RADIUS`。看冰蓝色星环在哪儿被月球挡住。

## 不装开发环境，先看一遍

[下载源码 ZIP](https://github.com/lateyoungcrypto/shotfoil/archive/refs/heads/main.zip)，解压后用浏览器打开 **`explorer/index.html`**。原创样片可离线观看，不用装 Python 或编译器。

如果你已从[发布页](https://github.com/lateyoungcrypto/shotfoil/releases)下载**完整离线包**，请打开 `OPEN.html`，并保留旁边的隐藏目录 `.rushes/`，里面有 630 种风格。

点右上角「中文」切换界面。在原创示例中点「对比」，拖动滑块查看第 36 帧的变化。选「制作导演单」写下镜头想法，选「运行命令」查看对应的命令行示例。

![Shotfoil 镜头风格台：潮汐星仪预览、镜头参数和时间切片](docs/explorer.png)

## 一条命令剪出第一版

用内置样片和[示例剪辑单](examples/eclipse-cut.json)直接出片，不用编译、下载风格库或从网页导出文件。需要 Python 3.10 或更高版本、ffprobe，以及支持 `libx264` 和字幕滤镜 `ass` 的 FFmpeg，无需安装 pip 依赖。在 `rushes.py` 所在目录运行：

```sh
python3 rushes.py cut examples/eclipse-cut.json --plate explorer/orrery.mp4 --out take-01
```

打开 **`take-01/cut.mp4`**。这条 6 秒无声短片开头有「HIGH WATER」字幕，2 秒时画面淡黑，最后出现「EBB」。每次重跑请换一个新输出目录。

### 自己调整节奏

打开 `explorer/index.html`，选「编辑节奏」。选择 **6 秒、16:9**，勾选 **倒序取材**，把第二段的转场改为「淡入淡出」。点「下载 plan.json」，把最新下载的文件命名为 `plan.json`，放在 `rushes.py` 旁边，不要放进 `explorer/`。在 `rushes.py` 所在目录运行：

```sh
python3 rushes.py cut plan.json --plate explorer/orrery.mp4 --out edit-01
```

播放 `edit-01/cut.mp4` 看自己的版本。去掉 `--plate explorer/orrery.mp4`，只用 Python 就能导出剪辑单、剪辑列表和字幕，不会生成视频。[剪辑说明](docs/MOTION.md)

## 改 C++，再拍一条

这一步请用 Linux、macOS 或 WSL2，并在上述工具之外准备支持 C++20 的 `g++` 或 `clang++`。

```sh
python3 rushes.py doctor
python3 rushes.py render demo --out take-a.mp4
python3 rushes.py extract demo study-demo
```

打开 `study-demo/src/main.cpp`，只改这一行：

```diff
-constexpr float MOON_RADIUS = 0.185f;
+constexpr float MOON_RADIUS = 0.115f;
```

```sh
python3 study-demo/render.py --out take-b.mp4
```

把两条片子都停在 **1.5 秒**（从 0 编号的第 36 帧）对比。默认输出 960 × 540 的无声 H.264 MP4，24 fps，共 144 帧。只想确认工具能跑通，可以给渲染命令加 `--width 320 --frames 3`。每次请用新的输出名。

## 使用完整风格库

```sh
python3 rushes.py install
python3 rushes.py browse
```

已有完整离线包可跳过下载。`install` 会从 GitHub 下载约 53 MB 的[指定版本的上游仓库](https://github.com/petergpt/cpp-3d-styles/tree/839fc738a85513fc7bd14fb36076029e3d6ac89f)，并对选用的文件进行 SHA-256 校验。**已有本地库？** 用 `python3 rushes.py init --source "/path/to/cpp-3d-styles"` 替代 `install`，路径换成本地仓库目录。

这个版本有 **630 份配方、630 张静帧，630 个编号均能找到 C++ 源码**。部分风格共用源码。另有 16 个备选实例，预先渲染好的 MP4 只有 **2 条**（编号 113、503）。其余风格可自行渲染。

| 试一条命令 | 看什么 |
| --- | --- |
| `python3 rushes.py browse 503` | 点击播放，观察湿路面的倒影。 |
| `python3 rushes.py extract 9 alt-glass --second` | 提取玻璃风格的备选实例，原库不变。 |
| `python3 rushes.py search "water" --limit 4` | 比较同一关键词下的不同画法。 |

想把 510 号风格改成竖屏？先写三段动作：

```sh
python3 rushes.py search "数字雨"
python3 rushes.py show 510
python3 rushes.py plan 510 --seconds 12 --aspect 9:16 \
  --story "数字雨落进海湾 → 一条玻璃鳐翻身 → 尾波打乱最后一排数字" --out bay.md
python3 rushes.py extract 510 study-510
```

打开 `bay.md`，能看到三段动作各占哪些帧、竖屏构图建议和改代码的起点。这份 12 秒竖屏计划**不会自动改写** 6 秒横屏渲染器。可把 510 换成其他有效编号，或用 `python3 rushes.py search --second` 查找有备选实例的风格。

**运行前先审阅导入的 C++。** 渲染会以你的权限编译并执行本地代码，没有沙箱隔离。确认信任后，运行 `python3 study-510/render.py --out my-edit.mp4`。如果想从已审阅的原库直接渲染，可用 `python3 rushes.py render 510 --trust-source --out original.mp4`。

## 来源

[Shotfoil 许可](LICENSE) · [文件溯源](docs/PROVENANCE.md) · [测试范围与复现](docs/VERIFY.md)

Shotfoil 是独立制作的配套工具。《潮汐星仪》为本项目原创，选装的 **C++ 3D Styles** 风格库来自 petergpt 及贡献者（© 2026）。分发上游材料时请保留[上游 MIT 声明](LICENSE.petergpt)，并核对[适用范围及排除项](https://github.com/petergpt/cpp-3d-styles/blob/839fc738a85513fc7bd14fb36076029e3d6ac89f/README.md#licence)。
