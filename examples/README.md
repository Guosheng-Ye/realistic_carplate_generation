# 用合成底图试跑

按[首页](../README.md)安装后，在仓库根目录分别执行。第一次运行前无需准备私人照片和专用字体。

```bash
python run.py --config examples/render.json
python run.py --config examples/replace.json
python run.py --config examples/replace_multi.json
python run.py --config examples/custom.json
```

| 配置 | 输入与产物 |
|---|---|
| [render.json](render.json) | 只用随附字体，生成 5 张正面图 |
| [replace.json](replace.json) | 自动检测 [蓝牌](input/blue.png) 和 [绿牌](input/green.png)，输出 5 张合成图、5 张裁剪 |
| [replace_multi.json](replace_multi.json) | 从 [JSONL](two-plates.jsonl) 读取 [一图双牌](two-plates.png) 的四角，输出 2 张整图、4 张裁剪 |
| [custom.json](custom.json) | 苏浙沪三地的 10 个号码，蓝牌、小型新能源和大型新能源各 6、3、1 块，每块随机添加模糊或噪声 |

结果分别保存在 `outputs/` 下的同名目录。再次运行可使用 `rcg render --config examples/render.json --out outputs/second` 等命令另选目录。使用自己的数据前请阅读[标注说明](../docs/dataset_format.md)。

## 自动替换示例

左侧是输入，右侧是生成结果。输入均为程序合成。字体为 [Noto Sans CJK SC 的子集](fonts/OFL.txt)。真实照片的效果取决于光照、原牌清晰度、四角质量和所用字体。

![预期合成结果](overview.jpg)
