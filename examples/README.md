# 车牌生成与替换示例

按[首页](../README.md)安装后，在仓库根目录分别执行。源码包含合成底图、蓝牌字体 CN License A 和新能源字体 RCG NEV，无需准备照片或另装字体。

```bash
python run.py --config examples/render.json
python run.py --config examples/replace.json
python run.py --config examples/replace_multi.json
python run.py --config examples/custom.json
```

| 配置 | 输入与产物 |
|---|---|
| [render.json](render.json) | 生成 5 张正面图，涵盖三种牌型 |
| [replace.json](replace.json) | 自动检测 [蓝牌](input/blue.png) 和 [绿牌](input/green.png)，输出 5 张合成图、5 张裁剪 |
| [replace_multi.json](replace_multi.json) | 从 [JSONL](two-plates.jsonl) 读取 [一图双牌](two-plates.png) 的四角，输出 2 张整图、4 张裁剪 |
| [custom.json](custom.json) | 苏浙沪三地的 10 个号码，蓝牌、小型新能源和大型新能源各 6、3、1 块，每块随机添加模糊或噪声。[查看效果](preview/custom.jpg) |

结果分别保存在 `outputs/` 下的同名目录。再次运行可使用 `rcg render --config examples/render.json --out outputs/second` 等命令另选目录。使用自己的数据前请阅读[标注说明](../docs/dataset_format.md)。

## 正面车牌

| 蓝牌 | 小型新能源 | 大型新能源 |
|:---:|:---:|:---:|
| [![浙X026QH](preview/blue.png)](preview/blue.png) | [![贵ZCX2271](preview/nev_small.png)](preview/nev_small.png) | [![藏A33320F](preview/nev_large.png)](preview/nev_large.png) |

三张图分别来自 `outputs/render/images/` 下的 `000003.png`、`000002.png` 和 `000005.png`。

## 用相同数字对比字形

| 蓝牌 · CN License A | 小型新能源 · RCG NEV |
|:---:|:---:|
| [![京A12345](preview/blue_digits.png)](preview/blue_digits.png) | [![京AD12345](preview/nev_digits.png)](preview/nev_digits.png) |

新能源牌的数字 `1` 有底横，`2` 和 `3` 的转角也与蓝牌不同。用 `--text` 指定号码，程序自动判断牌型。

```bash
rcg render --config examples/render.json --text 京A12345 --out outputs/blue
rcg render --config examples/render.json --text 京AD12345 --out outputs/green
```

## 自动替换示例

左侧是合成底图中的车牌，右侧是替换结果。两侧都按牌型选择字体。图片上方的标题使用 RCG Demo。[字体配置与更换方法](../docs/configuration.md#字体)

![预期合成结果](overview.jpg)
