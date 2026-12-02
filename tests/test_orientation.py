import numpy as np
import pytest
from PIL import Image, ImageDraw, ImageOps

from staff_presence import detect_image
from fixtures import ruled


@pytest.mark.parametrize('angle',[15,-15,23,-23])
def test_moderate_skew_is_detected(angle):
    image=ruled(notes=True).rotate(angle,expand=True,fillcolor='white')
    result=detect_image(image)
    assert result.status=='present'
    assert abs(abs(result.deskew_degrees)-abs(angle))<1


@pytest.mark.parametrize('notes',[False,True])
def test_quarter_turn_staff_and_coordinate_mapping(notes):
    image=ruled(notes=notes).transpose(Image.Transpose.ROTATE_90)
    result=detect_image(image)
    assert result.status=='present'
    assert result.image_size==[650,1000]
    assert result.diagnostics['rotation_correction_degrees']==90
    region=result.regions[0]
    assert abs(region.bbox[0]-200)<5
    assert abs(region.bbox[2]-272)<5
    assert abs(region.bbox[1]-69)<5
    assert abs(region.bbox[3]-930)<5
    assert all(len(line)==2 for line in region.lines)


def test_inverted_staff():
    result=detect_image(ImageOps.invert(ruled(notes=True)))
    assert result.status=='present'
    assert result.diagnostics['polarity_inverted'] is True


@pytest.mark.parametrize('rotate',[False,True])
def test_dark_ruled_paper_does_not_become_staff(rotate):
    image=ImageOps.invert(ruled(count=6))
    if rotate:image=image.transpose(Image.Transpose.ROTATE_90)
    assert detect_image(image).status=='absent'


def test_dark_blank_image_is_absent():
    assert detect_image(Image.new('RGB',(700,900),'black')).status=='absent'


def test_sideways_grid_remains_uncertain():
    image=ruled(grid=True).transpose(Image.Transpose.ROTATE_90)
    assert detect_image(image).status=='uncertain'
