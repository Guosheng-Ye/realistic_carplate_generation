# 常见问题

### 启动时缺少 input 或字体

先运行 `python run.py --config examples/render.json`。处理自己的照片时，请在仓库根目录准备 `input/`。如仍提示缺少字体，检查 `config.local.json` 是否沿用旧路径。随附的车牌字体位于 `examples/fonts/`，详见[字体配置](configuration.md#字体)。审图缩略图上的中文标题依赖 `fonts.preview`，缺失时页面仍会显示 UTF-8 标签。

### 蓝牌和绿牌的数字看起来一样

查看当前配置中有没有 `fonts.nev`。旧配置省略这个字段时，所有牌型都会使用同一套字体。在根目录配置的 `fonts` 中加入 `"nev": "examples/fonts/RCG-NEV.otf"`，再选一个新输出目录生成。

### 无法安装或导入 OpenCV

使用 64 位 Python 3.11 或 3.12。Ubuntu 需提供对应版本的 `venv` 软件包，缺少 OpenCV 动态库时检查 `libgl1`、`libglib2.0-0`。自动检测需安装 `python -m pip install -e '.[detection]'`。Apple 芯片 Mac 使用原生 arm64 Python 和 macOS 14 或更新版本。运行 `rcg doctor --models --config examples/replace.json` 可查看依赖和检测会话。

### Windows 无法执行激活脚本

在 PowerShell 中直接调用虚拟环境的程序即可，无需修改系统执行策略。若已创建 `.venv`，从第二行开始。

```powershell
py -3.12 -m venv .venv
$env:PYTHONUTF8 = "1"
.\.venv\Scripts\python.exe -m pip install -e ".[detection]"
.\.venv\Scripts\python.exe run.py --config examples/replace.json
.\.venv\Scripts\rcg.exe export --dataset outputs/replace --format paddle-rec --out outputs/ocr
```

### 找不到模型

默认使用源码里的 `assets/models`。单独构建的 wheel 仅含 Python 模块和默认配置，不包含根目录脚本、模型或示例。请在完整源码目录安装或设置 `RCG_ASSETS_DIR` 指向绝对路径的 `assets` 目录。也可以在配置中写 `assets_dir`。

### 没有合格底图

检查照片是否有清晰完整的蓝牌或绿牌，短边至少 32 像素，距离边框至少 2 像素。框和四角是不同的检测结果，缺少可靠四角的框会被排除。材质模式需要能识别旧字符的颜色对比。可对已知四角尝试 `full`。成功任务的 `index.json` 包含被拒绝的候选和原因，候选条数与图片张数可能不同。

### 有合格底图，仍无法生成混合牌型

`all` 默认生成 10 张单牌图时需要 4 个蓝牌目标和 6 个绿牌目标，允许复用。只有蓝牌底图时请选 `blue`，或根据可用底图[调整比例](configuration.md#牌型比例与省份)。一图多牌还要满足整图与牌数两个约束。

### 输出目录非空

为新任务指定新的 `output`。替换任务意外中断时，保留原图、字体、配置和版本，只将 `resume` 设为 `true`。不要跨版本续跑。只做正面生成需从空目录重跑。

### 如何检查合成质量

在替换配置中设置 `"generate_report": true` 或执行 `rcg report --dataset outputs/replace`。打开 `review/index.html`，先核对矫正后的原牌和合成牌，再点击打开整张图片。检查四角、漏标、残留旧字、底色和方向。原图和输出目录需保持可访问。
