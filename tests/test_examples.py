"""Exercise the documented workflows using only assets from a clean checkout."""
import contextlib
import io
from pathlib import Path
import tempfile
import unittest

import cv2
import numpy as np

from realistic_carplate_generation import cli, jobs, material, sources
from realistic_carplate_generation.common import read_json, read_jsonl, write_json, write_jsonl
from realistic_carplate_generation.rendering import render_plate, render_job, renderer
from realistic_carplate_generation.rules import PROVINCES
from pipeline_fixture import PLATE_FONT, NEV_FONT

EXAMPLES = Path(__file__).resolve().parents[1] / 'examples'


class ExampleTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.cfg = jobs.load_settings(EXAMPLES / 'render.json')

    def test_plate_typeface_in_checkout_and_examples(self):
        for config in [EXAMPLES.parent / 'config.json', *EXAMPLES.glob('*.json')]:
            with self.subTest(config=config.name):
                fonts = jobs.load_settings(config)['fonts']
                for role in ('han', 'latin'):
                    self.assertEqual(Path(fonts[role]), PLATE_FONT)
                self.assertEqual(Path(fonts['nev']), NEV_FONT)

    def test_nev_typeface_is_optional_and_does_not_change_blue_plates(self):
        legacy = dict(self.cfg, fonts=self.cfg['fonts'].copy())
        legacy['fonts'].pop('nev')
        self.assertIs(renderer(legacy, 'nev_small'), renderer(legacy, 'blue'))
        self.assertIs(renderer(self.cfg, 'nev_small'), renderer(self.cfg, 'nev_large'))
        for kind, text in [('blue', '京A12345'), ('nev_small', '京AD12345'), ('nev_large', '京A12345D')]:
            with self.subTest(kind=kind):
                old = render_plate(text, kind, cfg=legacy)
                new = render_plate(text, kind, cfg=self.cfg)
                self.assertEqual(np.array_equal(old, new), kind == 'blue')

    def test_erase_baseline_beyond_the_character_search_band(self):
        plate = render_plate('京AD81010', 'nev_small', cfg=self.cfg)
        face = cv2.resize(plate, (480, 140), interpolation=cv2.INTER_AREA)
        # The lower bar of 1 reaches below row 122 in an offset detection.
        offset = np.roll(face, 10, axis=0)
        clean, _, _ = material.erase_old_letters(offset, 'green')
        self.assertLess(offset[123, 391, 1], 50)
        self.assertGreater(clean[123, 391, 1], 130)

    def test_erasing_plate_text_keeps_inset_side_borders(self):
        for kind, colour, text in [('blue', 'blue', '京A12345'), ('nev_small', 'green', '京AD12345')]:
            with self.subTest(kind=kind):
                plate = render_plate(text, kind, cfg=self.cfg)
                face = cv2.resize(plate, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA)
                clean, mask, _ = material.erase_old_letters(face, colour)
                self.assertGreater(np.count_nonzero(mask), 0)
                np.testing.assert_array_equal(clean[:, :12], face[:, :12])
                np.testing.assert_array_equal(clean[:, -12:], face[:, -12:])

    def test_render_cli_and_checkout_match_samples_and_files(self):
        path = self.root / 'settings.json'
        write_json(path, dict(self.cfg, output='checkout', count=31, plate_type='blue'))
        jobs.run_render(jobs.load_settings(path))
        out = self.root / 'cli'
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(cli.main(['render', '--config', str(path), '--out', str(out)]), 0)
        expected = read_jsonl(self.root / 'checkout/labels.jsonl')
        self.assertEqual({row['text'][0] for row in expected}, set(PROVINCES))
        self.assertEqual(read_jsonl(out / 'labels.jsonl'), expected)
        for row in expected:
            self.assertEqual((self.root / 'checkout' / row['image']).read_bytes(), (out / row['image']).read_bytes())
        out = self.root / 'override'
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(cli.main(['render', '--config', str(path), '--out', str(out),
                                       '--plate-type', 'nev_small', '--count', '1', '--format', 'jpg']), 0)
        result = read_jsonl(out / 'labels.jsonl')
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]['plate_type'], 'nev_small')
        self.assertEqual(result[0]['image'], 'images/000001.jpg')

    def test_inverted_jsonl_rejected_before_writing(self):
        row = read_jsonl(EXAMPLES / 'two-plates.jsonl')[0]
        quad = row['plates'][0]['quad']
        labels = self.root / 'bad.jsonl'
        write_jsonl(labels, [dict(background=str(EXAMPLES / row['background']),
                                  quad=quad[2:] + quad[:2], colour='blue')])
        with self.assertRaisesRegex(ValueError, '右下、左下、左上、右上'):
            sources.prepare(labels, None, self.cfg)

    def test_large_to_small_redraw_and_small_to_small_material(self):
        for kind, number, redraw in [('nev_large', '京A12345D', True), ('nev_small', '京AD12345', False)]:
            with self.subTest(kind=kind):
                plate = render_plate(number, kind, cfg=self.cfg)
                image = cv2.copyMakeBorder(plate, 60, 60, 80, 80, cv2.BORDER_CONSTANT)
                (self.root / 'plate.png').write_bytes(cv2.imencode('.png', image)[1].tobytes())
                quad = [[1039, 339], [80, 339], [80, 60], [1039, 60]]
                labels = self.root / 'plate.jsonl'
                write_jsonl(labels, [dict(background='plate.png', quad=quad, colour='green')])
                index = sources.prepare(labels, None, self.cfg)
                job = dict(image='images/000001.png', plates=[dict(quad=quad, colour='green', plate_type='nev_small', text='苏AF12345',
                                        seed=1, target_id='0', plate_index=1)])
                _, crops, audit = render_job(index['records'][0], job, index['roots'], dict(self.cfg, augment=False))
                face = cv2.imdecode(np.frombuffer(crops[0]['data'], np.uint8), cv2.IMREAD_COLOR)
                self.assertFalse(material.has_yellow_panel(face))
                self.assertEqual(audit['plates'][0]['render_mode'], 'full' if redraw else 'material')
                self.assertEqual(audit['png_saved_outside_changed_pixels'], 0)

    def test_multi_demo_labels_and_gallery(self):
        cfg = jobs.load_settings(EXAMPLES / 'replace_multi.json')
        cfg.update(output=str(self.root / 'result'), workers=1)
        with contextlib.redirect_stdout(io.StringIO()):
            result = jobs.run_replace(cfg)
        self.assertEqual((result['image_count'], result['plate_count'], result['crop_count']), (2, 4, 4))
        root = Path(cfg['output'])
        self.assertFalse((root / 'labels.jsonl').exists())
        self.assertEqual(len(read_jsonl(root / 'annotations.jsonl')[0]['plates']), 2)
        self.assertEqual(len(read_json(root / 'review/samples.json')), 4)
        page = (root / 'review/index.html').read_text(encoding='utf-8')
        self.assertLess(page.index('<figure'), page.index('<pre>'))

    def test_empty_source_folder_has_actionable_error(self):
        with self.assertRaisesRegex(ValueError, 'JPG.*PNG'):
            sources.prepare(self.root, None, self.cfg)
