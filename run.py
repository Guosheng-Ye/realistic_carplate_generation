#!/usr/bin/env python3
"""Read the local configuration and synthesize plates or replace them in photos."""
import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'src'))

from realistic_carplate_generation.jobs import load_settings, run_render, run_replace


def default_config():
    local = ROOT / 'config.local.json'
    return local if local.is_file() else ROOT / 'config.json'


def main(argv=None):
    parser = argparse.ArgumentParser(description='首次体验请运行 python run.py --config examples/render.json。')
    parser.add_argument('--config', type=Path, default=default_config(),
                        help='配置文件；默认优先读取脚本同目录的 config.local.json，其次为 config.json')
    args = parser.parse_args(argv)
    try:
        import cv2
        cv2.setNumThreads(1); cv2.ocl.setUseOpenCL(False)
        settings = load_settings(args.config)
        result = run_render(settings) if settings['mode'] == 'render' else run_replace(settings)
        print(f"完成：{result['image_count']} 张图片，输出目录：{settings['output']}")
        if 'unique_backgrounds' in result:
            print(f"使用 {result['unique_backgrounds']} 张不同底图，替换 {result['plate_count']} 块车牌，"
                  f"导出 {result['crop_count']} 张裁剪。请抽查整图与标签。")
            if result['yellow_panel_redraws']:
                print(f"黄绿原牌转小型新能源，已自动重绘 {result['yellow_panel_redraws']} 块。")
            if settings['generate_report']:
                print(f"审图页：{Path(settings['output']) / 'review/index.html'}")
        return 0
    except (ValueError, OSError, KeyError, TypeError) as exc:
        print(f'错误：{exc}\n请检查配置文件：{args.config}', file=sys.stderr)
        return 2
    except ImportError as exc:
        print(f'缺少依赖：{exc}\n请先运行：python -m pip install -e ".[detection]"', file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print('已停止。照片替换任务可在同一配置中设置 resume 为 true 后继续。', file=sys.stderr)
        return 130


if __name__ == '__main__':
    raise SystemExit(main())
