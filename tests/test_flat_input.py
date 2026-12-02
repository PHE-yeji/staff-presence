"""Skip scans that cannot satisfy the existing grayscale contrast evidence."""
import pytest
from PIL import Image, ImageDraw

from staff_presence import detect, detect_image, detector


@pytest.mark.parametrize('kind', ['white', 'black', 'gradient8'])
def test_flat_background_does_not_require_view_preprocessing(tmp_path, monkeypatch, kind):
    if kind == 'gradient8':
        image = Image.linear_gradient('L').resize((320, 180)).point(lambda x: 247+x*8//255).convert('RGB')
    else:
        image = Image.new('RGB', (320, 180), kind)
    path = tmp_path/'flat.png'
    image.save(path)

    def fail_preparation(*args, **kwargs):
        raise ValueError('view preprocessing is unnecessary for flat inputs')

    monkeypatch.setattr(detector, '_scan_view', fail_preparation)
    result = detect(path)
    assert result.status == 'absent'
    assert result.has_staff is False
    assert result.error is None
    assert result.diagnostics['working_size'] == [320, 180]
    assert result.diagnostics['sampling_magnification'] == 1
    assert result.diagnostics.get('grayscale_threshold_offset', 12) == 12


def test_flat_large_input_preserves_normalized_size_metadata():
    result = detect_image(Image.new('RGB', (4000, 2600), 'white'))
    assert result.status == 'absent'
    assert result.image_size == [4000, 2600]
    assert result.diagnostics['working_size'] == [2600, 1690]


def test_nine_level_staff_contrast_is_not_skipped():
    image = Image.new('RGB', (320, 180), 'white')
    draw = ImageDraw.Draw(image)
    for y in [40, 56, 72, 88, 104]:
        draw.line((20, y, 300, y), fill=(246, 246, 246))
    assert detect_image(image).status == 'present'
