"""The rcg CLI. No implicit downloads or dependencies on the parent checkout."""
import argparse
import contextlib
import importlib.metadata
import json
import platform
import sys
from pathlib import Path

import cv2

from .jobs import engine_settings, load_settings, run_render
from .export import FORMATS, export_dataset
from .common import (project_home, asset_check, load_config, read_json, write_json,
                     write_jsonl, require, sha256, dumps, atomic_bytes)


def doctor(models=False, cfg=None, index=None):
    cfg = load_config() if cfg is None else cfg
    versions, missing = {}, []
    required = ('numpy', 'Pillow', 'opencv-python', 'scipy')
    if models:
        required += ('onnxruntime',)
    for name in required:
        try:versions[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            versions[name] = None; missing.append(name)
    manifest = asset_check(required=cfg.get('required_assets', []), cfg=cfg)
    result = dict(status='missing_dependencies' if missing else 'passed', platform=platform.platform(),
                  python=platform.python_version(), versions=versions, missing_dependencies=missing,
                  assets_verified=len(manifest['files']), runtime='CPU only')
    if cfg.get('fonts'):
        from .rendering import renderer, render_asset_check
        renderer(cfg)
        result['render_assets'] = render_asset_check(cfg)
    from .sources import resolved_roots
    roots = resolved_roots(index, cfg) if index is not None else cfg.get('roots', {})
    for alias, raw in roots.items():
        value = str(raw)
        if '${RCG_HOME}' in value:value = value.replace('${RCG_HOME}', str(project_home()))
        path = Path(value).expanduser()
        if not path.is_absolute():path = project_home() / path
        require(path.is_dir(), f'数据根目录不存在: {alias}={path}')
    checked = 0
    if index is not None:
        from .common import source_path
        for record in index['records']:
            require(source_path(record, roots).is_file(), '索引来源文件不存在')
            checked += 1
    result['input_roots_checked'] = len(roots); result['input_images_checked'] = checked
    if models:
        from .inference import Engine
        result['model_contracts'] = Engine(cfg).contracts()
    return result


def add_common(parser):
    parser.add_argument('--config', type=Path)
    parser.add_argument('--root', action='append', default=[], metavar='ALIAS=PATH')


def generation_args(parser):
    add_common(parser)
    parser.add_argument('--index', type=Path)
    parser.add_argument('--input', type=Path)
    parser.add_argument('--count', type=int)
    parser.add_argument('--targets', choices=('single', 'all'))
    parser.add_argument('--plate-type', choices=('blue', 'nev_small', 'nev_large', 'all'))
    parser.add_argument('--target-id')
    parser.add_argument('--seed', type=int)
    parser.add_argument('--reuse-blue')
    parser.add_argument('--reuse-green')
    parser.add_argument('--format', choices=('jpg', 'png'))
    parser.add_argument('--render-mode', choices=('material', 'full'))
    parser.add_argument('--no-augment', action='store_true')
    parser.add_argument('--no-crops', action='store_true')


def configuration(args):
    if args.config:
        return load_settings(args.config, args.root)
    return load_config(roots=args.root)


def overrides(cfg, args, keys):
    for key in keys:
        value = getattr(args, key)
        if value is not None:
            cfg[key] = value


def main(argv=None):
    parser = argparse.ArgumentParser(prog='rcg', description=__doc__)
    subs = parser.add_subparsers(dest='command', required=True)
    p = subs.add_parser('export', help='导出 PaddleOCR 识别、检测或 YOLO 检测、四角数据集')
    p.add_argument('--dataset', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--format', choices=FORMATS, required=True)
    p.add_argument('--val-ratio', type=float, default=.2, help='验证集的底图比例，0 表示只导出训练集')
    p.add_argument('--seed', type=int, default=42)
    p = subs.add_parser('doctor'); p.add_argument('--models', action='store_true'); add_common(p); p.add_argument('--index', type=Path)
    p = subs.add_parser('prepare'); add_common(p); p.add_argument('--input', type=Path, required=True); p.add_argument('--out', type=Path, required=True)
    p.add_argument('--source', choices=('auto','ccpd','manifest'), default='auto'); p.add_argument('--ocr', action='store_true')
    p = subs.add_parser('detect'); add_common(p); p.add_argument('--input', type=Path, required=True); p.add_argument('--out', type=Path, required=True); p.add_argument('--ocr', action='store_true')
    p = subs.add_parser('rectify'); p.add_argument('--input', type=Path, required=True); p.add_argument('--quad', required=True); p.add_argument('--colour', choices=('blue','green'), required=True); p.add_argument('--out', type=Path, required=True)
    p = subs.add_parser('render', help='生成正面车牌及 labels.jsonl')
    add_common(p)
    p.add_argument('--text', help='指定一个号码，自动推断牌型')
    p.add_argument('--plate-type', choices=('blue', 'nev_small', 'nev_large', 'all'))
    p.add_argument('--count', type=int)
    p.add_argument('--seed', type=int)
    p.add_argument('--format', choices=('jpg', 'png'))
    p.add_argument('--out', type=Path)
    p = subs.add_parser('plan'); generation_args(p); p.add_argument('--out', type=Path)
    p = subs.add_parser('generate', help='替换照片中的车牌')
    generation_args(p)
    p.add_argument('--out', type=Path)
    p.add_argument('--workers', type=int)
    p.add_argument('--resume', action='store_true')
    for name in ('validate','report'):
        p = subs.add_parser(name); add_common(p); p.add_argument('--dataset', type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        cv2.setNumThreads(1); cv2.ocl.setUseOpenCL(False)
        if args.command == 'export':
            result = export_dataset(args.dataset, args.out, args.format, args.val_ratio, args.seed)
        elif args.command == 'doctor':result = doctor(args.models, configuration(args), read_json(args.index) if args.index else None)
        elif args.command == 'prepare':
            from .sources import prepare
            doc = prepare(args.input, args.out, configuration(args), args.source, args.ocr)
            result = {k:doc[k] for k in ('source_image_count','qualified_image_count','rejection_count','rejection_reasons')}
        elif args.command == 'detect':
            from .inference import Engine
            cfg = configuration(args)
            engine = Engine(cfg); paths = sorted(p for p in args.input.rglob('*') if p.is_file() and p.suffix.lower() in ('.jpg','.jpeg','.png')) if args.input.is_dir() else [args.input]
            rows = []
            for path in paths:
                image = cv2.imread(str(path), cv2.IMREAD_COLOR | cv2.IMREAD_IGNORE_ORIENTATION); require(image is not None, '照片无法解码')
                rows.append(dict(background=str(path.resolve()), sha256=sha256(path), width=image.shape[1], height=image.shape[0], plates=engine.detect(image, args.ocr)))
            write_jsonl(args.out, rows); result = dict(images=len(rows), candidates=sum(len(r['plates']) for r in rows))
        elif args.command == 'rectify':
            from .geometry import rectify
            from .rendering import encode
            image = cv2.imread(str(args.input), cv2.IMREAD_COLOR | cv2.IMREAD_IGNORE_ORIENTATION); require(image is not None, '照片无法解码')
            face, crop, result = rectify(image, json.loads(args.quad), args.colour)
            atomic_bytes(args.out / 'rectified.png', encode(face, 'png')); atomic_bytes(args.out / 'native.png', encode(crop, 'png'))
            write_json(args.out / 'geometry.json', result)
        elif args.command == 'render':
            cfg = configuration(args)
            if not args.config:
                cfg.update(plate_type='all', count=1, format='png')
            if args.text is not None and args.plate_type is None:
                cfg['plate_type'] = 'all'
            overrides(cfg, args, ('count', 'seed', 'plate_type', 'format'))
            if args.out:
                cfg['output'] = args.out
            require('output' in cfg, '需要 --out 或配置文件中的 output')
            require(cfg['count'] > 0, 'count 必须为正数')
            rendered = run_render(cfg, args.text)
            result = dict(plates=rendered['image_count'], out=rendered['output'])
        elif args.command in ('validate','report'):
            require((args.dataset / 'config.json').is_file(), '请指定照片替换输出目录，正面生成不需要此命令')
            cfg = read_json(args.dataset / 'config.json')
            if args.config:
                extra = engine_settings(load_settings(args.config))
                for key, raw in read_json(args.config).items():
                    if key in ('roots', 'fonts', 'models'):
                        cfg[key].update({name: extra[key][name] for name in raw})
                    elif key in extra:
                        cfg[key] = extra[key]
            for entry in args.root:
                key, value = entry.split('=', 1)
                cfg['roots'][key] = str(Path(value).resolve())
            if args.command=='validate':
                from .validation import validate
                result=validate(args.dataset,cfg)
            else:
                from .reporting import report
                result=report(args.dataset,cfg)
        else:
            from .sources import prepare
            from .planner import build_plan
            settings = configuration(args)
            overrides(settings, args, ('count', 'targets', 'seed', 'reuse_blue', 'reuse_green',
                                       'format', 'render_mode', 'plate_type', 'input'))
            if args.no_augment:
                settings['augment'] = False
            if args.no_crops:
                settings['export_crops'] = False
            cfg = engine_settings(settings)
            generating = args.command == 'generate'
            if generating:
                out = args.out or (Path(settings['output']) if 'output' in settings else None)
                require(out is not None, '需要 --out 或配置文件中的 output')
                resume = args.resume or settings.get('resume', False)
            if generating and resume:
                if not args.config:
                    saved = read_json(out / 'config.json')
                    saved['roots'].update(cfg['roots'])
                    cfg = saved
                index, plan = read_json(out / 'index.json'), read_json(out / 'plan.json')
                for key, saved_key in (('count', 'image_count'), ('targets', 'targets')):
                    require(key not in settings or settings[key] == plan[saved_key], f'恢复时不能修改 {key}')
            else:
                require('count' in settings and (args.index or settings.get('input')),
                        '需要 --count 和 --index 或 --input，或传入配置文件')
                index = read_json(args.index) if args.index else prepare(settings['input'], None, cfg)
                plan = build_plan(index, settings['count'], cfg, settings.get('targets', 'single'), args.target_id)
            if not generating:
                if args.out:
                    write_json(args.out, plan)
                result = {k: v for k, v in plan.items() if k != 'jobs'}
            else:
                from .pipeline import generate
                workers = settings.get('workers', 4) if args.workers is None else args.workers
                with contextlib.redirect_stdout(sys.stderr):
                    result = generate(index, plan, out, cfg, workers, resume)
        print(json.dumps(result,ensure_ascii=False,indent=2))
        return 0
    except (ValueError, OSError, KeyError, TypeError, ImportError) as exc:
        print(dumps(dict(status='failed',error=str(exc))),file=sys.stderr)
        return 2


if __name__ == '__main__':raise SystemExit(main())
