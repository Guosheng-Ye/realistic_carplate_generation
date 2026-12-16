"""End-to-end coverage for portable paths and configurable samples."""
import contextlib
import io
import json
from pathlib import Path
import shutil
import tempfile
import unittest

import numpy as np

from realistic_carplate_generation import api, jobs
from realistic_carplate_generation.common import lock_output, read_image, read_jsonl, write_json, write_jsonl
from realistic_carplate_generation.rules import apportion
from pipeline_fixture import DEMO_FONT

EXAMPLES = DEMO_FONT.parents[1]


class CustomJobTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / '合成 样本'
        self.root.mkdir()
        self.config = self.root / '配置.json'

    def test_invalid_options_identify_the_field(self):
        for field, values in (
            ('plate_mix', [{}, {'blue': 99}, {'blue': 100.0}, {'blue': -1, 'nev_large': 101},
                           {'blue': 99, 'nev_small': True}, {'other': 100}, [40, 45, 15]]),
            ('provinces', ['京京', '', ['京'], '外']),
            ('augment_families', [[], ['blur', 'blur'], ['fog'], 'noise']),
            ('augment_count', [[-1, 2], [2, 1], [0, 4], [True, 2], 1])
        ):
            for value in values:
                with self.subTest(field=field, value=value), self.assertRaisesRegex(ValueError, field):
                    write_json(self.config, {field: value})
                    jobs.load_settings(self.config)
        write_json(self.config, dict(plate_type='blue', plate_mix={'nev_small': 100}))
        with self.assertRaisesRegex(ValueError, 'plate_mix'):
            jobs.load_settings(self.config)
        write_json(self.config, dict(augment_count=[2, 2], augment_families=['blur']))
        with self.assertRaisesRegex(ValueError, 'augment_count'):
            jobs.load_settings(self.config)

    def test_front_generation_matches_api_with_fixed_effect(self):
        font = '演示字体.otf'
        shutil.copy(DEMO_FONT, self.root / font)
        data = dict(mode='render', output='正面', count=10, seed=21, provinces='京津',
                    fonts=dict(han=font, latin=font), plate_mix=dict(blue=60, nev_small=30, nev_large=10),
                    augment=True, augment_families=['noise'], augment_count=[1, 1])
        self.config.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8-sig')
        settings = jobs.load_settings(self.config)
        self.assertEqual(settings['plate_type'], 'all')
        jobs.run_render(settings)
        rows = read_jsonl(self.root / '正面/labels.jsonl')
        self.assertEqual(sum(row['text'][0] == '京' for row in rows), 5)
        self.assertEqual(sum(row['plate_type'] == 'blue' for row in rows), 6)
        first = rows[0]
        cfg = api.configuration(self.config)
        actual = read_image(self.root / '正面' / first['image'])
        args = (first['text'], first['plate_type'], data['seed'] + 1)
        np.testing.assert_array_equal(actual, api.render(*args, cfg=cfg))
        self.assertFalse(np.array_equal(actual, api.render(*args, cfg=dict(cfg, augment=False))))
        self.assertEqual(apportion(10, (40, 45, 15)), [4, 5, 1])

    def test_unicode_replacement_and_controlled_augmentation(self):
        row = read_jsonl(EXAMPLES / 'two-plates.jsonl')[0]
        shutil.copy(EXAMPLES / row['background'], self.root / '原图.png')
        write_jsonl(self.root / '四角.jsonl', [dict(row, background='原图.png')])
        settings = jobs.load_settings(EXAMPLES / 'custom.json')
        output = self.root / '生成结果'
        settings.update(input=str(self.root / '四角.jsonl'), output=str(output), targets='all',
                        count=3, workers=2, plate_mix={'blue': 100})
        with contextlib.redirect_stdout(io.StringIO()):
            summary = jobs.run_replace(settings)
        self.assertEqual(summary['crop_count'], 6)
        self.assertEqual(summary['distributions']['province'], {'苏': 2, '浙': 2, '沪': 2})
        self.assertEqual(summary['augmentation_count_histogram'], {1: 6})
        self.assertTrue(set(summary['augmentation_families']) <= {'noise', 'blur'})
        self.assertEqual(summary['png_saved_outside_changed_pixels'], 0)
        self.assertTrue((output / 'review/overview.jpg').is_file())
        self.assertEqual(api.export_dataset(output, self.root / '训练', 'paddle-rec')['train'], 6)

    def test_exclusive_writer_lock_is_reusable_after_close(self):
        path = self.root / '.run.lock'
        with path.open('a+b') as first, path.open('a+b') as second:
            lock_output(first)
            with self.assertRaises(OSError):
                lock_output(second)
        with path.open('a+b') as third:
            lock_output(third)
