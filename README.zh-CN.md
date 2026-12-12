# Fuji III · 程序化红富士

[English](README.md) · [精细版 GLB](models/fuji.glb) · [轻量版 GLB](models/fuji-lite.glb) · [旋转动图](preview/turntable.gif)

![苹果棚拍渲染](preview/fuji.jpg)

从果身轮廓到叶脉、木质纤维和果底干萼，都由 Python 脚本生成。果皮用多层噪声模拟深浅不同的色带、果锈与果点，粗糙度随位置变化。

| 版本 | 三角面 | 果皮颜色贴图 | 文件大小 |
| --- | ---: | ---: | ---: |
| 精细版 | 251,682 | 4096 × 2304 | 10.81 MB |
| 轻量版 | 21,950 | 2048 × 1152 | 1.59 MB |

两版果身直径约 8 厘米，都内嵌贴图。轻量版降低了曲面采样密度，近看叶缘和果梗会有些简化。GLB 只包含静态模型，各部件之间有交叠，适合渲染和展示。

## 生成模型

测试环境为 Python 3.12 和 Blender 4.3.2。在项目根目录用系统 Python 执行以下命令。脚本会调用 Blender，并覆盖同名生成文件。

```sh
python -m pip install -r requirements.txt
python build.py
python tests/verify.py
```

如果命令行找不到 Blender，在构建命令后加上 `--blender "Blender 可执行文件的完整路径"`。生成 5120 × 2880 的果皮贴图需要数 GB 可用内存。

- 打开 `build/Fuji-III.blend` 可编辑模型、材质、灯光和相机。所有贴图均已打包。播放第 1 到 240 帧即可看到 8 秒一圈的旋转动画。
- `models/` 下会生成两份 GLB。随机种子已固定，Blender 导出的三角面排列顺序可能随运行变化。
- 运行 `python build.py --render` 可额外生成 `preview/fuji.png`。快速预览可再加 `--width 800 --samples 24`。本页的 JPEG 和动图单独导出，动图采用实时着色，高光与 Cycles 静帧略有差异。

![苹果旋转展示](preview/turntable.gif)
