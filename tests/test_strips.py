from PIL import Image, ImageDraw
import pytest
from staff_presence import detect_image


@pytest.mark.parametrize('vertical',[False,True])
def test_short_staff_strip_is_valid_input(vertical):
    image=Image.new('RGB',(320,40),'white')
    draw=ImageDraw.Draw(image)
    for line in range(5):draw.line((12,10+line*4,308,10+line*4),fill='black',width=1)
    if vertical:image=image.transpose(Image.Transpose.ROTATE_90)
    result=detect_image(image)
    assert result.status=='present'
    assert result.error is None
    assert result.image_size==list(image.size)


def test_short_blank_strip_is_absent_not_a_processing_error():
    result=detect_image(Image.new('RGB',(320,40),'white'))
    assert result.status=='absent'


@pytest.mark.parametrize('size',[(24,24),(320,4),(4,320)])
def test_unusable_dimensions_remain_errors(size):
    result=detect_image(Image.new('RGB',size,'white'))
    assert result.status=='error' and result.has_staff is None
