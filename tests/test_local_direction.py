"""A page may contain staff groups with different directions after photography."""
import pytest
import cv2
import numpy as np
from PIL import Image, ImageDraw
from staff_presence import detect_image, DetectorConfig


def mixed_directions(lower_count=5, grid=False):
    image = Image.new('RGB', (960, 680), (220, 220, 220))
    draw = ImageDraw.Draw(image)
    # Six upper rules must be rejected even when they dominate global skew.
    for y in range(55, 175, 20):
        draw.line((40, y, 920, y+55), fill=(90, 90, 90), width=2)
    for n in range(lower_count):
        y = 360+n*20
        draw.line((40, y, 920, y-40), fill=(90, 90, 90), width=2)
    if grid:
        for x in [40, 480, 920]:
            y = 360-(x-40)/22
            draw.line((x, y, x+4, y+80), fill=(90, 90, 90), width=2)
    return image


@pytest.mark.parametrize('angle', [0, 15, 30, 60, 135, 225])
def test_local_staff_direction_survives_dominant_six_rule_direction(angle):
    image = mixed_directions().rotate(angle, resample=Image.Resampling.BICUBIC,
                                      expand=True, fillcolor='white')
    result = detect_image(image)
    assert result.status == 'present'
    assert all(0 <= x <= image.width and 0 <= y <= image.height
               for region in result.regions for x, y in region.polygon)
    forward = cv2.getRotationMatrix2D((480, 340), angle, 1)
    forward[:, 2] += [(image.width-960)/2, (image.height-680)/2]
    inverse = cv2.invertAffineTransform(forward)
    for region in result.regions:
        lines = np.asarray(region.lines)
        assert np.all(np.linalg.norm(lines[:, 1]-lines[:, 0], axis=1) > 100)
        source = np.concatenate([lines, np.ones((*lines.shape[:2], 1))], axis=2) @ inverse.T
        # Remove the known lower panel's slope, checking both endpoints of
        # every rule. Bounds alone would accept a collapsed/clipped polygon.
        levels = source[:, :, 1] + (source[:, :, 0]-40)/22
        levels = levels[np.argsort(levels.mean(axis=1))]
        np.testing.assert_allclose(levels, np.repeat(np.arange(360, 460, 20)[:, None], 2, axis=1), atol=3)


@pytest.mark.parametrize('angle', [0, 30, 135])
def test_local_directions_do_not_hide_sixth_rules(angle):
    image = mixed_directions(lower_count=6).rotate(
        angle, resample=Image.Resampling.BICUBIC, expand=True, fillcolor='white')
    assert detect_image(image).status == 'absent'


@pytest.mark.parametrize('angle', [0, 30, 135])
def test_local_grid_direction_keeps_complete_rail_context(angle):
    image = mixed_directions(grid=True).rotate(
        angle, resample=Image.Resampling.BICUBIC, expand=True, fillcolor='white')
    assert detect_image(image).status != 'present'


@pytest.mark.parametrize('upper,lower,limit', [(12, -4, 25), (4, -4, 5)])
def test_local_correction_limit_applies_to_final_residual(upper, lower, limit):
    image = Image.new('RGB', (1000, 800), (220, 220, 220))
    draw = ImageDraw.Draw(image)
    for top, count, angle in [(100, 6, upper), (500, 5, lower)]:
        dy = np.tan(np.radians(angle))*800
        for n in range(count):
            y = top+n*20
            draw.line((100, y, 900, y+dy), fill=(90, 90, 90), width=2)
    result = detect_image(image, DetectorConfig(max_skew_degrees=limit))
    assert result.status == 'present'
    assert abs(result.deskew_degrees) <= limit
