"""Generate a front view and a small annotated batch from the checkout."""
from pathlib import Path

from realistic_carplate_generation import api
from realistic_carplate_generation.rendering import encode


def main():
    here = Path(__file__).resolve().parent
    output = here.parent / 'outputs/python_api'
    cfg = api.configuration(here / 'replace_multi.json')
    index = api.prepare(here / 'two-plates.jsonl', cfg=cfg)
    plan = api.plan(index, count=2, targets='all', cfg=cfg)
    summary = api.generate(index, plan, output / 'scenes', cfg=cfg, workers=1)
    print(summary['image_count'], 'images,', summary['crop_count'], 'crops')
    face = api.render('苏E12345', 'blue', seed=42, cfg=cfg)
    (output / 'front.png').write_bytes(encode(face, 'png'))
    print(api.export_dataset(output / 'scenes', output / 'rec', 'paddle-rec', val_ratio=0))


if __name__ == '__main__':
    main()
