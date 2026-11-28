"""A sixth supported rule must not disappear merely at binarization."""
import pytest
from PIL import Image, ImageDraw

from staff_presence import detect_image


@pytest.mark.parametrize('sixth_y', [182, 290])
def test_faint_full_width_sixth_line_is_not_a_five_line_staff(sixth_y):
    image = Image.new('RGB', (1000, 650), 'white')
    draw = ImageDraw.Draw(image)
    for y in [200, 218, 236, 254, 272]:
        draw.line((70, y, 930, y), fill='black', width=2)
    draw.line((70, sixth_y, 930, sixth_y), fill=(245, 245, 245))
    assert detect_image(image).status == 'absent'


@pytest.mark.parametrize('extra_y', [182, 290])
def test_short_faint_ledger_fragment_does_not_remove_a_staff(extra_y):
    image = Image.new('RGB', (1000, 650), 'white')
    draw = ImageDraw.Draw(image)
    for y in [200, 218, 236, 254, 272]:
        draw.line((70, y, 930, y), fill='black', width=2)
    draw.line((170, extra_y, 260, extra_y), fill=(245, 245, 245))
    assert detect_image(image).status == 'present'


@pytest.mark.parametrize('sixth_y,ys', [
    (0, [18, 36, 54, 72, 90]),
    (649, [559, 577, 595, 613, 631]),
])
def test_faint_sixth_rule_at_image_border_uses_available_background(sixth_y, ys):
    image = Image.new('RGB', (1000, 650), 'white')
    draw = ImageDraw.Draw(image)
    for y in ys:
        draw.line((70, y, 930, y), fill='black', width=2)
    draw.line((70, sixth_y, 930, sixth_y), fill=(245, 245, 245))
    assert detect_image(image).status == 'absent'


@pytest.mark.parametrize('sixth_y', [17, 32])
def test_quantized_sixth_rule_is_checked_near_fractional_expected_position(sixth_y):
    image = Image.new('RGB', (320, 100), 'white')
    draw = ImageDraw.Draw(image)
    for y in [20, 22, 25, 27, 30]:
        draw.line((20, y, 300, y), fill='black')
    draw.line((20, sixth_y, 300, sixth_y), fill=(245, 245, 245))
    assert detect_image(image).status == 'absent'
