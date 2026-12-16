# Python API 与命令行

[项目首页](../README.md) · [可运行脚本](../examples/python_api.py) · [训练导出](export.md)

在安装了项目的环境运行 `python examples/python_api.py`。它读取一张有两块牌的合成输入，生成整图和裁剪，并导出 OCR 识别训练集。结果位于 `outputs/python_api/`。再次运行请换用空的输出目录。

## 从配置得到一张车牌

```python
from realistic_carplate_generation import api
from PIL import Image

cfg = api.configuration("examples/render.json")
bgr = api.render("苏E12345", "blue", seed=42, cfg=cfg)
Image.fromarray(bgr[:, :, ::-1]).save("plate.png")
```

`api.configuration(path)` 解析文件路径、字体和引擎参数。`input`、`output`、`count`、`workers`、`targets` 与 `resume` 属于任务参数，调用以下函数时显式传入。图像数组均为 OpenCV BGR。四角顺序为右下、左下、左上、右上。

## 批量替换

将下列代码保存为脚本后运行，进程池需要 `__main__` 入口。

```python
from realistic_carplate_generation import api

if __name__ == "__main__":
    cfg = api.configuration("examples/replace.json")
    index = api.prepare("examples/input", cfg=cfg)
    plan = api.plan(index, count=5, cfg=cfg, targets="single")
    result = api.generate(index, plan, "outputs/api_demo", cfg, workers=2)
    print(result["image_count"], result["unique_backgrounds"])
    print(api.export_dataset("outputs/api_demo", "outputs/api_yolo", "yolo"))
```

| 接口 | 用途 |
|---|---|
| `api.detect(image, ocr=False, cfg=cfg)` | 返回候选，部分候选可能只有检测框。开启 OCR 只提供诊断读数 |
| `api.rectify(image, quad, "blue")` | 返回矫正图、原始区域裁剪与坐标变换信息 |
| `api.prepare(input_path, output=None, cfg=cfg)` | 检测或导入已有四角并筛选底图，可将索引保存为 JSON |
| `api.plan(index, count, cfg, targets="single")` | 分配底图和号码，`count` 以整图计 |
| `api.generate(index, plan, output, cfg, workers=2, resume=False)` | 写盘、检查、按配置生成审图页 |
| `api.validate(output, cfg)` / `api.report(output, cfg)` | 在保留原始输入时复查替换结果或重新生成页面 |
| `api.export_dataset(dataset, output, format, val_ratio=0.2, seed=42)` | 从已生成数据复制训练样本并分组划分 |

## 等价的命令行用法

```bash
rcg render --config examples/render.json --text 苏E12345 --out outputs/one
rcg prepare --config examples/replace.json --input examples/input --out outputs/index.json
rcg plan --config examples/replace.json --index outputs/index.json --count 10 --out outputs/plan.json
rcg generate --config examples/replace.json --index outputs/index.json --count 10 --out outputs/batch
rcg validate --dataset outputs/batch
rcg report --dataset outputs/batch
```

`rcg render` 和 `rcg generate` 的显式参数优先于配置。`--out` 等命令行路径以当前工作目录为基准。指定 `--text` 时只生成一个号码，忽略随机配额和省份筛选，并从号码推断牌型，也可用 `--plate-type` 显式限定。

读取 [custom.json](../examples/custom.json) 可复用牌型比例、省份和增强配置。`api.render` 使用传入的增强设置，`api.plan` 按配置分配号码。如果希望保留干净的字形，可将 `cfg["augment"]` 设为 `False`，命令行对应 `--no-augment`。
