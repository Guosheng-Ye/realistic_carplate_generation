"""Configuration and rendering shared by the checkout, CLI and Python API."""
from pathlib import Path

from ._render_base import AUGMENT_FAMILIES, PROVINCES, PLATE_TYPES
from .common import load_config, read_json, require, _asset_root


def load_settings(path, roots=()):
    path = Path(path).expanduser().resolve()
    raw = read_json(path)
    require(isinstance(raw, dict), '配置文件必须是 JSON 对象')
    job_keys = {'mode', 'input', 'output', 'count', 'plate_type', 'workers', 'resume', 'targets'}
    unknown = set(raw) - set(load_config()) - job_keys
    require(not unknown, '未知配置项: ' + ', '.join(sorted(unknown)))
    for key in ('fonts', 'models', 'roots'):
        require(key not in raw or isinstance(raw[key], dict), f'{key} 必须是 JSON 对象')
    cfg = load_config(path, roots)
    if cfg['plate_mix'] is not None:
        cfg.setdefault('plate_type', 'all')
    for key, value in {'mode': 'render', 'input': 'input', 'output': 'outputs/plates',
                       'count': 100, 'plate_type': 'blue', 'workers': 2,
                       'resume': False, 'targets': 'single'}.items():
        cfg.setdefault(key, value)
    cfg['format'] = raw.get('format', 'png')
    cfg['augment'] = raw.get('augment', cfg['mode'] == 'replace')
    cfg['reuse_blue'] = raw.get('reuse_blue', 'auto')
    cfg['reuse_green'] = raw.get('reuse_green', 'auto')
    require(cfg['mode'] in ('render', 'replace'), 'mode 只能是 render 或 replace')
    require(type(cfg['count']) is int and cfg['count'] > 0, 'count 必须是正整数')
    require(type(cfg['seed']) is int, 'seed 必须是整数')
    require(type(cfg['workers']) is int and 1 <= cfg['workers'] <= 12, 'workers 必须是 1–12 的整数')
    require(cfg['plate_type'] in ('all', *PLATE_TYPES), 'plate_type 不受支持')
    mix = cfg['plate_mix']
    if mix is not None:
        require(cfg['plate_type'] == 'all' and isinstance(mix, dict) and set(mix) <= set(PLATE_TYPES)
                and all(type(n) is int and n >= 0 for n in mix.values()) and sum(mix.values()) == 100,
                'plate_mix 需配合 plate_type=all，按 blue、nev_small、nev_large 填写合计 100 的非负整数百分比')
    provinces = cfg['provinces']
    if provinces is not None:
        require(isinstance(provinces, str) and provinces and len(set(provinces)) == len(provinces)
                and set(provinces) <= set(PROVINCES), 'provinces 请填写不重复的省级简称，如 京沪粤')
    families = cfg['augment_families']
    if families is not None:
        require(isinstance(families, list) and families and all(f in AUGMENT_FAMILIES for f in families)
                and len(set(families)) == len(families), 'augment_families 请从以下操作中选择且不要重复: ' +
                ', '.join(AUGMENT_FAMILIES))
    limits = cfg['augment_count']
    require(isinstance(limits, list) and len(limits) == 2 and all(type(n) is int for n in limits)
            and 0 <= limits[0] <= limits[1] <= 3 and limits[0] <= len(families or AUGMENT_FAMILIES),
            'augment_count 应为 [最少次数, 最多次数]，范围 0–3，最少次数不能超过可选增强种类数')
    require(cfg['format'] in ('png', 'jpg'), 'format 只能是 png 或 jpg')
    require(cfg['render_mode'] in ('material', 'full'), 'render_mode 只能是 material 或 full')
    require(cfg['targets'] in ('single', 'all'), 'targets 只能是 single 或 all')
    for key in ('resume', 'augment', 'export_crops', 'generate_report'):
        require(type(cfg[key]) is bool, f'{key} 必须是 true 或 false')
    require(not (cfg['mode'] == 'render' and cfg['resume']), 'resume 仅用于 replace 模式；正面生成请使用新输出目录')
    require(isinstance(cfg['output'], str) and bool(cfg['output'].strip()), 'output 不能为空')
    require(isinstance(cfg['input'], str), 'input 必须是路径字符串')
    require(cfg['mode'] != 'replace' or bool(cfg['input'].strip()), 'replace 模式需要 input 路径')
    for key in ('input', 'output'):
        value = Path(cfg[key]).expanduser()
        cfg[key] = str((value if value.is_absolute() else path.parent / value).resolve())
    value = Path(cfg['assets_dir']).expanduser() if cfg.get('assets_dir') else _asset_root()
    cfg['assets_dir'] = str((value if value.is_absolute() else path.parent / value).resolve())
    supplied_fonts = raw.get('fonts', {})
    require(not (set(supplied_fonts) - {'han', 'latin', 'nev', 'preview'}), 'fonts 只支持 han、latin、nev、preview')
    for role, value in cfg['fonts'].items():
        require(isinstance(value, (str, dict)), f'fonts.{role} 必须是路径或 path/index 对象')
        spec = {'path': value, 'index': 0} if isinstance(value, str) else dict(value)
        require(isinstance(spec.get('path'), str) and bool(spec['path'].strip()), f'fonts.{role}.path 不能为空')
        require(type(spec.get('index', 0)) is int and spec.get('index', 0) >= 0, f'fonts.{role}.index 必须是非负整数')
        font = Path(spec['path']).expanduser()
        base = path.parent if role in supplied_fonts else Path(cfg['assets_dir'])
        spec['path'] = str((font if font.is_absolute() else base / font).resolve())
        cfg['fonts'][role] = spec['path'] if isinstance(value, str) else spec
    return cfg


def engine_settings(settings):
    job_keys = {'mode', 'input', 'output', 'count', 'workers', 'resume', 'targets'}
    return {key: value for key, value in settings.items() if key not in job_keys}


def run_render(settings, text=None):
    from .common import atomic_bytes, write_jsonl, read_image, lock_output
    from .rendering import renderer, render_plate, encode
    from .rules import make_samples, valid_text

    output = Path(settings['output'])
    require(not output.exists() or not any(output.iterdir()), '输出目录非空，请更换 output，避免覆盖已有图片')
    cfg = engine_settings(settings)
    renderer(cfg)  # Load the configured fonts before reserving the output directory.
    if text is None:
        samples = make_samples(settings['count'], settings['seed'], settings['plate_type'],
                               plate_mix=cfg.get('plate_mix'), provinces=cfg.get('provinces') or PROVINCES)
    else:
        kind = settings['plate_type']
        if kind == 'all':
            kind = next((k for k in PLATE_TYPES if valid_text(text, k)), None)
        require(kind and valid_text(text, kind), '号码不符合牌型规则')
        samples = [dict(text=text, plate_type=kind)]
    output.mkdir(parents=True, exist_ok=True)
    with (output / '.run.lock').open('a+b') as lock:
        lock_output(lock)
        require(not any(p.name != '.run.lock' for p in output.iterdir()), '输出目录非空，禁止覆盖')
        labels = []
        for index, sample in enumerate(samples, 1):
            image = render_plate(**sample, seed=settings['seed'] + index, cfg=cfg)
            data = encode(image, settings['format'], settings['jpeg_quality'])
            relative = f"images/{index:06d}.{settings['format']}"
            atomic_bytes(output / relative, data)
            saved = read_image(output / relative)
            require(saved.shape == image.shape, '生成图片尺寸异常')
            labels.append(dict(image=relative, **sample))
        write_jsonl(output / 'labels.jsonl', labels)
    return {'image_count': len(labels), 'output': str(output)}


def run_replace(settings):
    from .rendering import renderer
    from .sources import prepare
    from .planner import build_plan
    from .pipeline import generate

    output = Path(settings['output'])
    cfg = engine_settings(settings)
    if settings['resume']:
        require((output / 'config.json').is_file(), '没有可恢复的任务，请检查 output')
        index = read_json(output / 'index.json')
        plan = read_json(output / 'plan.json')
        require(plan['image_count'] == settings['count'] and plan['targets'] == settings['targets'],
                '恢复时不能修改 count 或 targets')
    else:
        require(not output.exists() or not any(output.iterdir()), '输出目录非空，请更换 output 或设置 resume 为 true')
        require(Path(settings['input']).exists(), f"input 不存在 ({settings['input']})，请放入照片或试用 python run.py --config examples/replace.json")
        renderer(cfg)
        print('正在检查底图并规划生成任务……', flush=True)
        index = prepare(settings['input'], None, cfg)
        if 'source_image_count' in index:
            colours = [p['colour'] for row in index['records'] for p in row['plates']]
            print(f"读取 {index['source_image_count']} 张，合格底图 {len(index['records'])} 张，"
                  f"蓝牌 {colours.count('blue')} 块，绿牌 {colours.count('green')} 块。")
            if index['rejection_reasons']:
                print('未采用的图片或候选原因：' + '、'.join(f'{r} ({n})' for r, n in index['rejection_reasons'].items()))
        plan = build_plan(index, settings['count'], cfg, settings['targets'])
    return generate(index, plan, output, cfg, workers=settings['workers'], resume=settings['resume'])
