import hashlib
import importlib.util
import io
import json
from pathlib import Path
import sys
import pytest
from fixtures import ruled


def load_downloader():
    path=Path(__file__).resolve().parents[1]/'scripts/prepare_public_controls.py'
    spec=importlib.util.spec_from_file_location('test_public_downloader',path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize('label',['present','absent','uncertain'])
def test_downloader_preserves_human_source_label(tmp_path,monkeypatch,label):
    module=load_downloader();buffer=io.BytesIO();ruled().save(buffer,format='PNG');data=buffer.getvalue()
    sources=tmp_path/'sources.json';out=tmp_path/'out'
    sources.write_text(json.dumps({'render_dpi':108,'sources':[dict(name='sample.png',url='https://example.invalid/sample.png',
        label=label,sha256=hashlib.sha256(data).hexdigest())]}))
    monkeypatch.setattr(module.urllib.request,'urlopen',lambda *a,**k:io.BytesIO(data))
    monkeypatch.setattr(sys,'argv',['prepare', '--sources',str(sources),'--out',str(out),'--pdftoppm','unused'])
    module.main()
    row=json.loads((out/'manifest.json').read_text())['cases'][0]
    assert row['acceptable_statuses']==[label]
    assert row['kind']==('user_score_public' if label=='present' else 'negative')


def test_changed_public_source_is_rejected_before_use(tmp_path,monkeypatch):
    module=load_downloader();sources=tmp_path/'sources.json';out=tmp_path/'out'
    sources.write_text(json.dumps({'render_dpi':108,'sources':[dict(name='sample.png',url='https://example.invalid/sample.png',
        label='absent',sha256='not-the-downloaded-content')]}))
    monkeypatch.setattr(module.urllib.request,'urlopen',lambda *a,**k:io.BytesIO(b'changed content'))
    monkeypatch.setattr(sys,'argv',['prepare','--sources',str(sources),'--out',str(out),'--pdftoppm','unused'])
    with pytest.raises(ValueError,match='Source changed'):module.main()
    assert not (out/'sample.png').exists()
