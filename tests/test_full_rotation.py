"""Staff paper presence must not depend on the notebook's in-plane direction."""
import numpy as np
import cv2
import pytest
from PIL import Image, ImageDraw

from staff_presence import detect_image, detector


def homework():
    image = Image.new('RGB', (480, 260), 'white')
    draw = ImageDraw.Draw(image)
    for y in [80, 90, 100, 110, 120]:
        draw.line((35, y, 445, y), fill=(115, 115, 115))
    for x, y in [(80, 95), (155, 110), (245, 100), (350, 85)]:
        draw.ellipse((x-5, y-3, x+5, y+3), fill=(30, 55, 130))
        draw.line((x+4, y, x+3, y-28), fill=(30, 55, 130), width=2)
    draw.line([(60, 170), (80, 152), (90, 180), (110, 157), (135, 172)], fill=(30, 55, 130), width=2)
    return image


@pytest.mark.parametrize('angle', [30, 45, 60, 120, 135, 150, 225, 315])
def test_diagonal_homework_is_detected_with_source_coordinates(angle):
    image = homework().rotate(angle, expand=True, fillcolor='white')
    result = detect_image(image)
    assert result.status == 'present'
    assert result.image_size == list(image.size)
    assert any(region.status == 'present' for region in result.regions)
    for region in result.regions:
        assert all(0 <= x <= image.width and 0 <= y <= image.height for x,y in region.polygon)
        assert len(region.lines) == 5
        forward = cv2.getRotationMatrix2D((240,130), angle, 1)
        forward[:,2] += [(image.width-480)/2, (image.height-260)/2]
        inverse = cv2.invertAffineTransform(forward)
        lines = np.asarray(region.lines)
        source = np.concatenate([lines,np.ones((*lines.shape[:2],1))],axis=2) @ inverse.T
        np.testing.assert_allclose(np.sort(source[:,:,1].mean(axis=1)), [80,90,100,110,120], atol=3)


@pytest.mark.parametrize('angle', [45, 135])
def test_expanded_diagonal_view_contains_source_corners_and_inverse(angle):
    gray = np.full((80, 160), 255, dtype=np.uint8)
    gray[20:60, 30:130] = 0
    rotated, inverse = detector._orientation_view(gray, angle)
    forward = np.linalg.inv(inverse)
    corners = np.array([[0,0,1], [159,0,1], [159,79,1], [0,79,1]], dtype=float).T
    mapped = forward @ corners
    assert np.all(mapped[:2] >= -1e-9)
    assert np.all(mapped[0] <= rotated.shape[1]-1+1e-9)
    assert np.all(mapped[1] <= rotated.shape[0]-1+1e-9)
    np.testing.assert_allclose(inverse @ mapped, corners, atol=1e-8)
    assert rotated.min() == 0 and rotated.max() == 255


@pytest.mark.parametrize('angle', [45, 135, 225, 315])
def test_diagonal_disconnected_text_strokes_do_not_become_staff(angle):
    image = Image.new('RGB',(320,100),'white')
    draw = ImageDraw.Draw(image)
    for y in [20,30,40,50,60]:
        for x in range(20,300,6):
            draw.line((x,y,x+2,y),fill='black')
            draw.line((x,y-4,x,y),fill='black')
    assert detect_image(image.rotate(angle,expand=True,fillcolor='white')).status == 'absent'


@pytest.mark.parametrize('angle', [30, -30])
def test_translated_diagonal_grid_is_not_accepted(angle):
    tile = Image.new('RGB', (320, 80), 'white')
    draw = ImageDraw.Draw(tile)
    for y in [20, 28, 36, 44, 52]:
        draw.line((20,y,300,y), fill='black', width=2)
    for x in [20,300]:
        draw.line((x,20,x,52), fill='black', width=2)
    image = Image.new('RGB', (1400,320), 'white')
    image.paste(tile.rotate(angle,expand=True,fillcolor='white'), (1081,89))
    assert detect_image(image).status == 'uncertain'


@pytest.mark.parametrize('angle', [30, 60])
@pytest.mark.parametrize('gray', [240, 245])
def test_rotated_faint_sixth_rule_is_not_staff(angle, gray):
    image = Image.new('RGB',(320,180),'white')
    draw = ImageDraw.Draw(image)
    for y in [40,48,56,64,72]:
        draw.line((20,y,300,y), fill='black')
    draw.line((20,80,300,80), fill=(gray,gray,gray))
    assert detect_image(image.rotate(angle,expand=True,fillcolor='white')).status == 'absent'


@pytest.mark.parametrize('angle', [30,60])
@pytest.mark.parametrize('stems', [[149],[80,149,220]])
def test_grid_pen_strokes_without_heads_do_not_override_ambiguity(angle, stems):
    image = Image.new('RGB',(320,180),'white'); draw = ImageDraw.Draw(image)
    for y in [40,48,56,64,72]: draw.line((20,y,300,y),fill='black')
    for x in [20,300]: draw.line((x,40,x,72),fill='black')
    for x in stems: draw.line((x,40,x,60),fill='black')
    assert detect_image(image.rotate(angle,expand=True,fillcolor='white')).status == 'uncertain'


@pytest.mark.parametrize('angle', [30,45])
def test_short_staggered_pen_marks_are_not_a_complete_sixth_rule(angle):
    image = Image.new('RGB',(320,180),'white'); draw = ImageDraw.Draw(image)
    for y in [40,48,56,64,72]: draw.line((20,y,300,y),fill='black')
    for x in range(20,301): draw.point((x,79+(x//7)%3),fill='black')
    assert detect_image(image.rotate(angle,expand=True,fillcolor='white')).status == 'present'


@pytest.mark.parametrize('angle', [30,45,60,135,225,315])
@pytest.mark.parametrize('resample', [Image.Resampling.NEAREST,Image.Resampling.BICUBIC])
def test_faint_rotated_grid_retains_source_rail_evidence(angle, resample):
    image = Image.new('RGB',(480,280),'white'); draw = ImageDraw.Draw(image)
    for y in [60,70,80,90,100]:draw.line((30,y,450,y),fill=(120,120,120))
    for x in [30,240,450]:draw.line((x,60,x,100),fill=(120,120,120))
    assert detect_image(image.rotate(angle,resample=resample,expand=True,fillcolor='white')).status == 'uncertain'


def test_faint_grid_context_survives_partial_diagonal_candidate():
    image = Image.new('RGB',(480,280),'white'); draw = ImageDraw.Draw(image)
    for y in [60,70,80,90,100]:draw.line((30,y,450,y),fill=(230,230,230))
    for x in [30,240,450]:draw.line((x,60,x,100),fill=(230,230,230))
    assert detect_image(image.rotate(30,resample=Image.Resampling.BICUBIC,expand=True,fillcolor='white')).status == 'uncertain'


@pytest.mark.parametrize('background', [255,200,140])
def test_source_rail_endpoints_use_local_background_contrast(background):
    image = Image.new('L',(320,180),background); draw = ImageDraw.Draw(image)
    for y in [40,48,56,64,72]:draw.line((20,y,300,y),fill=background-80)
    for x in [20,300]:draw.line((x,40,x,72),fill=background-80)
    assert detector._source_grid_columns(np.asarray(image),15,306,40,72,8,np.eye(3)[:2],1)==(2,2)


def test_separate_diagonal_staff_is_not_swallowed_by_aligned_grid_context():
    image = Image.new('RGB',(1200,280),'white'); draw = ImageDraw.Draw(image)
    for y in [60,70,80,90,100]:
        draw.line((30,y,310,y),fill=(120,120,120))
        draw.line((810,y,1170,y),fill=(120,120,120))
    for x in [30,170,310]:draw.line((x,60,x,100),fill=(120,120,120))
    assert detect_image(image.rotate(30,expand=True,fillcolor='white')).status == 'present'
