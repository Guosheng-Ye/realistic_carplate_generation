# 配置指南

[返回首页](../README.md) · [示例](../examples/README.md) · [常见问题](faq.md)

从仓库根目录复制 `cp config.json config.local.json` 后编辑本地文件。`python run.py` 优先读取它，`python run.py --config examples/replace.json` 则只读取指定配置。JSON 不允许行内注释。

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

## 字体

运行示例无需下载字体。`examples/fonts/RCGDemo.otf` 是开放许可的 Noto Sans CJK SC 子集，只含本项目所需的字符。专用字体需要自行准备。路径从**当前配置文件**所在目录计算，移动配置文件时注意调整路径。

| 字段 | 历史预览的字体 | 默认本地路径 |
|---|---|---|
| `fonts.han` | `车牌字体.ttf` | `assets/fonts/plate_han.ttf` |
| `fonts.latin` | `CNLicense-A_GA36.ttf` | `assets/fonts/plate_latin.ttf` |
| `fonts.preview` | 可选中文字体，供审图标题使用 | `assets/fonts/preview.ttc` |

普通字体可直接填写路径。TTC 字体集合可选从零开始的字面编号。以下是 Ubuntu 安装 Noto CJK 后的一种配置，实际编号可用 `fc-match -f '%{file} %{index}' 'Noto Sans CJK SC'` 查询。

```json
{
  "fonts": {
    "han": {"path": "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", "index": 2},
    "latin": "examples/fonts/RCGDemo.otf",
    "preview": "examples/fonts/RCGDemo.otf"
  }
}
```

## 仅用于照片替换

| 字段 | 默认行为 | 可调项 |
|---|---|---|
| `targets` | `single` | 先筛选颜色，再选原始高度最大的合格车牌。`all` 替换所有匹配且互不重叠的合格目标 |
| `render_mode` | `material` | 擦除旧字并保留材质。`full` 重绘整牌，按场景匹配光照，仍需合格的几何与颜色 |
| `augment` | `true` | 每块牌随机施加 0–3 种变化，包含模糊、曝光、阴影、噪声、局部 JPEG 和天气。设为 `false` 关闭 |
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

使用 31 个大陆省级简称。字母位排除 I、O。同批次号码不重复，省份、机关字母、小型新能源的第 3 位分别均衡抽样。程序不查询真实发牌记录。`all` 按牌数分配蓝牌 40%、小型新能源 45%、大型新能源 15%，余数用最大余数法分配。多牌同图时，目标数量与复用上限有可能无法同时满足配额。
