"""A paired evaluation must notice geometry changes despite equal statuses."""
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image
import pytest


@pytest.mark.parametrize('changed', [False, True])
def test_paired_comparison_includes_image_geometry(tmp_path, changed):
    image = tmp_path/'blank.png'
    Image.new('RGB', (320, 90), 'white').save(image)
    import hashlib
    manifest = tmp_path/'manifest.json'
    manifest.write_text(json.dumps({'cases': [dict(name='blank.png', image=str(image),
        image_sha256=hashlib.sha256(image.read_bytes()).hexdigest(), acceptable_statuses=['absent'])]}))
    baseline = tmp_path/'baseline.py'
    baseline.write_text('from staff_presence import detect_image as real\n'
                        'def detect_image(image):\n'
                        '    result = real(image)\n'
                        + ('    result.image_size[0] += 1\n' if changed else '')
                        + '    return result\n')
    out = tmp_path/'out'
    script = Path(__file__).resolve().parents[1]/'scripts/evaluate_public_views.py'
    result = subprocess.run([sys.executable, str(script), '--manifest', str(manifest),
        '--out', str(out), '--baseline-module', str(baseline)], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    report = json.loads((out/'results.json').read_text(encoding='utf8'))
    assert report['summaries']['current']['passed'] == 5
    assert report['summaries']['baseline']['passed'] == 5
    assert report['semantic_output_comparison']['equal'] == (0 if changed else 5)
    assert len(report['semantic_output_comparison']['different']) == (5 if changed else 0)
    assert all(row['semantic_output_equals_baseline'] is not changed
               for row in report['rows']['current'])
