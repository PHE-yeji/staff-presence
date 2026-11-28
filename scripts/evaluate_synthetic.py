"""Reproducible stress cases; synthetic results are not real-world accuracy."""
import argparse
import io
import json
import random
from collections import Counter
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from staff_presence import detect_image


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args();args.out.mkdir(parents=True,exist_ok=False)
    rng=random.Random(73191)
    rows=[]
    for index in range(120):
        image=Image.new('RGB',(1200,900),'white');d=ImageDraw.Draw(image)
        if index<60:
            category='positive_staff'
            sp=rng.randint(8,26);left=rng.randint(35,150);top=rng.randint(130,500)
            right=rng.randint(max(800,left+20*sp),1160)
            color=rng.randint(0,130)
            for line in range(5):d.line((left,top+sp*line,right,top+sp*line),fill=(color,)*3,width=rng.choice([1,2]))
            # Light JPEG loss and rotation exercise line support and skew correction.
            image=image.rotate(rng.uniform(-9,9),expand=True,fillcolor='white')
            buffer=io.BytesIO();image.save(buffer,format='JPEG',quality=rng.randint(65,95));buffer.seek(0)
            image=Image.open(buffer).convert('RGB')
            expected=['present']
        elif index<90:
            category='negative_rulings'
            count=rng.choice([3,4,6,7,8,10,12,15,20]);sp=rng.randint(8,24)
            for line in range(count):d.line((50,100+line*sp,1150,100+line*sp),fill='black',width=2)
            expected=['absent']
        else:
            category='negative_text'
            font=ImageFont.load_default(size=rng.randint(12,35))
            for line in range(rng.randint(6,18)):
                d.text((30,25+line*45),'A text document / 1 2 3 5 6 | 3 2 1 -',font=font,fill='black')
            expected=['absent']
        result=detect_image(image)
        row=dict(index=index,category=category,expected=expected,status=result.status,passed=result.status in expected,
                 elapsed_ms=result.elapsed_ms,regions=len(result.regions),skew=result.deskew_degrees)
        rows.append(row)
        if not row['passed']:image.save(args.out/f'failed-{index:03}.png')
    report={'cases':len(rows),'passed':sum(r['passed'] for r in rows),'failure_categories':dict(Counter(r['category'] for r in rows if not r['passed'])),
            'seed':73191,'synthetic_only':True,'rows':rows}
    (args.out/'results.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps({k:v for k,v in report.items() if k!='rows'},ensure_ascii=False))

if __name__=='__main__':main()
