# 导出训练集

在仓库根目录运行 `python run.py --config examples/replace.json` 后，选择需要的格式。导出只依赖现有图片和标签，无需原始照片、Paddle 或 PyTorch。

```bash
rcg export --dataset outputs/replace --format paddle-rec --out outputs/ocr
rcg export --dataset outputs/replace --format paddle-det --out outputs/text-det
rcg export --dataset outputs/replace --format yolo --out outputs/yolo
rcg export --dataset outputs/replace --format yolo-pose --out outputs/corners
```

| 格式 | 输出 | 坐标与标签 |
|---|---|---|
| `paddle-rec` | `images/`、`train.txt`、`val.txt`、`dict.txt` | 识别裁剪或正面图。每行相对图片路径、Tab、号码。字典固定为 31 个省级简称、24 个字母、10 个数字 |
| `paddle-det` | `images/`、`train.txt`、`val.txt` | 每行图片路径、Tab、JSON 数组。每块牌记录 `transcription` 和 `points`。四角是整块牌的边界，包含边框 |
| `yolo` | `images/{train,val}/`、`labels/{train,val}/`、`data.yaml` | 一类 `plate`，类别编号 0。每行一个目标，用归一化的中心横纵坐标与宽高表示外接矩形 |
| `yolo-pose` | 同 YOLO 检测 | 每行在检测框后附 4 对归一化坐标，`kpt_shape: [4, 2]` |

Paddle 检测和 YOLO 关键点均从左上开始，按左上、右上、右下、左下排列。每块车牌都在同一张整图对应的标注里。Paddle 检测使用整数像素。原生 JSONL 的起点为右下，导出时已重排。只有实际替换的车牌有标签，请检查遗漏及画面中的其他车牌。

## 数据划分与迁移

- `--val-ratio 0.2 --seed 42` 是默认参数。替换结果按 `background` 分组，正面生成按图片分组。非零比例且至少两组时，训练和验证各保留至少一组。分组后图片数量比例可能不同于目标比例。
- 两张底图的示例仅演示目录格式。请使用足够多的独立底图，按采集序列或车辆排除近似重复，并检查训练集与验证集的类别分布。
- 只有一组底图或指定 `--val-ratio 0` 时，输出仅包含训练集并给出提示。请在启动需要验证集的训练器前补充独立验证数据和配置。
- 正面图使用 `rcg export --dataset outputs/render --format paddle-rec --out outputs/front-rec`。若输入是照片替换根目录，识别导出自动读取 `crops/`，缺少裁剪时会提示重新启用 `export_crops`。
- 图片复制到新目录，导出的训练标签不包含原图绝对路径。YOLO 建议使用 `data.yaml` 的绝对路径。Paddle 训练请设置正确的数据目录和字典，微调预训练模型时先核对已有字典、识别头及类别顺序。

## 兼容性

格式参考 [PaddleX 文字检测和识别](https://paddlepaddle.github.io/PaddleX/main/en/data_annotations/ocr_modules/text_detection_recognition.html)、[Ultralytics 检测](https://docs.ultralytics.com/datasets/detect/)和[关键点](https://docs.ultralytics.com/datasets/pose/)说明。示例输出已用 PaddleX 3.8.0 的数据检查函数和 Ultralytics 8.4.138 的数据加载器读取。该检查不涉及模型训练或准确率测量。
