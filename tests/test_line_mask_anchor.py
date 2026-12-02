"""Horizontal extraction must retain support at one-pixel outer borders."""
import numpy as np
import pytest
from PIL import Image, ImageDraw, ImageOps

from staff_presence import detect_image, detector


@pytest.mark.parametrize('width', [320, 462, 484])
def test_horizontal_mask_preserves_exact_run_endpoints(width):
    binary = np.zeros((100, width), dtype=np.uint8)
    binary[40, 20:width-20] = 255
    expected = binary.copy()
    np.testing.assert_array_equal(detector._line_mask(binary), expected)


def thin_rules(ink, borders):
    image = Image.new('RGB', (320, 180), 'white')
    draw = ImageDraw.Draw(image)
    for y in [40, 48, 56, 64, 72]:
        draw.line((20, y, 300, y), fill=(ink,)*3)
    if borders:
        for x in [20, 300]:
            draw.line((x, 40, x, 72), fill=(ink,)*3)
    return image


@pytest.mark.parametrize('ink', [0, 245])
@pytest.mark.parametrize('inverted', [False, True])
@pytest.mark.parametrize('vertical', [False, True])
def test_two_outer_grid_borders_remain_ambiguous(ink, inverted, vertical):
    image = thin_rules(ink, borders=True)
    if inverted:
        image = ImageOps.invert(image)
    if vertical:
        image = image.transpose(Image.Transpose.ROTATE_90)
    result = detect_image(image)
    assert result.status == 'uncertain'
    assert result.has_staff is None
    assert result.regions
    assert all(r.reason == 'five_lines_with_grid_crossings' for r in result.regions)
    expected_bbox = [40, 18, 72, 299] if vertical else [20, 40, 301, 72]
    assert all(r.bbox == expected_bbox for r in result.regions)
    assert result.diagnostics['polarity_inverted'] is inverted
    assert result.diagnostics['rotation_correction_degrees'] == (90 if vertical else 0)
    assert result.diagnostics.get('grayscale_threshold_offset', 12) == (8 if ink == 245 else 12)


@pytest.mark.parametrize('ink', [0, 245])
@pytest.mark.parametrize('inverted', [False, True])
@pytest.mark.parametrize('vertical', [False, True])
def test_borderless_staff_has_exact_source_support(ink, inverted, vertical):
    image = thin_rules(ink, borders=False)
    if inverted:
        image = ImageOps.invert(image)
    if vertical:
        image = image.transpose(Image.Transpose.ROTATE_90)
    result = detect_image(image)
    assert result.status == 'present'
    assert result.regions[0].bbox == ([40, 18, 72, 299] if vertical else [20, 40, 301, 72])
    # Stored right endpoints are exclusive. After the quarter-turn, the
    # inverse pixel-coordinate transform maps x=301 to y=319-301=18.
    expected_lines = ([[[y, 299], [y, 18]] for y in [40, 48, 56, 64, 72]] if vertical
                      else [[[20, y], [301, y]] for y in [40, 48, 56, 64, 72]])
    assert result.regions[0].lines == expected_lines
