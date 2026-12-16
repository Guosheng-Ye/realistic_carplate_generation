# 更新记录

## v1.2.2 · 2026-12-16

- 蓝牌继续使用 CN License A，小型和大型新能源改用 RCG NEV，分别排布省份简称、字母和数字。[查看三类车牌](examples/README.md#正面车牌)
- 正面生成和照片替换共用字位。调整清字范围，减少旧数字底横残留，保留渐变绿牌的侧边框。
- 新增可选的 [`fonts.nev`](docs/configuration.md#字体)。旧配置省略该字段时，新能源牌沿用 `fonts.han` 和 `fonts.latin`。

## v1.2.1 · 2026-12-16

- 四个示例和根目录配置改用 [CN License A](https://eric.swiftzer.net/fonts/cn-license/) 绘制省份简称、字母和数字。已更新合成底图、[正面车牌](examples/README.md#正面车牌)和[号码替换预览](examples/overview.jpg)。
- 修复材质模式清除旧字时，部分车牌两侧的竖边框也被擦除的问题。

保留旧版 `config.local.json` 时，可按[字体配置](docs/configuration.md#字体)更新 `fonts.han` 和 `fonts.latin`。

## v1.2.0 · 2026-12-16

- 新增[自定义示例](examples/custom.json)。用 `plate_mix` 设置三类车牌的百分比，用 `provinces` 选择省份。多牌场景按车牌块数分配，修正了部分单牌与多牌底图混用时的配额错误。
- 正面图和照片替换均可[选择增强操作和次数](docs/configuration.md#增强方式)。正面图默认不增强，配置中显式指定的 `"augment": true` 现在也会作用于正面图。
- 支持 Python 3.11 和 3.12，补充 Windows PowerShell 与 Apple 芯片 Mac 的安装说明，处理中文路径和 Windows 检出时的模型文件换行问题。

升级前请先完成已有替换任务。旧配置可继续使用，断点续跑请留在创建该任务的版本。

## v1.1.0 · 2026-12-16

- 新增 `rcg export` 和 `api.export_dataset`，提供 PaddleOCR 识别和检测、YOLO 检测和四角关键点四种训练格式。替换样本按底图分组，单一底图只导出训练集。
- 补充 [Python API 示例](examples/python_api.py)、[导出说明](docs/export.md)和[进程数与内存选择](docs/performance.md)。

## v1.0.0 · 2026-12-16

首个公开源码版本。支持蓝牌、小型和大型新能源的正面生成与照片替换。

- 附带开放许可演示字库和三套可运行的合成输入示例，覆盖正面生成、自动检测和已标注双牌。
- 四角起点错误时提示重新排序。JSONL 中的相对底图路径从标注文件所在目录解析。
- 材质模式生成小型新能源时，检测到原牌左侧黄底会自动重绘，并在统计中记录次数。
- `rcg render` 和 `run.py` 共用采样、路径解析和输出布局。旧的命令行调用请改从 `images/` 读取正面图。
- 新增中英文首页、训练标签与排错指南。审图页优先展示对照图，可点击查看整图。

切换版本前请完成已有任务，断点续跑需使用原版本。
