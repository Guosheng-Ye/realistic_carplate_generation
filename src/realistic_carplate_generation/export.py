"""Portable training folders from render or replace output, without original photo paths."""
import json
from pathlib import Path
import random
import shutil

from PIL import Image

from .common import read_jsonl, require
from .rules import DIGITS, LETTERS, PROVINCES

FORMATS = ('paddle-rec', 'paddle-det', 'yolo', 'yolo-pose')


def _yolo(plate, width, height, pose):
    quad = plate['quad']
    xs, ys = zip(*quad)
    x0, x1 = min(xs), max(xs)
    y0, y1 = min(ys), max(ys)
    values = [(x0 + x1) / (2 * width), (y0 + y1) / (2 * height),
              (x1 - x0) / width, (y1 - y0) / height]
    if pose:
        for i in (2, 3, 0, 1):
            x, y = quad[i]
            values.extend([x / width, y / height])
    require(all(0 <= v <= 1 for v in values) and min(values[2:4]) > 0, '无效车牌范围，请检查四角与原图尺寸')
    return '0 ' + ' '.join(f'{v:.8f}' for v in values)


def _paddle(plates):
    return json.dumps([dict(transcription=p['text'],
                            points=[[round(v) for v in p['quad'][i]] for i in (2, 3, 0, 1)])
                       for p in plates], ensure_ascii=False)


def export_dataset(dataset, output, format, val_ratio=0.2, seed=42):
    """Copy labeled images into a new directory, grouping variants by background."""
    root, out = Path(dataset).resolve(), Path(output).resolve()
    require(format in FORMATS, '未知导出格式')
    require(0 <= val_ratio < 1, 'val_ratio 需要在 [0, 1) 内')
    require(not out.exists() or not any(out.iterdir()), '导出目录必须为空')
    rec = format == 'paddle-rec'
    yolo = format.startswith('yolo')
    if rec and (root / 'annotations.jsonl').is_file():
        root /= 'crops'
        require((root / 'labels.jsonl').is_file(), '缺少 OCR 裁剪，请在生成时启用 export_crops')
    labels = root / ('labels.jsonl' if rec else 'annotations.jsonl')
    require(labels.is_file(), f'缺少 {labels.name}，检测导出需要照片替换任务，识别导出需要正面图或裁剪')
    rows = read_jsonl(labels)
    require(rows, '没有可导出的样本')
    # One source image and all of its derivatives belong to one split.
    groups = [row.get('background') or row['image'] for row in rows]
    unique = sorted(set(groups))
    random.Random(seed).shuffle(unique)
    n = min(len(unique) - 1, max(1, round(len(unique) * val_ratio))) if val_ratio else 0
    validation = set(unique[:n])
    counts = dict(train=0, val=0)
    lines = dict(train=[], val=[])
    out.mkdir(parents=True, exist_ok=True)
    for i, (row, group) in enumerate(zip(rows, groups), 1):
        split = 'val' if group in validation else 'train'
        src = (root / row['image']).resolve()
        require(src.is_relative_to(root) and src.is_file(), f'图片路径无效或越界: {row["image"]}')
        name = f'{i:06d}'
        dest = out / 'images' / (split if yolo else '') / (name + src.suffix.lower())
        dest.parent.mkdir(parents=True, exist_ok=True)
        if yolo:
            with Image.open(src) as img:
                values = [_yolo(p, *img.size, format == 'yolo-pose') for p in row['plates']]
            path = out / 'labels' / split / (name + '.txt')
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(''.join(line + '\n' for line in values), encoding='utf-8')
        else:
            label = row['text'] if rec else _paddle(row['plates'])
            lines[split].append(f'{dest.relative_to(out).as_posix()}\t{label}\n')
        shutil.copyfile(src, dest)
        counts[split] += 1
    if yolo:
        yaml = 'train: images/train\n' + ('val: images/val\n' if n else '')
        yaml += 'names: [plate]\n'
        if format == 'yolo-pose':
            yaml += 'kpt_shape: [4, 2]\nflip_idx: [1, 0, 3, 2]\n'
        (out / 'data.yaml').write_text(yaml, encoding='utf-8')
    else:
        if rec:
            alphabet = PROVINCES + LETTERS + DIGITS
            (out / 'dict.txt').write_text('\n'.join(alphabet) + '\n', encoding='utf-8')
        for split, records in lines.items():
            if records:
                (out / (split + '.txt')).write_text(''.join(records), encoding='utf-8')
    result = dict(format=format, output=str(out), groups=len(unique), **counts)
    if not n:
        result['notice'] = '仅导出训练集。需至少两组独立底图和非零 val_ratio 才能划分验证集，请另备验证数据。'
    return result
