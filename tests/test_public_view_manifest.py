"""Public rendered pages retain labels and hashes when adding resized views."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw
import pytest


def public_manifest(tmp_path, label='absent'):
    path = tmp_path/'source.png'
    image = Image.new('RGB', (960, 720), 'white')
    draw = ImageDraw.Draw(image)
    if label != 'absent':
        for y in [180, 210, 240, 270, 300]:
            draw.line((60, y, 900, y), fill='black', width=3)
    if label == 'uncertain':
        for x in [60, 480, 900]:
            draw.line((x, 180, x, 300), fill='black', width=3)
    image.save(path)
    manifest = tmp_path/'manifest.json'
    manifest.write_text(json.dumps({'cases': [dict(
        name=path.name, image=str(path), acceptable_statuses=[label],
        image_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
    )]}), encoding='utf8')
    return path, manifest


def run_views(manifest, output):
    script = Path(__file__).resolve().parents[1]/'scripts/evaluate_public_views.py'
    return subprocess.run([sys.executable, str(script), '--manifest', str(manifest),
                           '--out', str(output)], capture_output=True, text=True)


@pytest.mark.parametrize('label', ['absent', 'present', 'uncertain'])
def test_public_render_manifest_runs_all_five_views_without_relabelling(tmp_path, label):
    _, manifest = public_manifest(tmp_path, label)
    result = run_views(manifest, tmp_path/'results')
    assert result.returncode == 0, result.stderr
    report = json.loads((tmp_path/'results/results.json').read_text(encoding='utf8'))
    assert {r['transform'] for r in report['rows']['current']} == {
        'original', 'rotate90', 'inverted', 'longside320', 'longside640',
    }
    assert all(r['label'] == label and r['status'] == label
               for r in report['rows']['current'])
    assert {r['transform']: r['image_size'] for r in report['rows']['current']} == {
        'original': [960, 720], 'rotate90': [720, 960], 'inverted': [960, 720],
        'longside320': [320, 240], 'longside640': [640, 480],
    }
    assert report['summaries']['current']['cases'] == 5


def test_changed_render_is_rejected_before_evaluation(tmp_path):
    path, manifest = public_manifest(tmp_path)
    Image.new('RGB', (320, 90), 'black').save(path)
    result = run_views(manifest, tmp_path/'results')
    assert result.returncode != 0
    assert 'hash' in result.stderr.lower()
    assert not (tmp_path/'results/results.json').exists()
