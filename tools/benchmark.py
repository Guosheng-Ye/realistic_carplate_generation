"""Time complete example jobs. Run from an environment with psutil installed."""
import argparse
import json
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile
import time

import psutil

ROOT = Path(__file__).resolve().parents[1]


def measure(job, folder):
    path = folder / 'task.json'
    path.write_text(json.dumps(job), encoding='utf-8')
    peak = 0
    start = time.perf_counter()
    with subprocess.Popen([sys.executable, str(ROOT / 'run.py'), '--config', str(path)],
                          stdout=subprocess.DEVNULL) as child:
        process = psutil.Process(child.pid)
        while child.poll() is None:
            try:
                rss = sum(p.memory_info().rss for p in [process, *process.children(recursive=True)])
                peak = max(peak, rss)
            except psutil.NoSuchProcess:
                pass  # Workers may exit between enumeration and the RSS read.
            try:
                child.wait(timeout=.05)
            except subprocess.TimeoutExpired:
                pass
    elapsed = time.perf_counter() - start
    if child.returncode:
        raise SystemExit(child.returncode)
    return elapsed, peak / 1024**2


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--count', type=int, default=100)
    parser.add_argument('--repeat', type=int, default=3)
    parser.add_argument('--workers', type=int, nargs='+', default=[1, 2, 4])
    args = parser.parse_args()
    if args.count < 1 or args.repeat < 1:
        parser.error('count and repeat must be positive')
    for mode, workers in [('render', 1), *(('replace', n) for n in args.workers)]:
        config = ROOT / 'examples' / (mode + '.json')
        job = json.loads(config.read_text(encoding='utf-8'))
        job.update(count=args.count, workers=workers, generate_report=False,
                   input=str(ROOT / 'examples/input'), output='out')
        job['fonts'] = {key: str(config.parent / path) for key, path in job['fonts'].items()}
        runs = []
        for _ in range(args.repeat):
            with tempfile.TemporaryDirectory(dir=ROOT, prefix='.rcg-benchmark-') as tmp:
                runs.append(measure(job, Path(tmp)))
        seconds = statistics.median(t for t, _ in runs)
        print(json.dumps(dict(mode=mode, workers=workers, count=args.count,
                              seconds=[round(t, 3) for t, _ in runs],
                              median_fps=round(args.count / seconds, 2),
                              peak_sum_rss_mib=round(max(m for _, m in runs), 1))), flush=True)


if __name__ == '__main__':
    main()
