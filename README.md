# Realistic Carplate Generation · 中国车牌合成

[English](README_EN.md) · [示例](examples/README.md) · [配置](docs/configuration.md) · [训练标签](docs/dataset_format.md) · [排错](docs/faq.md) · [更新记录](CHANGELOG.md)

用 CPU 在车辆照片中批量替换中国车牌号码，保留原牌的透视、光照和材质。也可以直接生成正面车牌。输出整图、四角坐标、UTF-8 号码标签和矫正后的 OCR 图片。

| 蓝牌 | 小型新能源 | 大型新能源 |
|:---:|:---:|:---:|
| [![蓝牌 浙X026QH](examples/preview/blue.png)](examples/preview/blue.png) | [![小型新能源 贵ZCX2271](examples/preview/nev_small.png)](examples/preview/nev_small.png) | [![大型新能源 藏A33320F](examples/preview/nev_large.png)](examples/preview/nev_large.png) |

以上图片来自[正面生成示例](#生成-5-张正面车牌)。蓝牌用 CN License A，两种新能源牌用 RCG NEV。点击图片可放大，或查看[号码替换效果](examples/overview.jpg)和[实拍对照](#更多效果预览)。

## 快速开始

使用 **Python 3.11 或 3.12**，无需 GPU。源码包含车牌字体、合成底图和检测模型。可从 [Releases](https://github.com/Guosheng-Ye/realistic_carplate_generation/releases/latest) 下载 **Source code (zip)** 并解压，或用 Git 获取源码。

```bash
git clone https://github.com/Guosheng-Ye/realistic_carplate_generation.git
cd realistic_carplate_generation
```

进入包含 `run.py` 的目录，选择对应系统的安装命令。下文以 Python 3.12 为例。

**Linux x86_64 或 macOS 14 及以上（Apple 芯片）**

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[detection]'
```

**Windows x64（PowerShell）**

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
$env:PYTHONUTF8 = "1"
python -m pip install -e ".[detection]"
```

使用 3.11 时，将上面的版本号换成 3.11。仅生成正面图可以改用 `python -m pip install -e .`。遇到脚本限制或安装问题时查看[常见问题](docs/faq.md)。

### 生成 5 张正面车牌

```bash
python run.py --config examples/render.json
```

打开 `outputs/render/images/`，可看到 2 张蓝牌、2 张小型新能源、1 张大型新能源。号码保存在 `outputs/render/labels.jsonl`。

想看同一组数字在两种牌型上的字形差异，可以指定号码生成。[查看字形对照](examples/README.md#用相同数字对比字形)

```bash
rcg render --config examples/render.json --text 京A12345 --out outputs/blue
rcg render --config examples/render.json --text 京AD12345 --out outputs/green
```

### 自动检测并替换

```bash
python run.py --config examples/replace.json
```

程序复用两张合成底图，输出 5 张整图和 5 张 OCR 裁剪。用浏览器打开 **`outputs/replace/review/index.html`**，点击对照图查看整张合成图。[直接查看这次示例的预期效果](examples/overview.jpg)。

### 在一张图中替换两块车牌

```bash
python run.py --config examples/replace_multi.json
```

示例使用[已知四角](examples/two-plates.jsonl)，输出 2 张整图、4 张 OCR 裁剪。读取 `outputs/replace_multi/annotations.jsonl` 中的 `plates` 数组。

### 按地区和牌型生成

```bash
python run.py --config examples/custom.json
```

[此配置](examples/custom.json)只生成苏、浙、沪三地的号码。10 张图中有 6 张蓝牌、3 张小型新能源和 1 张大型新能源，每块牌随机添加模糊或噪声。打开 `outputs/custom/review/index.html` 查看对比。[预览效果](examples/preview/custom.jpg) · [修改比例与增强方式](docs/configuration.md#牌型比例与省份)

四个示例使用独立的输出目录。重复运行时可另选目录，例如 `rcg generate --config examples/custom.json --out outputs/custom2`。

## 换成自己的照片

1. 在仓库根目录新建 `input/`，将 `config.json` 复制为 `config.local.json`。
2. 把 JPG、JPEG 或 PNG 照片放入 `input/`。子目录会一并读取，建议先放几张清晰、完整的单牌照片。
3. 修改 `config.local.json`。先把 `count` 改为 5，按下表选 `plate_type`。建议设 `"generate_report": true` 方便审图。
4. 新配置会按牌型选择字体。沿用旧版 `config.local.json` 时，可复制 `config.json` 中的 `fonts` 段，或只增加[新能源字体](docs/configuration.md#字体)。
5. 执行 `python run.py`。它优先读取 `config.local.json`。任务路径相对配置文件解析。

| 原牌 | `plate_type` | 输出 |
|---|---|---|
| 蓝牌 | `blue` | 蓝底白字，7 位 |
| 绿牌 | `nev_small` | 白绿渐变，8 位 |
| 绿牌 | `nev_large` | 黄绿双拼，8 位 |
| 同时有蓝牌和绿牌 | `all` | 默认按 40% / 45% / 15% 分配，可用 `plate_mix` 调整 |

默认保留拍摄材质。生成小型新能源时，程序会对检测到黄色左侧面板的原牌自动重绘。强反光、偏色等情况需人工检查。使用 `"render_mode": "full"` 可统一重绘整块牌面。

## 导出训练数据

完成自动替换示例后，可用下列命令分别导出 PaddleOCR 识别数据和 YOLO 四角数据。训练集与验证集按底图分组，每份导出包含图片副本。

```bash
rcg export --dataset outputs/replace --format paddle-rec --out outputs/ocr
rcg export --dataset outputs/replace --format yolo-pose --out outputs/corners
```

[四种训练格式及划分规则](docs/export.md) · [Python API 和命令行](docs/python_api.md) · [进程数与内存选择](docs/performance.md)

## 如何使用结果

| 你想做的事 | 从哪里开始 |
|---|---|
| 训练 OCR | [读取 `crops/labels.jsonl`](docs/dataset_format.md)，图片路径相对 `crops/` |
| 训练检测或四角定位 | `annotations.jsonl` 每张整图一行。仅标注已替换的目标，训练前检查其他可见车牌 |
| 核对外观与标签 | `"generate_report": true` 或 `rcg report --dataset outputs/replace` |
| 调整底图复用、增强、批量和断点续跑 | [配置说明](docs/configuration.md) |
| 处理未检出、字体缺字、四角方向问题 | [常见问题](docs/faq.md) |

**训练注意事项**　同一底图可能生成多个号码。建议按原图、车辆或采集序列划分训练集与验证集。默认每图只替换一块合格车牌，工具无法保证所有原号码都被移除。自动检查覆盖文件、几何和分布，合成质量及 OCR 精度仍需独立评估。

## 更多效果预览

<details>
<summary>展开 9 组整车、局部车牌和多省份对照</summary>


### 真实车辆场景：原图与合成图

**左侧为原始车辆照片，右侧为合成照片。** 下方是透视矫正后的车牌。这组历史图片保留了当时的字形，当前示例见[正面图与替换预览](examples/README.md)。

**蓝牌场景**

| 样例 1 | 样例 2 | 样例 3 |
|:---:|:---:|:---:|
| [![蓝牌整车对比1](assets/readme/scene_comparison_blue_01.jpg)](assets/readme/scene_comparison_blue_01.jpg) | [![蓝牌整车对比2](assets/readme/scene_comparison_blue_02.jpg)](assets/readme/scene_comparison_blue_02.jpg) | [![蓝牌整车对比3](assets/readme/scene_comparison_blue_03.jpg)](assets/readme/scene_comparison_blue_03.jpg) |

**小型新能源场景**

| 样例 1 | 样例 2 | 样例 3 |
|:---:|:---:|:---:|
| [![小型新能源整车对比1](assets/readme/scene_comparison_nev_small_01.jpg)](assets/readme/scene_comparison_nev_small_01.jpg) | [![小型新能源整车对比2](assets/readme/scene_comparison_nev_small_02.jpg)](assets/readme/scene_comparison_nev_small_02.jpg) | [![小型新能源整车对比3](assets/readme/scene_comparison_nev_small_03.jpg)](assets/readme/scene_comparison_nev_small_03.jpg) |

**大型新能源牌型（黄绿模板）**

| 样例 1 | 样例 2 | 样例 3 |
|:---:|:---:|:---:|
| [![大型新能源整车对比1](assets/readme/scene_comparison_nev_large_01.jpg)](assets/readme/scene_comparison_nev_large_01.jpg) | [![大型新能源整车对比2](assets/readme/scene_comparison_nev_large_02.jpg)](assets/readme/scene_comparison_nev_large_02.jpg) | [![大型新能源整车对比3](assets/readme/scene_comparison_nev_large_03.jpg)](assets/readme/scene_comparison_nev_large_03.jpg) |

### 车牌局部：原图与合成图

**左侧为原始车牌，右侧为替换号码后的合成结果。** 上三组来自 [CCPD](https://github.com/detectRecog/CCPD)，下三组来自 ODL，涵盖蓝牌、小型新能源和大型新能源。

![真实车牌原图与合成结果拼接对比](assets/readme/source_comparison.jpg)

### 多省份合成样例

![多省份真实底图车牌合成结果拼图](assets/readme/provinces.jpg)

</details>

## 模型与许可

检测模型已随仓库提供，默认使用 HyperLPR；YOLO 和 E3 为可选模型。

| 模型 | 来源与许可 |
|---|---|
| HyperLPR 检测、OCR | [固定上游版本](https://github.com/szad670401/HyperLPR/tree/58ad4ef736fec5289e8c8cb842e066e70c4672c3)，[Apache-2.0](assets/models/hyperlpr3/LICENSE.HyperLPR.txt)|
| YOLO26n 检测 | [Ultralytics 8.4.138](https://github.com/ultralytics/ultralytics/tree/v8.4.138)，[AGPL-3.0](assets/models/yolo/LICENSE.AGPL-3.0.txt)|
| E3 双头 OCR | 本项目训练权重，[Apache-2.0](assets/models/e3/LICENSE.Apache-2.0.txt) |

自有源码采用 [Apache-2.0](LICENSE)，第三方归属见 [NOTICE](NOTICE)。使用和再分发模型需遵循各自许可，YOLO 的 AGPL 对应源码要求仍然适用。

| 随附字体 | 来源与许可 |
|---|---|
| 蓝牌 · CN License A | [Eric Li](https://eric.swiftzer.net/fonts/cn-license/) 参照 GA 36-2007 的号牌字形制作，[SIL OFL 1.1](examples/fonts/OFL.txt) |
| 新能源 · RCG NEV | 由 [leijd 的新能源字模](https://github.com/Pengfei8324/chinese_license_plate_generator/tree/df4757f99e63d7180a59d6c2633f466a339b500b/font_model)转为矢量字体，[MIT](examples/fonts/MIT-NEV.txt) |
| 审图标题 · RCG Demo | [Noto Sans CJK SC](https://github.com/notofonts/noto-cjk/tree/main/Sans) 的改名子集，[SIL OFL 1.1](examples/fonts/OFL.txt) |

示例输入为合成图片。历史对照图含原车牌，来源图片的使用范围以原数据提供方条款为准。

[常见问题](docs/faq.md) · [版本记录](CHANGELOG.md)
