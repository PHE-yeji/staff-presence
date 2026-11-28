"""Compare real-image transformations and public non-score controls.

Inputs stay local. Labels derive from a human-labelled source manifest, not
from successful recognition. This is a development benchmark, not a blind test.
"""
import argparse
import hashlib
import importlib.util
import json
import statistics
import sys
from pathlib import Path

from PIL import Image, ImageFilter, ImageOps
from staff_presence import detect_image
from staff_presence.detector import open_image


def summary(rows):
    return dict(cases=len(rows),passed=sum(r['passed'] for r in rows),
        false_positives=sum(r['kind']=='negative' and r['status']=='present' for r in rows),
        uncertain=sum(r['status']=='uncertain' for r in rows),
        failures=[r['name'] for r in rows if not r['passed']],
        median_elapsed_ms=round(statistics.median(r['elapsed_ms'] for r in rows),2))


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('manifest',type=Path)
    parser.add_argument('--out',required=True,type=Path)
    parser.add_argument('--public-controls',type=Path)
    parser.add_argument('--baseline-module',type=Path)
    args=parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=False)
    current_module=Path(sys.modules[detect_image.__module__].__file__)
    current_sha=hashlib.sha256(current_module.read_bytes()).hexdigest()
    baseline=None
    if args.baseline_module:
        spec=importlib.util.spec_from_file_location('baseline_staff_detector',args.baseline_module)
        baseline=importlib.util.module_from_spec(spec);sys.modules[spec.name]=baseline;spec.loader.exec_module(baseline)
    positive_cases=[c for c in json.loads(args.manifest.read_text(encoding='utf8'))['cases']
                    if c.get('kind','').startswith('user_score')]
    methods={'current':detect_image}
    if baseline:methods['baseline']=baseline.detect_image
    records={name:[] for name in methods}

    def evaluate(name, image, expected, source, kind, transform):
        outputs={}
        for method,fn in methods.items():
            result=fn(image)
            outputs[method]=result.to_dict()
            outputs[method].pop('elapsed_ms',None)
            row=dict(name=name,source=source,kind=kind,transform=transform,expected=expected,
                     status=result.status,passed=result.status in expected,
                     regions=len(result.regions),elapsed_ms=result.elapsed_ms)
            records[method].append(row)
            if method=='current' and not row['passed']:
                index=len(records[method]);target=args.out/f'failed-{index:04}.png';image.save(target)
        if 'baseline' in outputs:
            records['current'][-1]['semantic_output_equals_baseline']=outputs['current']==outputs['baseline']
        print(json.dumps(dict(name=name,**{method:rows[-1]['status'] for method,rows in records.items()}),ensure_ascii=False),flush=True)

    for case in positive_cases:
        image=open_image(case['image'])
        variants={'original':image,
            'clockwise90':image.transpose(Image.Transpose.ROTATE_270),
            'skew15':image.rotate(15,expand=True,fillcolor='white'),
            'inverted':ImageOps.invert(image),
            'blur1':image.filter(ImageFilter.GaussianBlur(1.0))}
        for side in [640,320]:
            resized=image.copy();resized.thumbnail((side,side));variants[f'longside{side}']=resized
        for transform,variant in variants.items():
            evaluate(case['name']+'-'+transform,variant,['present'],case['image'],'positive',transform)
    if args.public_controls:
        for path in sorted(args.public_controls.iterdir()):
            if path.suffix.lower() not in ['.png','.jpg','.jpeg']:continue
            image=open_image(path)
            for transform,variant in [('original',image),('inverted',ImageOps.invert(image)),
                ('clockwise90',image.transpose(Image.Transpose.ROTATE_270))]:
                evaluate('public-'+path.name+'-'+transform,variant,['absent'],str(path),'negative',transform)
    report={'development_evaluation':True,'blind_evaluation':False,'general_accuracy_established':False,
            'current_detector_sha256':current_sha,
            'current_detector_unchanged_during_run':hashlib.sha256(current_module.read_bytes()).hexdigest()==current_sha,
            'baseline_sha256':hashlib.sha256(args.baseline_module.read_bytes()).hexdigest() if args.baseline_module else None,
            'summaries':{name:summary(rows) for name,rows in records.items()},'rows':records,
            'semantic_output_comparison':{'equal':sum(r.get('semantic_output_equals_baseline',False) for r in records['current']),
                'different':[r['name'] for r in records['current'] if r.get('semantic_output_equals_baseline') is False]} if baseline else None,
            'by_kind_and_transform':{method:{f'{kind}:{transform}':summary([r for r in rows if r['kind']==kind and r['transform']==transform])
                for kind,transform in sorted({(r['kind'],r['transform']) for r in rows})} for method,rows in records.items()}}
    (args.out/'results.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps(report['summaries'],ensure_ascii=False,indent=2))

if __name__=='__main__':main()
