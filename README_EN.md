# Realistic Carplate Generation

[简体中文](README.md) · [Examples](examples/README.md) · [Releases](https://github.com/Guosheng-Ye/realistic_carplate_generation/releases) · [Changelog](CHANGELOG.md)

Generate front-facing Chinese license plates or replace numbers in photographs while preserving perspective, lighting and surface texture. The CPU pipeline exports full images, UTF-8 labels, four corners and rectified OCR crops.

| Blue | Small new-energy vehicle | Large new-energy vehicle |
|:---:|:---:|:---:|
| [![Blue 浙X026QH](examples/preview/blue.png)](examples/preview/blue.png) | [![Small NEV 贵ZCX2271](examples/preview/nev_small.png)](examples/preview/nev_small.png) | [![Large NEV 藏A33320F](examples/preview/nev_large.png)](examples/preview/nev_large.png) |

These images come from `examples/render.json`. Blue plates use CN License A and both new-energy vehicle (NEV) types use RCG NEV. See the [replacement example](examples/overview.jpg) or the [historical photo comparisons](README.md#更多效果预览).

## Run the examples

Use **Python 3.11 or 3.12**. The examples run on CPU and include Chinese license plate fonts, ONNX models and synthetic inputs. Download and extract the [latest source ZIP](https://github.com/Guosheng-Ye/realistic_carplate_generation/releases/latest) or clone the repository.

```bash
git clone https://github.com/Guosheng-Ye/realistic_carplate_generation.git
cd realistic_carplate_generation
```

In the directory containing `run.py`, follow the steps for your platform. Replace 3.12 with 3.11 if needed.

**Linux x86_64 or macOS 14+ (Apple silicon)**

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[detection]'
```

**Windows x64 with PowerShell**

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
$env:PYTHONUTF8 = "1"
python -m pip install -e ".[detection]"
```

If script activation is restricted, use `.\.venv\Scripts\python.exe` and `.\.venv\Scripts\rcg.exe` directly.

**Generate images**

```bash
python run.py --config examples/render.json
python run.py --config examples/replace.json
python run.py --config examples/replace_multi.json
python run.py --config examples/custom.json
```

| Example | Result | Inspect |
|---|---|---|
| `render` | Five front views covering all three plate types | `outputs/render/images/` and `labels.jsonl` |
| `replace` | Five images and five crops from two synthetic inputs using automatic detection | Open `outputs/replace/review/index.html` and click a comparison to see the full frame |
| `replace_multi` | Two images and four crops from a two-plate scene with supplied corners | `outputs/replace_multi/annotations.jsonl` |
| [`custom`](examples/custom.json) | Six blue, three small NEV and one large NEV plates from three regions, with blur or noise | `outputs/custom/review/index.html` · [Preview](examples/preview/custom.jpg) |

To [compare the same digits](examples/README.md#用相同数字对比字形) on two plate types, run the following commands and look at the foot of the digit `1`.

```bash
rcg render --config examples/render.json --text 京A12345 --out outputs/blue
rcg render --config examples/render.json --text 京AD12345 --out outputs/green
```

Use a new, empty output directory for another run. For rendering only, `python -m pip install -e .` is enough. An independently built wheel needs external model assets for detection. Set `RCG_ASSETS_DIR` to the absolute path of the checkout's `assets` directory.

## Use your images

1. Create `input/` in the project root. Copy `config.json` to `config.local.json`.
2. Add JPG, JPEG or PNG files under `input/`. Choose clear, upright plates at least 32 pixels high.
3. The template selects the font by plate type. For an older root-level configuration, copy the `fonts` section from `config.json` or add `"nev": "examples/fonts/RCG-NEV.otf"` under `fonts`. When omitted, NEV plates reuse `fonts.han` and `fonts.latin`. Paths are relative to the configuration file.
4. Set `plate_type`, `count`, `output` and `"generate_report": true`. Run `python run.py`. To continue an interrupted replacement job, keep the original inputs and settings and set `"resume": true`.

Use `blue` for blue source plates and `nev_small` or `nev_large` for green ones. For small NEV targets a detected yellow left panel triggers a full redraw. Check colors under glare. `render_mode` accepts `material` or `full`. PNG preserves decoded pixels outside the edited polygons. JPEG recompresses the image.

### Control the mix and augmentation

- For `"plate_type": "all"`, the default mix is 40% blue, 45% small NEV and 15% large NEV. Set `"plate_mix": {"blue": 60, "nev_small": 30, "nev_large": 10}` to change it. Integer percentages must sum to 100. The mix counts individual plates even when an image contains several.
- Set `"provinces": "苏浙沪"` to distribute the first character evenly across Jiangsu, Zhejiang and Shanghai. Leave it out to use all 31 prefixes.
- Use `"augment": true` with `"augment_families": ["blur", "noise"]` and `"augment_count": [1, 1]` to apply one effect per plate. Other effects are `exposure`, `shadow`, `jpeg` and `weather`. The default range is zero to three distinct effects. Augmentation defaults to off for front views and on for replacement.

### Supply your own corners

Set `input` to a UTF-8 JSONL file. Paths in `background` are relative to the JSONL file. Use **bottom right, bottom left, top left, top right** in encoded image pixels before EXIF rotation. Reorder clockwise top-left-first data with indices `[2,3,0,1]`.

```json
{"background":"photo.jpg","quad":[[240,80],[40,80],[40,30],[240,30]],"colour":"blue"}
```

See the [multi-plate example](examples/two-plates.jsonl). The default replaces one matching plate per image. Set `targets` to `all` to process all qualified matching plates. Missed or filtered plates may remain visible and unlabelled.

### Read OCR data

```python
import json
from pathlib import Path
from PIL import Image

labels = Path("outputs/replace/crops/labels.jsonl")
with labels.open(encoding="utf-8") as stream:
    row = json.loads(next(stream))
with Image.open(labels.parent / row["image"]) as image:
    print(row["text"], row["plate_type"], image.size)
```

Use `annotations.jsonl` for full-frame data and `crops/labels.jsonl` for rectified crops. Group images derived from the same background, vehicle or sequence into the same training or validation split. Inspect full images before training. File checks do not measure OCR accuracy. Output metadata may contain absolute paths and review images show original numbers.

## Export training data

After the replacement example, choose an empty directory for each export.

```bash
rcg export --dataset outputs/replace --format paddle-rec --out outputs/ocr
rcg export --dataset outputs/replace --format paddle-det --out outputs/text-det
rcg export --dataset outputs/replace --format yolo --out outputs/yolo
rcg export --dataset outputs/replace --format yolo-pose --out outputs/corners
```

Exports include image copies. The default validation ratio is 0.2 by background group, with seed 42. A single group produces training data only. Add independent validation data before training. Paddle detection polygons and YOLO pose keypoints start at the top left and proceed clockwise. YOLO uses a single class, `plate`. Paddle recognition uses a 65-character dictionary.

See the [Python example](examples/python_api.py), [format reference](docs/export.md) and [worker and memory guide](docs/performance.md).

## Licenses

Project code uses [Apache-2.0](LICENSE). HyperLPR and E3 weights use Apache-2.0, while the optional YOLO26n weights use [AGPL-3.0](assets/models/yolo/LICENSE.AGPL-3.0.txt). See [model details](assets/models/provenance.json) and [NOTICE](NOTICE).

[CN License A](https://eric.swiftzer.net/fonts/cn-license/) for blue plates and RCG Demo for gallery captions are distributed under [SIL OFL 1.1](examples/fonts/OFL.txt). RCG Demo is a renamed subset of Noto Sans CJK SC. RCG NEV is a vector conversion of [leijd’s NEV glyphs](https://github.com/Pengfei8324/chinese_license_plate_generator/tree/df4757f99e63d7180a59d6c2633f466a339b500b/font_model), distributed under the [MIT license](examples/fonts/MIT-NEV.txt). Historical photo comparisons retain original numbers and source terms.
