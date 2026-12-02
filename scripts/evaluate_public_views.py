"""Evaluate labelled public images and fixed transformations, without relabelling."""
import argparse
import hashlib
import importlib.util
import json
import statistics
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps
from staff_presence import detect_image
from staff_presence.detector import open_image


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('sources',type=Path)
    parser.add_argument('--image-dir',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--baseline-module',type=Path)
    args=parser.parse_args();args.out.mkdir(parents=True,exist_ok=False)
    module=Path(sys.modules[detect_image.__module__].__file__)
    initial=hashlib.sha256(module.read_bytes()).hexdigest()
    methods={'current':detect_image}
    if args.baseline_module:
        spec=importlib.util.spec_from_file_location('public_view_baseline',args.baseline_module)
        baseline=importlib.util.module_from_spec(spec);sys.modules[spec.name]=baseline;spec.loader.exec_module(baseline)
        methods['baseline']=baseline.detect_image
    rows={key:[] for key in methods}
    for source in json.loads(args.sources.read_text(encoding='utf8'))['sources']:
        path=args.image_dir/source['name']
        assert hashlib.sha256(path.read_bytes()).hexdigest()==source['sha256'],source['name']
        image=open_image(path)
        variants={'original':image,'rotate90':image.transpose(Image.Transpose.ROTATE_270),'inverted':ImageOps.invert(image)}
        for side in [320,640]:
            resized=image.copy();resized.thumbnail((side,side));variants[f'longside{side}']=resized
        for transform,view in variants.items():
            for method,fn in methods.items():
                result=fn(view)
                record=dict(name=source['name'],transform=transform,label=source['label'],status=result.status,
                            passed=result.status==source['label'],elapsed_ms=result.elapsed_ms)
                rows[method].append(record)
                if method=='current' and not record['passed']:
                    preview=view.convert('RGB');draw=ImageDraw.Draw(preview)
                    for r in result.regions:
                        points=[tuple(p) for p in r.polygon];draw.line(points+[points[0]],fill='red',width=2)
                    preview.save(args.out/f'failed-{len(rows[method]):03}.png')
            print(json.dumps(dict(name=source['name'],transform=transform,
                statuses={key:value[-1]['status'] for key,value in rows.items()})),flush=True)
    report={'development_evaluation':True,'blind_evaluation':False,
        'detector_sha256':initial,'detector_unchanged_during_run':hashlib.sha256(module.read_bytes()).hexdigest()==initial,
        'summaries':{key:dict(cases=len(value),passed=sum(r['passed'] for r in value),
            false_positives=sum(r['label']=='absent' and r['status']=='present' for r in value),
            median_elapsed_ms=round(statistics.median(r['elapsed_ms'] for r in value),2),
            failures=[r for r in value if not r['passed']]) for key,value in rows.items()},'rows':rows}
    (args.out/'results.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps(report['summaries'],ensure_ascii=False,indent=2))

if __name__=='__main__':main()
