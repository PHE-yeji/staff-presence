"""Resolve faint structures without confusing blank grids or six-line ruling."""
import pytest
from PIL import Image, ImageDraw, ImageOps

from staff_presence import detect_image


def faint_rules(count=5, grid=False):
    image = Image.new('RGB', (320, 180), 'white')
    draw = ImageDraw.Draw(image)
    for i in range(count):
        draw.line((20, 40+i*8, 300, 40+i*8), fill=(245, 245, 245))
    if grid:
        for x in [20, 160, 300]:
            draw.line((x, 40, x, 40+(count-1)*8), fill=(245, 245, 245))
    return image


@pytest.mark.parametrize('inverted', [False, True])
@pytest.mark.parametrize('vertical', [False, True])
def test_faint_blank_staff_is_recovered_with_source_coordinates(inverted, vertical):
    image = faint_rules()
    if inverted:
        image = ImageOps.invert(image)
    if vertical:
        image = image.transpose(Image.Transpose.ROTATE_90)
    result = detect_image(image)
    assert result.status == 'present'
    assert result.has_staff is True
    assert result.diagnostics['grayscale_threshold_offset'] == 8
    assert result.image_size == list(image.size)
    assert len(result.regions[0].lines) == 5
    expected = [40, 19, 72, 300] if vertical else [20, 40, 301, 72]
    assert all(abs(actual-want) <= 3 for actual, want in zip(result.regions[0].bbox, expected))
    for region in result.regions:
        assert all(0 <= x <= image.width and 0 <= y <= image.height
                   for x, y in region.polygon)


@pytest.mark.parametrize('count', [4, 6])
def test_faint_other_ruling_is_not_promoted_to_five_lines(count):
    assert detect_image(faint_rules(count)).status == 'absent'


def test_faint_grid_remains_ambiguous():
    result = detect_image(faint_rules(grid=True))
    assert result.status == 'uncertain'
    assert result.has_staff is None


def fail_lower_threshold(monkeypatch):
    from staff_presence import detector
    original = detector._view_candidates

    def guarded(gray, config, pixel_scale=1, threshold_offset=12):
        if threshold_offset == 8:
            raise ValueError('simulated fallback processing failure')
        return original(gray, config, pixel_scale, threshold_offset)

    monkeypatch.setattr(detector, '_view_candidates', guarded)


def test_unneeded_fallback_failure_cannot_replace_a_primary_success(tmp_path, monkeypatch):
    from fixtures import ruled
    from staff_presence import detect
    image = ruled(spacing=8, notes=True).resize((280, 182), Image.Resampling.LANCZOS)
    path = tmp_path/'primary.png'
    image.save(path)
    fail_lower_threshold(monkeypatch)
    result = detect(path)
    assert result.status == 'present'
    assert result.error is None


def test_required_fallback_processing_failure_is_error_not_absent(tmp_path, monkeypatch):
    from staff_presence import detect
    path = tmp_path/'faint.png'
    faint_rules().save(path)
    fail_lower_threshold(monkeypatch)
    result = detect(path)
    assert result.status == 'error'
    assert result.has_staff is None
    assert result.error


def test_equal_rank_fallback_does_not_replace_primary_grid_evidence():
    from fixtures import ruled
    result = detect_image(ruled(grid=True))
    assert result.status == 'uncertain'
    assert result.diagnostics.get('grayscale_threshold_offset', 12) == 12
