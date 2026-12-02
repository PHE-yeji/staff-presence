import numpy as np
import pytest
from PIL import Image, ImageDraw, ImageFont

from staff_presence import detect, detect_image
from fixtures import canvas, ruled


@pytest.mark.parametrize("notes", [False, True])
def test_five_line_staff_includes_blank_paper(notes):
    result=detect_image(ruled(notes=notes))
    assert result.status=="present"
    assert result.has_staff is True
    assert len(result.regions)==1
    assert len(result.regions[0].lines)==5


@pytest.mark.parametrize("count", [1, 4, 6, 8, 15, 25])
def test_other_rulings_are_not_positive(count):
    assert detect_image(ruled(count)).status=="absent"


def test_grid_is_uncertain_rather_than_positive():
    result=detect_image(ruled(grid=True))
    assert result.status=="uncertain"
    assert result.has_staff is None
    assert any("grid" in r.reason for r in result.regions)


def test_music_notes_distinguish_staff_barlines_from_an_empty_grid():
    assert detect_image(ruled(grid=True,notes=True)).status=="present"


def test_blank_image_is_absent():
    assert detect_image(canvas()).status=="absent"


@pytest.mark.parametrize("text", ["Ordinary text without musical staves.", "1  2  3  5 | 6  5  3 - |"])
def test_regular_text_rows_are_absent(text):
    image=canvas()
    draw=ImageDraw.Draw(image)
    font=ImageFont.load_default(size=24)
    for row in range(12):
        draw.text((30,20+row*48),text,font=font,fill="black")
    assert detect_image(image).status=="absent"


@pytest.mark.parametrize("angle", [-7, -2, 2, 7])
def test_rotated_staff_and_original_coordinate_bounds(angle):
    source=ruled(notes=True)
    source=source.rotate(angle,expand=True,fillcolor="white")
    result=detect_image(source)
    assert result.status=="present"
    region=result.regions[0]
    assert abs(abs(result.deskew_degrees)-abs(angle))<1
    for x,y in region.polygon:
        assert 0<=x<=source.width and 0<=y<=source.height
    assert region.bbox[2]-region.bbox[0]>750


def test_spectrum_only_in_small_area():
    assert detect_image(ruled(box=(400,200,650))).status=="present"


def test_two_separated_staves():
    first=ruled(notes=True)
    second=ruled(box=(70,420,930))
    combined=Image.fromarray(np.minimum(np.asarray(first),np.asarray(second)))
    assert len(detect_image(combined).regions)==2


def test_low_contrast_staff():
    image=ruled().convert("L").point(lambda x:180 if x<128 else 225)
    assert detect_image(image).status=="present"


def test_transparent_background_is_white(tmp_path):
    image=ruled().convert("RGBA")
    data=np.asarray(image).copy()
    data[data[:,:,0]>200,3]=0
    p=tmp_path/'transparent.png';Image.fromarray(data).save(p)
    assert detect(p).status=="present"


def test_invalid_file_is_error_not_absent(tmp_path):
    path=tmp_path/'bad.png';path.write_bytes(b'not an image')
    result=detect(path)
    assert result.status=="error" and result.has_staff is None
    assert result.error


def test_nonexistent_file_is_error(tmp_path):
    assert detect(tmp_path/'missing.png').status=="error"


def test_regions_are_in_input_resolution():
    source=ruled().resize((4000,2600))
    result=detect_image(source)
    assert result.status=="present"
    assert result.image_size==[4000,2600]
    assert abs(result.regions[0].bbox[0]-280)<20
    assert abs(result.regions[0].bbox[2]-3720)<20


def test_exif_orientation_uses_displayed_coordinates(tmp_path):
    image=ruled().transpose(Image.Transpose.ROTATE_90)
    exif=Image.Exif();exif[274]=6
    path=tmp_path/'exif.jpg';image.save(path,exif=exif,quality=95)
    result=detect(path)
    assert result.status=='present'
    assert result.image_size==[1000,650]


def test_multiframe_input_is_an_error(tmp_path):
    path=tmp_path/'pages.tiff'
    ruled().save(path,save_all=True,append_images=[canvas()])
    assert detect(path).status=='error'


def test_tiny_image_is_an_error():
    result=detect_image(canvas((24,24)))
    assert result.status=='error' and result.has_staff is None


def test_region_evidence_is_json_serializable():
    import json
    value=detect_image(ruled(notes=True,grid=True)).to_dict()
    assert json.loads(json.dumps(value))['has_staff'] is True
    assert value['diagnostics']['calibrated_probability'] is False


def test_table_with_cell_text_remains_uncertain():
    image=ruled(grid=True)
    draw=ImageDraw.Draw(image)
    font=ImageFont.load_default(size=12)
    for row in range(4):
        draw.text((150,202+row*18),'ABC 123',font=font,fill='black')
        draw.text((600,202+row*18),'Values',font=font,fill='black')
    assert detect_image(image).status=='uncertain'


def test_skewed_blank_paper_is_present():
    assert detect_image(ruled().rotate(5,expand=True,fillcolor='white')).status=='present'


def test_short_visible_staff_fragment_in_large_image():
    image=ruled(size=(1200,800),box=(480,200,550),spacing=5)
    result=detect_image(image)
    assert result.status=='present'
    assert any(r.bbox[0]>=470 and r.bbox[2]<=560 for r in result.regions)


def test_resolved_low_resolution_lines_two_to_three_pixels_apart():
    image=canvas((320,100));draw=ImageDraw.Draw(image)
    for y in [20,22,25,27,30]:
        draw.line((20,y,300,y),fill='black',width=1)
    assert detect_image(image).status=='present'


def test_unequal_table_rules_do_not_form_a_staff():
    image=canvas((1200,800));draw=ImageDraw.Draw(image)
    for y in [200,236,263,299,335]:
        draw.line((150,y,850,y),fill='black',width=2)
    assert detect_image(image).status=='absent'


def test_downsampled_printed_staff_recovers_with_multiscale_evidence():
    image=ruled(spacing=8,notes=True).resize((280,182),Image.Resampling.LANCZOS)
    result=detect_image(image)
    assert result.status=='present'
    assert result.image_size==[280,182]
    assert all(0<=x<=280 and 0<=y<=182 for r in result.regions for x,y in r.polygon)


def test_small_grid_intersections_are_not_noteheads():
    image=ruled(grid=True,spacing=25,size=(1200,800),box=(60,220,1140))
    image.thumbnail((320,320))
    assert detect_image(image).status=='uncertain'
