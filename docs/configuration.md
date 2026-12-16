# 配置指南

[返回首页](../README.md) · [示例](../examples/README.md) · [常见问题](faq.md)

在仓库根目录将 `config.json` 复制为 `config.local.json`，编辑副本。`python run.py` 优先读取它，`python run.py --config examples/replace.json` 则只读取指定配置。JSON 请保存为 UTF-8，允许带 BOM，不能写行内注释。Windows 路径可用正斜杠，如 `"D:/车牌/底图"`。

## 任务

| 字段 | 仓库模板值 | 使用方法 |
|---|---|---|
| `mode` | `replace` | `render` 生成正面图，`replace` 替换照片 |
| `input` | `input` | 替换时指定单张照片、递归照片目录或四角 JSONL。支持 CCPD 文件名中的坐标 |
| `output` | `outputs/replaced` | 新任务使用空目录。路径相对配置文件，也可用绝对路径 |
| `count` | 100 | 整图张数。多牌模式下裁剪张数会更多 |
| `plate_type` | `blue` | `blue`、`nev_small`、`nev_large`、`all` |
| `seed` | 42 | 随机种子。复现时保留输入、代码、字体和环境 |
| `format` | `png` | `jpg` 可减小文件，整图会重编码。`jpeg_quality` 默认为 96 |

## 牌型比例与省份

正面生成和照片替换都支持以下字段。要直接体验，可运行 `python run.py --config examples/custom.json`。[完整配置](../examples/custom.json)使用两张合成底图和随附字库。

```json
{
  "plate_type": "all",
  "plate_mix": {"blue": 60, "nev_small": 30, "nev_large": 10},
  "provinces": "苏浙沪"
}
```

- `plate_mix` 使用合计 100 的非负整数百分比，省略的牌型按 0 处理。需要单一牌型时，删除 `plate_mix`，将 `plate_type` 设为具体牌型。使用 `all` 且省略比例时，默认分配为 40%、45%、15%。
- 配额以**车牌块数**计算，`count` 仍是整图张数。不足一块的部分按余数从大到小分配，相同时依次优先蓝牌、小型新能源、大型新能源。例如 7 张图里有 3 张双牌和 4 张单牌，共 10 块牌，上例就分配 6、3、1 块。
- `provinces` 是不重复的简称字符串。示例中每地生成 3 或 4 块，省略时使用全部 31 个简称。它只影响生成的号码，不会按原车所在地筛选底图。
- 替换需要相应颜色的合格底图。只需要绿牌时可用 `"plate_mix": {"nev_small": 75, "nev_large": 25}`。如同时存在未选中的车牌，请在训练前检查是否漏标。

## 增强方式

```json
{
  "augment": true,
  "augment_families": ["blur", "noise"],
  "augment_count": [1, 1]
}
```

这段配置为每块牌选择模糊或噪声中的一种。可选操作有 `blur` 模糊、`exposure` 亮度或对比度变化、`shadow` 局部明暗、`noise` 噪声、`jpeg` 压缩和 `weather` 褪色或轻微污渍。

省略 `augment` 时，正面图默认关闭增强，替换默认开启。仓库模板显式写了 `true`，如需干净的正面图，请设为 `false`。省略操作列表时可选全部六类。`augment_count` 表示每块牌的最少和最多操作数，默认 `[0, 3]`，随机抽取且不重复，最多取可选种类数。替换时只增强牌面，`summary.json` 中的 `augmentation_families` 记录每种操作的次数。

## 字体

仓库根目录的 `config.json` 和四个示例都会按牌型选字。蓝牌使用 [CN License A](https://eric.swiftzer.net/fonts/cn-license/)，两种新能源牌使用由 [leijd 的新能源字模](https://github.com/Pengfei8324/chinese_license_plate_generator/tree/df4757f99e63d7180a59d6c2633f466a339b500b/font_model)转换的 RCG NEV。字体文件随源码提供，无需安装到系统。正面生成和照片替换共用字位，排版参考 [GA 36-2018 图 1、图 7 和图 8](https://upload.wikimedia.org/wikipedia/commons/0/00/GA_36-2018.pdf#page=11)。

| 字段 | 用途 | 根目录 `config.json` 中的路径 |
|---|---|---|
| `fonts.han` | 蓝牌省份简称 | `examples/fonts/CNLicense-A.otf` |
| `fonts.latin` | 蓝牌字母和数字 | `examples/fonts/CNLicense-A.otf` |
| `fonts.nev` | 小型、大型新能源牌的全部字符 | `examples/fonts/RCG-NEV.otf` |
| `fonts.preview` | 审图页的中文标题 | `examples/fonts/RCGDemo.otf` |

`python run.py` 优先读取 `config.local.json`。沿用旧配置时，在 `fonts` 里增加 `nev` 即可启用新能源专用字形。省略 `nev` 时，新能源牌沿用 `han` 和 `latin`。两种写法都支持正面生成、保留材质和整牌重绘。

下例适用于根目录的配置。相对路径从**配置文件所在目录**计算。在 `examples/` 下的配置中省去路径开头的 `examples/`。

```json
{
  "fonts": {
    "han": "examples/fonts/CNLicense-A.otf",
    "latin": "examples/fonts/CNLicense-A.otf",
    "nev": "examples/fonts/RCG-NEV.otf",
    "preview": "examples/fonts/RCGDemo.otf"
  }
}
```

使用自备字体时，`nev` 文件需覆盖省份简称、字母和数字。TTC 字体集合还需选择从零开始的字面编号，例如 `"preview": {"path": "assets/fonts/preview.ttc", "index": 2}`。Linux 上可用 `fc-match -f '%{file} %{index}' 'Noto Sans CJK SC'` 查询标题字体的路径与编号。

## 仅用于照片替换

| 字段 | 默认行为 | 可调项 |
|---|---|---|
| `targets` | `single` | 先筛选颜色，再选原始高度最大的合格车牌。`all` 替换所有匹配且互不重叠的合格目标 |
| `render_mode` | `material` | 擦除旧字并保留材质。`full` 重绘整牌，按场景匹配光照，仍需合格的几何与颜色 |
| `export_crops` | `true` | 输出 OCR 裁剪。裁剪取自保存后的图像 |
| `generate_report` | `false` | 生成 `review/index.html`，每个省份和牌型组合抽取一个结果 |
| `min_plate_height` | 32 | 以编码图像的像素计，两侧高度均须达标 |
| `confidence` | 0.75 | 自动检测的最低候选置信度。只有框、缺少可靠四角的目标会被排除 |
| `reuse_blue` / `reuse_green` | `"auto"` | 可设为正整数限制每张底图使用次数。多牌图内包含蓝牌时使用蓝牌限制 |
| `workers` | 2 | 支持 1–12 个替换进程，内存紧张时先用 1 |
| `resume` | `false` | 替换过程中断后保持原配置与原文件，只将此项改为 `true`。正面生成需换新目录重跑 |

默认检测使用 HyperLPR。`models.yolo_hints` 开启额外的候选框提示，`models.e3_ocr` 只在显式要求 OCR 时启用辅助读数。两项默认关闭。可用 `rcg detect --ocr --input examples/input --out outputs/detected.jsonl` 查看候选及回读值。回读结果不能替代人工标签。

## 号码规则

| 牌型 | 省份与机关字母之后的部分 |
|---|---|
| `blue` | 5 位字母或数字，最多 2 个字母 |
| `nev_small` | `ABCDEFGHJK` 中一位，随后 1 位字母或数字、4 位数字 |
| `nev_large` | 5 位数字，末位为 D 或 F |

字母位排除 I、O。同批次号码不重复，所选省份、机关字母、小型新能源的第 3 位分别均衡抽样。程序不查询真实发牌记录。多牌同图时，目标数量与复用上限有可能无法同时满足配额。
