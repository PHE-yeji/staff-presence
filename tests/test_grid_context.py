"""Only the same contained source staff inherits known grid ambiguity."""
import numpy as np
import pytest
from PIL import Image, ImageDraw

from staff_presence import detect_image, detector


def region(left=20, right=300, top=40, spacing=8, angle=0):
    lines = np.array([[[left, top+i*spacing], [right, top+i*spacing]] for i in range(5)], dtype=float)
    if angle:
        a = np.deg2rad(angle)
        lines = lines @ np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]]).T
    return detector.StaffRegion(
        bbox=[float(lines[:,:,0].min()), float(lines[:,:,1].min()), float(lines[:,:,0].max()), float(lines[:,:,1].max())],
        polygon=[lines[0,0].tolist(), lines[0,1].tolist(), lines[-1,1].tolist(), lines[-1,0].tolist()],
        lines=lines.tolist(), spacing_pixels=spacing, line_support=[1]*5,
        status='uncertain', reason='five_lines_with_grid_crossings')


@pytest.mark.parametrize('angle', [0, 7, 90])
def test_shorter_aligned_source_staff_inherits_grid_context(angle):
    assert detector._within_grid_context(region(60, 260, angle=angle), region(angle=angle))


@pytest.mark.parametrize('candidate', [region(320, 600), region(top=100), region(0, 600), region(spacing=12)])
def test_unrelated_or_more_extensive_staff_does_not_inherit_grid_context(candidate):
    assert not detector._within_grid_context(candidate, region())


def test_separate_blank_staff_can_confirm_an_image_containing_a_grid():
    image = Image.new('RGB', (640, 300), 'white')
    draw = ImageDraw.Draw(image)
    for y in [40, 48, 56, 64, 72]:
        draw.line((20, y, 300, y), fill='black')
    for x in [20, 300]:
        draw.line((x, 40, x, 72), fill='black')
    for y in [190, 198, 206, 214, 222]:
        draw.line((340, y, 620, y), fill='black')
    assert detect_image(image).status == 'present'


@pytest.mark.parametrize('start,end,expected', [(20, 60, 2), (10, 60, 0), (20, 72, 0), (30, 50, 0)])
def test_only_complete_rules_ending_at_staff_boundaries_supply_context(start, end, expected):
    binary = np.zeros((100, 320), dtype=np.uint8)
    binary[start:end+1, 20] = 255
    binary[start:end+1, 300] = 255
    assert detector._bounded_grid_columns(binary, 10, 310, 20, 60, 10) == expected


@pytest.mark.parametrize('start,end', [(38, 70), (42, 74)])
def test_bounded_rule_endpoint_tolerance_is_symmetric(start, end):
    binary = np.zeros((120, 320), dtype=np.uint8)
    binary[start:end+1, 20] = 255
    binary[start:end+1, 300] = 255
    assert detector._bounded_grid_columns(binary, 10, 310, 40, 72, 8) == 2


@pytest.mark.parametrize('heads,expected', [(0, 'uncertain'), (2, 'uncertain'), (3, 'present')])
def test_grid_context_requires_independent_symbol_evidence_to_be_overridden(heads, expected):
    candidate = region(60, 260)
    candidate.status = 'present'
    candidate.notehead_like_components = heads
    detector._preserve_grid_context([candidate], [region()])
    assert candidate.status == expected


def test_grid_context_does_not_persist_between_images():
    from test_skew_grid_heads import grid_or_staff
    assert detect_image(grid_or_staff().rotate(2, expand=True, fillcolor='white')).status == 'uncertain'
    assert detect_image(grid_or_staff(borders=False)).status == 'present'
