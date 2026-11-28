"""Evaluate an explicit local manifest. Never copy private scores into Git."""
import argparse
import json
from collections import Counter
from pathlib import Path
import statistics

from PIL import ImageDraw
from staff_presence import detect
from staff_presence.detector import open_image


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('manifest',type=Path)
    parser.add_argument('--out',required=True,type=Path)
    args=parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=False)
    cases=json.loads(args.manifest.read_text(encoding='utf8'))['cases']
    rows=[]
    for i,case in enumerate(cases):
        result=detect(case['image'])
        row={**case,**result.to_dict(),'passed':result.status in case['acceptable_statuses']}
        rows.append(row)
        if result.status!='error':
            image=open_image(case['image']);draw=ImageDraw.Draw(image)
            for region in result.regions:
                points=[tuple(p) for p in region.polygon]
                draw.line(points+[points[0]],fill='green' if region.status=='present' else 'orange',width=4)
            image.thumbnail((1000,1400))
            image.save(args.out/f'{i+1:03}-overlay.jpg')
        print(json.dumps({'name':case['name'],'status':result.status,'regions':len(result.regions),
                          'passed':row['passed'],'elapsed_ms':result.elapsed_ms},ensure_ascii=False),flush=True)
    summary={'cases':len(rows),'passed':sum(r['passed'] for r in rows),
        'statuses':dict(Counter(r['status'] for r in rows)),
        'median_elapsed_ms':statistics.median(r['elapsed_ms'] for r in rows),
        'failures':[r['name'] for r in rows if not r['passed']],
        'evaluation_is_blind':False,'general_accuracy_established':False,
        'rows':rows}
    (args.out/'results.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps({k:v for k,v in summary.items() if k!='rows'},ensure_ascii=False,indent=2))

if __name__=='__main__':main()
