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
    parser.add_argument('sources',type=Path,nargs='?')
    parser.add_argument('--image-dir',type=Path)
    parser.add_argument('--manifest',type=Path,help='Hash-pinned rendered-image manifest from prepare_public_controls.py')
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--baseline-module',type=Path)
    args=parser.parse_args()
    if bool(args.sources)==bool(args.manifest):
        parser.error('Provide either sources or --manifest')
    if args.sources and not args.image_dir:
        parser.error('--image-dir is required with sources')
    if args.manifest:
        sources=[]
        for case in json.loads(args.manifest.read_text(encoding='utf8'))['cases']:
            labels=case['acceptable_statuses']
            if len(labels)!=1:
                raise ValueError('A public source must have one preassigned label')
            sources.append(dict(name=case['name'],path=Path(case['image']),
                sha256=case['image_sha256'],label=labels[0]))
    else:
        sources=[dict(source,path=args.image_dir/source['name'])
                 for source in json.loads(args.sources.read_text(encoding='utf8'))['sources']]
    for source in sources:
        if source['label'] not in ['present','absent','uncertain']:
            raise ValueError(f'Unsupported public label: {source["label"]}')
        if hashlib.sha256(source['path'].read_bytes()).hexdigest()!=source['sha256']:
            raise ValueError(f'Image hash mismatch: {source["name"]}')
    args.out.mkdir(parents=True,exist_ok=False)
    module=Path(sys.modules[detect_image.__module__].__file__)
    initial=hashlib.sha256(module.read_bytes()).hexdigest()
    methods={'current':detect_image}
    if args.baseline_module:
        spec=importlib.util.spec_from_file_location('public_view_baseline',args.baseline_module)
        baseline=importlib.util.module_from_spec(spec);sys.modules[spec.name]=baseline;spec.loader.exec_module(baseline)
        methods['baseline']=baseline.detect_image
    rows={key:[] for key in methods}
    for source in sources:
        path=source['path']
        image=open_image(path)
        variants={'original':image,'rotate90':image.transpose(Image.Transpose.ROTATE_270),'inverted':ImageOps.invert(image)}
        for side in [320,640]:
            resized=image.copy();resized.thumbnail((side,side));variants[f'longside{side}']=resized
        for transform,view in variants.items():
            outputs={}
            for method,fn in methods.items():
                result=fn(view)
                outputs[method]=result.to_dict()
                outputs[method].pop('elapsed_ms',None)
                record=dict(name=source['name'],transform=transform,label=source['label'],status=result.status,
                            passed=result.status==source['label'],elapsed_ms=result.elapsed_ms,image_size=result.image_size)
                rows[method].append(record)
                if method=='current' and not record['passed']:
                    preview=view.convert('RGB');draw=ImageDraw.Draw(preview)
                    for r in result.regions:
                        points=[tuple(p) for p in r.polygon];draw.line(points+[points[0]],fill='red',width=2)
                    preview.save(args.out/f'failed-{len(rows[method]):03}.png')
            if 'baseline' in outputs:
                rows['current'][-1]['semantic_output_equals_baseline']=outputs['current']==outputs['baseline']
            print(json.dumps(dict(name=source['name'],transform=transform,
                statuses={key:value[-1]['status'] for key,value in rows.items()})),flush=True)
    report={'development_evaluation':True,'blind_evaluation':False,'general_accuracy_established':False,
        'source_images':len(sources),
        'baseline_sha256':hashlib.sha256(args.baseline_module.read_bytes()).hexdigest() if args.baseline_module else None,
        'detector_sha256':initial,'detector_unchanged_during_run':hashlib.sha256(module.read_bytes()).hexdigest()==initial,
        'semantic_output_comparison':dict(equal=sum(r['semantic_output_equals_baseline'] for r in rows['current']),
            different=[dict(name=r['name'],transform=r['transform']) for r in rows['current']
                       if not r['semantic_output_equals_baseline']]) if args.baseline_module else None,
        'summaries':{key:dict(cases=len(value),passed=sum(r['passed'] for r in value),
            false_positives=sum(r['label']=='absent' and r['status']=='present' for r in value),
            median_elapsed_ms=round(statistics.median(r['elapsed_ms'] for r in value),2),
            failures=[r for r in value if not r['passed']]) for key,value in rows.items()},'rows':rows}
    (args.out/'results.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps(report['summaries'],ensure_ascii=False,indent=2))

if __name__=='__main__':main()
