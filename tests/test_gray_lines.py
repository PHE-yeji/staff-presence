"""Distinguish continuous faint staff lines from closed-up letter strokes."""
import pytest
from PIL import Image, ImageDraw

from staff_presence import detect_image


@pytest.mark.parametrize('stroke,gap', [(2, 1), (2, 2), (3, 1), (3, 2)])
def test_disconnected_letter_baselines_are_not_staff_lines(stroke, gap):
    image = Image.new('RGB', (320, 90), 'white')
    draw = ImageDraw.Draw(image)
    for y in [20, 30, 40, 50, 60]:
        for x in range(20, 300, stroke+gap):
            draw.line((x, y, x+stroke-1, y), fill='black')
            draw.line((x, y-4, x, y), fill='black')
    assert detect_image(image).status == 'absent'


@pytest.mark.parametrize('level', [220, 230])
def test_faint_staff_lines_survive_nearby_dark_notes(level):
    image = Image.new('RGB', (320, 40), 'white')
    draw = ImageDraw.Draw(image)
    for y in [11, 15, 18, 22, 25]:
        draw.line((10, y, 310, y), fill=(level, level, level))
    for i, x in enumerate(range(25, 300, 15)):
        y = [15, 18, 22][i % 3]
        draw.ellipse((x-2, y-1, x+2, y+1), fill='black')
        draw.line((x+2, y-9, x+2, y), fill='black')
    result = detect_image(image)
    assert result.status == 'present'
    assert result.image_size == [320, 40]
    for region in result.regions:
        assert len(region.lines) == 5
        assert all(0 <= x <= 320 and 0 <= y <= 40 for x, y in region.polygon)


def test_both_outer_grid_borders_remain_in_crossing_check():
    image = Image.new('RGB', (320, 90), 'white')
    draw = ImageDraw.Draw(image)
    for y in [20, 30, 40, 50, 60]:
        draw.line((20, y, 300, y), fill='black', width=2)
    for x in [20, 300]:
        draw.line((x, 20, x, 60), fill='black', width=2)
    assert detect_image(image).status == 'uncertain'


def test_faint_complete_grid_near_dark_cell_strokes_is_uncertain():
    image = Image.new('RGB', (320, 90), 'white')
    draw = ImageDraw.Draw(image)
    for y in [20, 30, 40, 50, 60]:
        draw.line((10, y, 310, y), fill=(230, 230, 230))
    for x in [60, 160, 260]:
        draw.line((x, 20, x, 60), fill=(230, 230, 230))
    for x in range(25, 296, 15):
        draw.line((x, 25, x, 55), fill='black')
    assert detect_image(image).status == 'uncertain'


@pytest.mark.parametrize('ys,status', [
    ([11, 13, 16, 18, 21], 'present'),
    ([11, 13, 16, 18, 21, 23], 'absent'),
])
def test_magnification_keeps_original_pixel_quantization_tolerance(ys, status):
    image = Image.new('RGB', (320, 60), 'white')
    draw = ImageDraw.Draw(image)
    for y in ys:
        draw.line((270, y, 310, y), fill='black')
    assert detect_image(image).status == status
