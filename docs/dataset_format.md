# 四角与训练标签

[配置指南](configuration.md) · [示例](../examples/README.md)

## 输入标注

将 `input` 设为 UTF-8 JSONL 文件，每行描述一张照片。`background` 可以写绝对路径或相对 **JSONL 所在目录** 的路径。`colour` 可用 `blue` 或 `green`。多牌场景用 [`plates` 数组](../examples/two-plates.jsonl)。

```json
{"background":"photo.jpg","quad":[[240,80],[40,80],[40,30],[240,30]],"colour":"blue"}
```

`quad` 按 **右下 → 左下 → 左上 → 右上** 排列。像素原点在左上角，横轴向右，纵轴向下。程序读取照片的编码像素，忽略 EXIF 旋转。若看图软件自动旋转了照片，请先将画面转正保存，再标注。

```text
     (40,30)  2 ────────────→ 3  (240,30)
              ↑              ↓
              │   苏E12345    │
              ↑              ↓
     (40,80)  1 ←──────────── 0  (240,80)
```

已有左上、右上、右下、左下顺时针标注时，可用 `quad = [points[i] for i in (2, 3, 0, 1)]` 重排。相反起点会让整图中的号码倒置，程序会拒绝此类目标。请一并核对原图、合成图和裁剪图。

## 输出文件

每行是一条 JSON 记录。`image` 相对对应标签文件所在目录。即使文件名相同，`crops/images/000001.png` 与 `images/000001.png` 也是不同的图片。

| 文件 | 适用任务 | 每行 |
|---|---|---|
| `labels.jsonl` | 正面图 | `image`、`text`、`plate_type` |
| `labels.jsonl` | 单牌替换 | 另含 `quad`、`background` |
| `annotations.jsonl` | 单牌和多牌替换 | `image`、`background`、`plates[]`，每个目标包含号码、牌型和四角 |
| `crops/labels.jsonl` | 启用裁剪的替换 | 每行一块牌，`quad` 在裁剪图坐标系中 |
| `audit.jsonl` | 替换 | `source_id` 和 `crops[]` 中的 `source_image`、`source_quad`、`target_id` 可用于追踪原图和目标 |

`targets=all` 仅写整图的 `annotations.jsonl` 和可选的裁剪标签。多牌裁剪按车牌编号，不应按文件名推断来源。默认正面图蓝牌 880 × 280，新能源 960 × 280。矫正裁剪分别为 440 × 140 和 480 × 140。

## 读取一张 OCR 图

在仓库根目录运行 `python run.py --config examples/replace.json` 后执行以下代码。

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

## 划分训练集与验证集

尽量在生成前按车辆、相邻帧或采集序列分组划分底图。对已经生成的数据，按 `source_id` 分组可把同一底图的所有衍生整图及其裁剪放在同一侧。不同文件可能仍包含同一辆车，请按业务数据补充分组。

`summary.json` 的 `unique_backgrounds` 和 `background_reuse_histogram` 表示使用的底图数和复用次数分布。自动检测可能漏掉其他牌，训练检测器前应补标或剔除不完整样本。分享时注意 `background`、`config.json`、索引中的本机路径以及审图页中的原始号码。
