"""Fixed generated grid/music views; not a real-world accuracy benchmark."""
import argparse
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

import cv2
from PIL import Image, ImageDraw, ImageOps
from staff_presence import detector


def fixture(scale, kind):
    image = Image.new('RGB', (320*scale, 180*scale), 'white')
    draw = ImageDraw.Draw(image)
    for y in [40, 48, 56, 64, 72]:
        draw.line((20*scale, y*scale, 300*scale, y*scale), fill='black', width=scale)
    if kind != 'bare':
        for x in [20, 300]:
            draw.line((x*scale, 40*scale, x*scale, 72*scale), fill='black', width=scale)
    if kind == 'notes':
        for x, y in [(65, 48), (145, 60), (235, 64)]:
            draw.ellipse(((x-4)*scale, (y-3)*scale, (x+4)*scale, (y+3)*scale), fill='black')
            draw.line(((x+4)*scale, y*scale, (x+4)*scale, (y-20)*scale), fill='black', width=scale)
    return image


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--baseline-module', type=Path)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    cv2.setNumThreads(1)
    source = Path(detector.__file__)
    initial = hashlib.sha256(source.read_bytes()).hexdigest()
    methods = {'current': detector.detect_image}
    if args.baseline_module:
        spec = importlib.util.spec_from_file_location('grid_view_baseline', args.baseline_module)
        baseline = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = baseline
        spec.loader.exec_module(baseline)
        methods['baseline'] = baseline.detect_image
    rows = []
    for scale in [1, 2]:
        for angle in [-11, -7, -4, -2, 2, 4, 7, 11]:
            for kind in ['grid', 'notes', 'bare']:
                image = fixture(scale, kind).rotate(angle, expand=True, fillcolor='white')
                for inverted in [False, True]:
                    view = ImageOps.invert(image) if inverted else image
                    expected = 'uncertain' if kind == 'grid' else 'present'
                    statuses = {name: fn(view).status for name, fn in methods.items()}
                    row = dict(scale=scale, angle=angle, kind=kind, inverted=inverted,
                               expected=expected, statuses=statuses)
                    rows.append(row)
                    print(json.dumps(row), flush=True)
    report = dict(synthetic_only=True, general_accuracy_established=False,
                  detector_sha256=initial,
                  detector_stable=hashlib.sha256(source.read_bytes()).hexdigest() == initial,
                  baseline_sha256=hashlib.sha256(args.baseline_module.read_bytes()).hexdigest() if args.baseline_module else None,
                  cases=len(rows),
                  summaries={name: dict(passed=sum(r['statuses'][name] == r['expected'] for r in rows),
                      failures=[r for r in rows if r['statuses'][name] != r['expected']]) for name in methods},
                  rows=rows)
    (args.out/'results.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k != 'rows'}))


if __name__ == '__main__':
    main()
