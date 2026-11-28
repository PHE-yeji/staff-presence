"""Deskewed line aliasing must not supply musical-symbol evidence."""
import pytest
import numpy as np
from PIL import Image, ImageDraw, ImageOps

from staff_presence import detect_image, detector


def grid_or_staff(*, notes=False, borders=True):
    image = Image.new('RGB', (320, 180), 'white')
    draw = ImageDraw.Draw(image)
    for y in [40, 48, 56, 64, 72]:
        draw.line((20, y, 300, y), fill='black')
    if borders:
        for x in [20, 300]:
            draw.line((x, 40, x, 72), fill='black')
    if notes:
        for x, y in [(65, 48), (145, 60), (235, 64)]:
            draw.ellipse((x-4, y-3, x+4, y+3), fill='black')
            draw.line((x+4, y, x+4, y-20), fill='black')
    return image


@pytest.mark.parametrize('angle', [-7, -2, 2, 7])
@pytest.mark.parametrize('inverted', [False, True])
def test_tilted_blank_grid_is_not_confirmed_by_line_fragments(angle, inverted):
    image = grid_or_staff().rotate(angle, expand=True, fillcolor='white')
    if inverted:
        image = ImageOps.invert(image)
    result = detect_image(image)
    assert result.status == 'uncertain'
    assert result.has_staff is None


@pytest.mark.parametrize('angle', [-7, -2, 2, 7])
@pytest.mark.parametrize('notes,borders', [(True, True), (False, False)])
def test_tilted_music_or_borderless_staff_remains_present(angle, notes, borders):
    image = grid_or_staff(notes=notes, borders=borders).rotate(angle, expand=True, fillcolor='white')
    assert detect_image(image).status == 'present'


@pytest.mark.parametrize('right', [300, 980])
def test_thin_heads_with_stems_remain_present_on_a_large_canvas(right):
    image = Image.new('RGB', (1000, 180), 'white')
    draw = ImageDraw.Draw(image)
    for y in [40, 48, 56, 64, 72]:
        draw.line((20, y, right, y), fill='black')
    for x in [20, right]:
        draw.line((x, 40, x, 72), fill='black')
    for x, y in [(65, 48), (145, 60), (235, 64)]:
        draw.ellipse((x-3, y-1, x+3, y+1), fill='black')
        draw.line((x+3, y, x+3, y-20), fill='black')
    assert detect_image(image).status == 'present'


@pytest.mark.parametrize('gap,expected', [(0, 3), (1, 0)])
def test_thin_body_rescue_requires_local_stem_contact(gap, expected):
    image = Image.new('L', (320, 180), 0)
    draw = ImageDraw.Draw(image)
    for x in [65, 145, 235]:
        draw.ellipse((x-3, 47, x+3, 49), fill=255)
        stem_x = x+3 if gap == 0 else x+5
        draw.line((stem_x, 28, stem_x, 48), fill=255)
    assert detector._notehead_like_components(np.asarray(image), 20, 300, 40, 72, 8) == expected
