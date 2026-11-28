import argparse
import json
from pathlib import Path

from PIL import ImageDraw
from .detector import detect, open_image

EXTENSIONS={'.png','.jpg','.jpeg','.webp','.bmp','.tif','.tiff'}


def main(argv=None):
    parser=argparse.ArgumentParser(description='Detect five-line staff presence in images, without transcribing music.')
    parser.add_argument('images',nargs='*',type=Path)
    parser.add_argument('--input-dir',type=Path)
    parser.add_argument('--recursive',action='store_true')
    parser.add_argument('--json',type=Path,dest='json_path')
    parser.add_argument('--overlay',type=Path,help='Write an overlay; accepts exactly one input image')
    args=parser.parse_args(argv)
    images=list(args.images)
    if args.input_dir:
        if not args.input_dir.is_dir():parser.error('--input-dir must be an existing directory')
        images.extend(sorted(p for p in (args.input_dir.rglob('*') if args.recursive else args.input_dir.iterdir())
                             if p.is_file() and p.suffix.lower() in EXTENSIONS))
    if not images:parser.error('Provide an image or --input-dir containing images')
    if args.overlay and len(images)!=1:parser.error('--overlay requires exactly one input image')
    protected={p.resolve() for p in images}
    for output in [args.overlay,args.json_path]:
        if output and output.resolve() in protected:parser.error('Output path must not replace an input image')
    results=[detect(path) for path in images]
    document={'schema_version':1,'results':[r.to_dict() for r in results]}
    text=json.dumps(document,ensure_ascii=False,indent=2)
    if args.json_path:
        args.json_path.parent.mkdir(parents=True,exist_ok=True)
        args.json_path.write_text(text,encoding='utf8')
    else:print(text)
    if args.overlay and results[0].status!='error':
        image=open_image(images[0]);draw=ImageDraw.Draw(image)
        for region in results[0].regions:
            color='#15803d' if region.status=='present' else '#d97706'
            pts=[tuple(p) for p in region.polygon]
            draw.line(pts+[pts[0]],fill=color,width=max(2,image.width//600))
        args.overlay.parent.mkdir(parents=True,exist_ok=True)
        image.save(args.overlay)
    return 2 if any(r.status=='error' for r in results) else 0


if __name__=='__main__':
    raise SystemExit(main())
