"""Download public benchmark controls, with pinned hashes and explicit labels."""
import argparse
import hashlib
import json
import shutil
import subprocess
import urllib.request
from pathlib import Path


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--sources',type=Path,default=Path(__file__).resolve().parents[1]/'datasets/public-controls.json')
    parser.add_argument('--out',required=True,type=Path)
    parser.add_argument('--pdftoppm',default=shutil.which('pdftoppm'))
    args=parser.parse_args()
    if not args.pdftoppm:
        parser.error('Poppler pdftoppm is required to render the public PDF controls')
    args.out.mkdir(parents=True,exist_ok=False)
    specification=json.loads(args.sources.read_text(encoding='utf8'))
    manifest=[]
    for source in specification['sources']:
        label=source.get('label','absent')
        if label not in ['absent','present','uncertain']:
            raise ValueError(f'Unsupported source label: {label}')
        request=urllib.request.Request(source['url'],headers={'User-Agent':'staff-presence-benchmark/0.2'})
        with urllib.request.urlopen(request,timeout=30) as response:
            data=response.read(3_000_001)
        if len(data)>3_000_000:
            raise ValueError(f'Unexpected source size: {source["name"]}')
        digest=hashlib.sha256(data).hexdigest()
        if digest!=source['sha256']:
            raise ValueError(f'Source changed: {source["name"]}; review before updating the pinned hash')
        target=args.out/source['name'];target.write_bytes(data)
        if target.suffix.lower()=='.pdf':
            subprocess.run([args.pdftoppm,'-r',str(specification['render_dpi']),'-png',str(target),str(target.with_suffix(''))],check=True)
            images=sorted(args.out.glob(target.stem+'-*.png'))
        else:
            images=[target]
        for image in images:
            manifest.append(dict(name=image.name,image=str(image.resolve()),kind='user_score_public' if label=='present' else 'negative',
                acceptable_statuses=[label],source_url=source['url'],source_sha256=digest,
                image_sha256=hashlib.sha256(image.read_bytes()).hexdigest()))
    (args.out/'manifest.json').write_text(json.dumps(dict(cases=manifest),ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps(dict(images=len(manifest),directory=str(args.out.resolve()))))

if __name__=='__main__':main()
