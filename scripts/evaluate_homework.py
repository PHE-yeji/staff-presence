"""Rotation/photo stress views for staff-paper presence, without label feedback.

Generated pen marks are not real student handwriting. --manifest accepts local
cases with name/image/acceptable_statuses, retaining private inputs on disk.
"""
import argparse
import hashlib
import importlib.util
import json
import statistics
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps
from staff_presence import detector


def fixture(kind):
    if kind in ['small-bordered-pen','thick-bordered-pen']:
        image = Image.new('RGB',(320,180),'white')
        draw = ImageDraw.Draw(image)
        width = 2 if kind == 'thick-bordered-pen' else 1
        for y in [40,48,56,64,72]:
            draw.line((20,y,300,y),fill='black',width=width)
        for x in [20,300]:
            draw.line((x,40,x,72),fill='black',width=width)
        for x,y in [(65,48),(145,60),(235,64)]:
            draw.ellipse((x-4,y-3,x+4,y+3),fill='black')
            draw.line((x+4,y,x+4,y-20),fill='black')
        return image
    image = Image.new('RGB', (480, 280), 'white')
    draw = ImageDraw.Draw(image)
    if kind in ['staff', 'pen', 'writing', 'shadow', 'perspective', 'blur', 'grid', 'six', 'ruled']:
        count = 6 if kind == 'six' else 14 if kind == 'ruled' else 5
        for y in range(60, 60+count*10, 10):
            draw.line((30, y, 450, y), fill=(120, 120, 120))
        if kind == 'grid':
            for x in [30, 240, 450]:
                draw.line((x, 60, x, 100), fill=(120,120,120))
        if kind in ['pen', 'shadow', 'perspective', 'blur']:
            for x,y in [(70,65), (135,80), (215,95), (300,75), (395,90)]:
                draw.ellipse((x-5,y-3,x+5,y+3), fill=(20,45,135))
                draw.line((x+4,y,x+3,y-25), fill=(20,45,135), width=2)
            draw.line([(45,175),(65,151),(81,179),(105,155),(145,173)],fill=(20,45,135),width=2)
        if kind == 'writing':
            for start in [65,170,295,385]:
                draw.line([(start,83),(start+7,65),(start+14,97),(start+22,70),
                           (start+30,89),(start+38,77)],fill=(20,45,135),width=2)
        if kind == 'shadow':
            shading = np.linspace(.5,1,image.width)[None,:,None]
            image = Image.fromarray(np.uint8(np.asarray(image)*shading))
        if kind == 'blur':
            image = image.filter(ImageFilter.GaussianBlur(.6))
        if kind == 'perspective':
            corners = np.float32([[0,0],[479,0],[479,279],[0,279]])
            target = np.float32([[30,18],[452,0],[479,255],[0,279]])
            transform = cv2.getPerspectiveTransform(corners,target)
            image = Image.fromarray(cv2.warpPerspective(np.asarray(image),transform,image.size,borderValue=(255,255,255)))
    elif kind == 'text':
        for y in [35,65,95,125,155,185,215]:
            draw.text((20,y),'Homework / 1 2 3 5 6 / English ABC',fill='black',font_size=16)
    elif kind == 'disconnected':
        for y in [60,70,80,90,100]:
            for x in range(30,450,6):
                draw.line((x,y,x+2,y),fill='black')
                draw.line((x,y-4,x,y),fill='black')
    elif kind == 'photo':
        image = Image.fromarray(np.random.default_rng(20261201).integers(30,240,(280,480,3),dtype=np.uint8))
    elif kind != 'blank':
        raise ValueError(kind)
    return image


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--angle-step', type=int, default=15)
    parser.add_argument('--types', nargs='+', default=['staff','pen','writing','shadow','perspective','blur','grid','six','ruled','text','disconnected','photo','blank'])
    parser.add_argument('--manifest', type=Path)
    parser.add_argument('--baseline-module', type=Path)
    args = parser.parse_args()
    if not 1 <= args.angle_step <= 180:
        parser.error('angle-step must be1..180')
    cv2.setNumThreads(1)
    args.out.mkdir(parents=True, exist_ok=False)
    methods = {'current':detector.detect_image}
    source = Path(detector.__file__)
    initial = hashlib.sha256(source.read_bytes()).hexdigest()
    if args.baseline_module:
        spec = importlib.util.spec_from_file_location('homework_baseline',args.baseline_module)
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
        methods['baseline'] = module.detect_image
    cases = []
    if args.manifest:
        for case in json.loads(args.manifest.read_text(encoding='utf-8'))['cases']:
            path = Path(case['image'])
            if 'image_sha256' in case and hashlib.sha256(path.read_bytes()).hexdigest() != case['image_sha256']:
                raise ValueError('Source image hash changed')
            cases.append((case['name'],detector.open_image(path),case['acceptable_statuses']))
    else:
        for kind in args.types:
            expected = ['uncertain'] if kind == 'grid' else ['present'] if kind in ['staff','pen','writing','shadow','perspective','blur','small-bordered-pen','thick-bordered-pen'] else ['absent']
            cases.append((kind,fixture(kind),expected))
    rows=[]
    for name,image,expected in cases:
        for angle in range(0,360,args.angle_step):
            view=image.rotate(angle,resample=Image.Resampling.BICUBIC,expand=True,fillcolor='white') if angle else image
            outputs={key:fn(view) for key,fn in methods.items()}
            row=dict(name=name,angle=angle,expected=expected,
                     statuses={key:value.status for key,value in outputs.items()},
                     elapsed_ms={key:value.elapsed_ms for key,value in outputs.items()})
            rows.append(row)
            if outputs['current'].status not in expected:
                preview=view.copy();draw=ImageDraw.Draw(preview)
                for region in outputs['current'].regions:
                    points=[tuple(p) for p in region.polygon];draw.line(points+[points[0]],fill='red',width=2)
                preview.save(args.out/f'failed-{len(rows):04}.png')
            print(json.dumps(row),flush=True)
    summaries={}
    for key in methods:
        summaries[key]=dict(cases=len(rows),passed=sum(r['statuses'][key] in r['expected'] for r in rows),
            false_positives=sum(r['expected']==['absent'] and r['statuses'][key]=='present' for r in rows),
            failures=[dict(name=r['name'],angle=r['angle'],expected=r['expected'],actual=r['statuses'][key]) for r in rows if r['statuses'][key] not in r['expected']],
            median_elapsed_ms=round(statistics.median(r['elapsed_ms'][key] for r in rows),2))
    report=dict(synthetic_only=not bool(args.manifest),real_student_photos=False,blind_evaluation=False,
        general_accuracy_established=False,detector_sha256=initial,
        detector_stable=hashlib.sha256(source.read_bytes()).hexdigest()==initial,
        baseline_sha256=hashlib.sha256(args.baseline_module.read_bytes()).hexdigest() if args.baseline_module else None,
        angle_step=args.angle_step,summaries=summaries,rows=rows)
    (args.out/'results.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(summaries))


if __name__ == '__main__':
    main()
