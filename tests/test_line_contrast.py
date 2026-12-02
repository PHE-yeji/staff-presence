"""The five proposed positions need actual dark ridges, not filled bands."""
import numpy as np
import pytest
from PIL import Image, ImageDraw

from staff_presence import detector


def test_all_five_faint_ridges_have_horizontal_contrast():
    image = Image.new('L', (320, 90), 245)
    draw = ImageDraw.Draw(image)
    for y in [20, 30, 40, 50, 60]:
        draw.line((10, y, 310, y), fill=215)
    support = detector._gray_line_support(np.asarray(image), 20, 300,
                                           [20, 30, 40, 50, 60], 10)
    assert support == [1.0, 1.0, 1.0, 1.0, 1.0]


def test_a_filled_band_cannot_supply_the_missing_fifth_ridge():
    image = Image.new('L', (320, 90), 245)
    draw = ImageDraw.Draw(image)
    for y in [20, 30, 40, 50]:
        draw.line((10, y, 310, y), fill=215)
    draw.rectangle((10, 55, 310, 65), fill=215)
    support = detector._gray_line_support(np.asarray(image), 20, 300,
                                           [20, 30, 40, 50, 60], 10)
    assert len(support) == 5
    assert support[-1] == 0.0


def test_public_api_rejects_four_lines_and_a_filled_band():
    image = Image.new('RGB', (800, 120), 'white')
    draw = ImageDraw.Draw(image)
    for y in [20, 30, 40, 50]:
        draw.line((20, y, 780, y), fill='black')
    draw.rectangle((20, 55, 780, 65), fill='black')
    assert detector.detect_image(image).status == 'absent'


@pytest.mark.parametrize('notes', [False, True])
def test_sparse_single_column_dropouts_do_not_erase_a_staff(notes):
    image = Image.new('RGB', (1000, 650), 'white')
    draw = ImageDraw.Draw(image)
    for y in [200, 218, 236, 254, 272]:
        draw.line((70, y, 930, y), fill='black', width=2)
    if notes:
        for x in [160, 310, 460, 610, 760]:
            draw.ellipse((x-10, 212, x+10, 224), fill='black')
            draw.line((x+9, 173, x+9, 218), fill='black', width=2)
    for x in range(110, 930, 81):
        draw.line((x, 190, x, 280), fill='white')
    assert detector.detect_image(image).status == 'present'
