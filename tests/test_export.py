"""Read training exports independently and check geometry, splits and provenance removal."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest

from PIL import Image

from realistic_carplate_generation import api, cli
from realistic_carplate_generation.common import write_jsonl


class ExportTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.dataset = self.root / '来源'
        (self.dataset / 'images').mkdir(parents=True)
        (self.dataset / 'crops/images').mkdir(parents=True)
        self.plates = [
            dict(quad=[[80, 40], [20, 40], [20, 20], [80, 20]], text='京A12345'),
            dict(quad=[[180, 90], [110, 85], [112, 60], [176, 62]], text='皖B12345')
        ]
        self.anns, self.crops = [], []
        for i in range(4):
            src = 'private/scene-' + str(i % 2)
            image = f'images/{i:06d}.png'
            Image.new('RGB', (200, 100), (i, 10, 20)).save(self.dataset / image)
            self.anns.append(dict(image=image, background=src, plates=self.plates))
            for j, plate in enumerate(self.plates):
                crop = f'images/{2*i+j:06d}.png'
                Image.new('RGB', (440, 140), (i, j, 90)).save(self.dataset / 'crops' / crop)
                self.crops.append(dict(image=crop, background=src, text=plate['text']))
        write_jsonl(self.dataset / 'annotations.jsonl', self.anns)
        write_jsonl(self.dataset / 'crops/labels.jsonl', self.crops)

    def test_paddle_tasks_separate_backgrounds_and_use_correct_images(self):
        partitions = []
        for fmt in ('paddle-rec', 'paddle-det'):
            out = self.root / fmt
            stats = api.export_dataset(self.dataset, out, fmt)
            self.assertEqual(stats['groups'], 2)
            self.assertEqual(stats['train'], 4 if fmt == 'paddle-rec' else 2)
            groups = {}
            for split in ('train', 'val'):
                rows = (out / (split + '.txt')).read_text(encoding='utf-8').splitlines()
                self.assertEqual(len(rows), stats[split])
                groups[split] = set()
                for row in rows:
                    self.assertNotIn('private', row)
                    name, label = row.split('\t')
                    with Image.open(out / name) as image:
                        i, j, _ = image.getpixel((0, 0))
                        groups[split].add(i % 2)
                        if fmt == 'paddle-rec':
                            self.assertEqual(image.size, (440, 140))
                            self.assertEqual(label, self.plates[j]['text'])
                        else:
                            targets = json.loads(label)
                            self.assertEqual(len(targets), 2)
                            self.assertEqual(targets[0]['points'], [[20, 20], [80, 20], [80, 40], [20, 40]])
                            self.assertEqual(targets[1]['transcription'], '皖B12345')
            self.assertFalse(groups['train'] & groups['val'])
            partitions.append(groups)
        self.assertEqual(*partitions)

    def test_yolo_boxes_and_keypoints_round_trip(self):
        for fmt in ('yolo', 'yolo-pose'):
            out = self.root / fmt
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                result = cli.main(['export', '--dataset', str(self.dataset), '--format', fmt, '--out', str(out)])
            self.assertEqual(result, 0)
            self.assertEqual(json.loads(stdout.getvalue())['val'], 2)
            yaml = (out / 'data.yaml').read_text()
            self.assertEqual('kpt_shape: [4, 2]' in yaml, fmt == 'yolo-pose')
            labels = list((out / 'labels').glob('*/*.txt'))
            self.assertEqual(len(labels), 4)
            for label in labels:
                self.assertTrue((out / 'images' / label.parent.name / (label.stem + '.png')).is_file())
                lines = label.read_text().splitlines()
                self.assertEqual(len(lines), 2)
                vals = list(map(float, lines[0].split()))
                self.assertEqual(vals[:5], [0, .25, .3, .3, .2])
                self.assertEqual(len(vals), 13 if fmt == 'yolo-pose' else 5)
                if fmt == 'yolo-pose':
                    self.assertEqual(vals[5:], [.1, .2, .4, .2, .4, .4, .1, .4])

    def test_single_scene_never_leaks_to_validation(self):
        write_jsonl(self.dataset / 'annotations.jsonl', self.anns[::2])
        out = self.root / 'export'
        stats = api.export_dataset(self.dataset, out, 'yolo')
        self.assertEqual((stats['train'], stats['val']), (2, 0))
        self.assertIn('notice', stats)
        self.assertFalse((out / 'images/val').exists())
        with self.assertRaisesRegex(ValueError, '目录必须为空'):
            api.export_dataset(self.dataset, out, 'yolo')

    def test_front_images_and_errors(self):
        front = self.dataset / 'crops'
        write_jsonl(front / 'labels.jsonl', [dict(image=row['image'], text=row['text']) for row in self.crops])
        stats = api.export_dataset(front, self.root / 'rec', 'paddle-rec', val_ratio=0.25)
        alphabet = (self.root / 'rec/dict.txt').read_text(encoding='utf-8').splitlines()
        self.assertEqual(len(alphabet), len(set(alphabet)))
        self.assertEqual(len(alphabet), 65)
        self.assertTrue(all(set(row['text']) <= set(alphabet) for row in self.crops))
        self.assertEqual((stats['groups'], stats['val']), (8, 2))
        with self.assertRaisesRegex(ValueError, '照片替换'):
            api.export_dataset(front, self.root / 'det', 'paddle-det')
        (front / 'labels.jsonl').unlink()
        with self.assertRaisesRegex(ValueError, 'export_crops'):
            api.export_dataset(self.dataset, self.root / 'no-crops', 'paddle-rec')
        write_jsonl(front / 'labels.jsonl', [dict(image='../images/000000.png', text='京A12345')])
        with self.assertRaisesRegex(ValueError, '越界'):
            api.export_dataset(front, self.root / 'unsafe', 'paddle-rec')
