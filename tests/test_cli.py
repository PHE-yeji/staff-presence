import json
from staff_presence.cli import main
from fixtures import ruled


def test_batch_json_preserves_error_and_writes_overlay(tmp_path):
    path=tmp_path/'中文谱.png';ruled().save(path)
    output=tmp_path/'outputs/result.json'
    code=main([str(path),str(tmp_path/'missing.png'),'--json',str(output)])
    assert code==2
    result=json.loads(output.read_text(encoding='utf8'))
    assert [r['status'] for r in result['results']]==['present','error']
    overlay=tmp_path/'outputs/overlay.png'
    assert main([str(path),'--overlay',str(overlay)])==0
    assert overlay.is_file()


def test_input_directory_ignores_nonimages(tmp_path):
    ruled().save(tmp_path/'staff.png')
    (tmp_path/'notes.txt').write_text('hello')
    assert main(['--input-dir',str(tmp_path),'--json',str(tmp_path/'result.json')])==0
    data=json.loads((tmp_path/'result.json').read_text())
    assert len(data['results'])==1


def test_cli_does_not_replace_source(tmp_path):
    import pytest
    path=tmp_path/'staff.png';ruled().save(path)
    original=path.read_bytes()
    with pytest.raises(SystemExit):main([str(path),'--overlay',str(path)])
    assert path.read_bytes()==original


def test_empty_directory_is_an_error(tmp_path):
    import pytest
    with pytest.raises(SystemExit):main(['--input-dir',str(tmp_path)])
