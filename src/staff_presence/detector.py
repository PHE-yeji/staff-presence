from __future__ import annotations

from dataclasses import asdict, dataclass, field, replace
from pathlib import Path
from time import perf_counter
from typing import Literal
import warnings

import cv2
import numpy as np
from PIL import Image, ImageOps

Status = Literal["present", "absent", "uncertain", "error"]
_MIN_GRAY_LINE_CONTRAST = 8


@dataclass(frozen=True)
class DetectorConfig:
    max_side: int = 2600
    max_skew_degrees: float = 25.0
    min_line_support: float = 0.65


@dataclass
class StaffRegion:
    bbox: list[float]
    polygon: list[list[float]]
    lines: list[list[list[float]]]
    spacing_pixels: float
    line_support: list[float]
    status: Literal["present", "uncertain"]
    reason: str
    notehead_like_components: int = 0


@dataclass
class DetectionResult:
    status: Status
    has_staff: bool | None
    image_size: list[int]
    regions: list[StaffRegion] = field(default_factory=list)
    deskew_degrees: float = 0.0
    elapsed_ms: float = 0.0
    error: str | None = None
    source: str | None = None
    diagnostics: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class _Line:
    y: float
    left: int
    right: int


def open_image(path: str | Path) -> Image.Image:
    with warnings.catch_warnings():
        warnings.simplefilter("error", Image.DecompressionBombWarning)
        with Image.open(path) as im:
            if getattr(im, "n_frames", 1) != 1:
                raise ValueError("Multi-frame images must be exported as individual pages first")
            return _rgb(ImageOps.exif_transpose(im))


def _rgb(image: Image.Image) -> Image.Image:
    if image.mode in ("RGBA", "LA") or "transparency" in image.info:
        rgba = image.convert("RGBA")
        white = Image.new("RGBA", image.size, "white")
        return Image.alpha_composite(white, rgba).convert("RGB")
    return image.convert("RGB")


def _binary(gray: np.ndarray, offset: int = 12) -> np.ndarray:
    if int(gray.max()) - int(gray.min()) < 8:
        return np.zeros_like(gray)
    return cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                 cv2.THRESH_BINARY_INV, 41, offset)


def _skew(binary: np.ndarray, max_angle: float) -> float:
    h, w = binary.shape
    factor = min(1.0, 1400 / max(h, w))
    small = cv2.resize(binary, None, fx=factor, fy=factor, interpolation=cv2.INTER_NEAREST)
    length = max(45, int(small.shape[1] * 0.10))
    lines = cv2.HoughLinesP(small, 1, np.pi/720, threshold=35,
                            minLineLength=length, maxLineGap=8)
    if lines is None:
        return 0.0
    values = []
    for x0, y0, x1, y1 in lines[:, 0]:
        if x1 == x0:
            continue
        angle = float(np.degrees(np.arctan((y1-y0)/(x1-x0))))
        if abs(angle) <= max_angle:
            values.append((angle, float(np.hypot(x1-x0, y1-y0))))
    if not values:
        return 0.0
    values.sort()
    half = sum(weight for _, weight in values)/2
    cumulative = 0.0
    for angle, weight in values:
        cumulative += weight
        if cumulative >= half:
            return angle
    return 0.0


def _line_mask(binary: np.ndarray) -> np.ndarray:
    width = binary.shape[1]
    joined = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, np.ones((1, 3), np.uint8))
    # A centered odd kernel preserves endpoints, including thin grid borders.
    return cv2.morphologyEx(joined, cv2.MORPH_OPEN,
                            np.ones((1, max(20, width//22) | 1), np.uint8))


def _lines(mask: np.ndarray) -> list[_Line]:
    count, _, stats, centers = cv2.connectedComponentsWithStats(mask, connectivity=8)
    candidates = []
    for i in range(1, count):
        x, y, w, h, _ = stats[i]
        if w >= max(50, mask.shape[1]*0.13) and h <= max(8, w*0.025):
            candidates.append(_Line(float(centers[i][1]), int(x), int(x+w)))
    result = []
    for line in sorted(candidates, key=lambda x:x.y):
        if result and abs(result[-1].y-line.y) < 2.0:
            previous = result[-1]
            previous.y = (previous.y+line.y)/2
            previous.left = min(previous.left, line.left)
            previous.right = max(previous.right, line.right)
        else:
            result.append(line)
    return result


def _grid_columns(binary: np.ndarray, left: int, right: int, top: float, bottom: float, sp: float) -> int:
    y0, y1 = max(0, int(top)), min(binary.shape[0], int(bottom)+2)
    band = binary[y0:y1, left:right]
    if not band.size:
        return 0
    vertical = cv2.morphologyEx(band, cv2.MORPH_OPEN,
                               np.ones((max(8, int(sp*3.5)), 1), np.uint8))
    profile = (vertical > 0).mean(axis=0) >= 0.80
    return int(np.sum(np.diff(np.pad(profile.astype(np.int8), (1,1)))==1))


def _notehead_like_components(binary: np.ndarray, left: int, right: int, top: float, bottom: float, sp: float,
                              require_stems: bool = False) -> int:
    band=binary[max(0,int(top-sp*2)):min(binary.shape[0],int(bottom+sp*2)),left:right]
    kernel=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(max(3,int(sp*0.70)),max(3,int(sp*0.38))))
    bodies=cv2.morphologyEx(band,cv2.MORPH_OPEN,kernel)
    count,body_labels,stats,centers=cv2.connectedComponentsWithStats(bodies,connectivity=8)
    staff_band=binary[max(0,int(top)):min(binary.shape[0],int(bottom)+2),left:right]
    vertical=cv2.morphologyEx(staff_band,cv2.MORPH_OPEN,np.ones((max(8,int(sp*3.5)),1),np.uint8))
    columns=np.flatnonzero((vertical>0).mean(axis=0)>=0.8)
    supported = 0
    stems = None
    used_stems = set()
    for i, (x,y,w,h,area) in enumerate(stats[1:count],1):
        if not (0.55*sp<=w<=2.1*sp and 0.30*sp<=h<=1.35*sp and w>=h*0.9 and area>=w*h*0.45):
            continue
        if np.any(abs(columns-centers[i][0])<sp):
            continue
        if require_stems:
            rows = np.arange(y,y+h)+max(0,int(top-sp*2))
            off_rules = np.min(abs(rows[:,None]-(top+np.arange(5)*sp)),axis=1)>sp*.20
            widths = np.sum(band[y:y+h,x:x+w]>0,axis=1)
            # Intersections grow sideways only on a rule. A real body must
            # remain wide between the rules, independently of an attached stem.
            if np.sum(off_rules & (widths>=sp*.55))<max(2,int(sp*.15)):
                continue
        # Three rows span only two pixel-center units. Such thin rule aliases
        # need independent evidence; real small heads can have attached stems.
        if require_stems or h-1 < 0.30*sp:
            if stems is None:
                stem_mask = cv2.morphologyEx(band,cv2.MORPH_OPEN,
                    np.ones((max(4,int(sp*1.75))|1,1),np.uint8))
                _,stem_labels,stem_stats,_ = cv2.connectedComponentsWithStats(stem_mask,connectivity=8)
                stems = [(j,sx,sy,sw,sh) for j,(sx,sy,sw,sh,_) in enumerate(stem_stats[1:],1)
                         if sw<=max(2,sp*.55)]
            nearby = [j for j,sx,sy,sw,sh in stems
                      if sx<=x+w+sp*.15 and sx+sw>=x-sp*.15 and sy<=y+h and sy+sh>=y
                      and max(y-sy,sy+sh-(y+h))>=sp*1.25
                      and min(abs((sx+sw/2)-x),abs((sx+sw/2)-(x+w)))<=sp*.4]
            if not nearby:
                continue
            x0,x1 = max(0,x-1),min(band.shape[1],x+w+1)
            y0,y1 = max(0,y-1),min(band.shape[0],y+h+1)
            body = (body_labels[y0:y1,x0:x1] == i).astype(np.uint8)
            touching = cv2.dilate(body,np.ones((3,3),np.uint8)) > 0
            if not np.any(touching & np.isin(stem_labels[y0:y1,x0:x1],nearby)):
                continue
            if require_stems:
                attached = set(np.unique(stem_labels[y0:y1,x0:x1][touching])) & set(nearby)
                fresh = attached-used_stems
                if not fresh:
                    continue
                used_stems.add(min(fresh))
        supported += 1
    return supported


def _staff_hypotheses(ys: np.ndarray, width: int, pixel_scale: float = 1):
    """Yield the original ordered proposals, with nearest lines found in a batch."""
    count=len(ys)
    if count<5:
        return
    first=np.repeat(np.arange(count),24)
    second=first+np.tile(np.repeat(np.arange(1,7),4),count)
    steps=np.tile(np.arange(1,5),count*6)
    valid=second<count
    first,second,steps=first[valid],second[valid],steps[valid]
    spacing=(ys[second]-ys[first])/steps
    valid=(spacing>=2)&(spacing<=width/14)
    first,spacing=first[valid],spacing[valid]
    targets=ys[first,None]+spacing[:,None]*np.arange(5)
    upper=np.minimum(np.searchsorted(ys,targets),count-1)
    lower=np.maximum(upper-1,0)
    # np.argmin chooses the earlier line on equal distance.
    selected=np.where(abs(ys[lower]-targets)<=abs(ys[upper]-targets),lower,upper)
    unique=np.all(np.diff(selected,axis=1)>0,axis=1)
    aligned=np.max(abs(ys[selected]-targets),axis=1)<=np.maximum(.9*pixel_scale,spacing*.12)
    for indices,target,sp in zip(selected[unique&aligned],targets[unique&aligned],spacing[unique&aligned]):
        yield tuple(indices.tolist()),target,float(sp)


def _scan(binary: np.ndarray, offset: int, config: DetectorConfig, pixel_scale: float = 1) -> list[dict]:
    mask = _line_mask(binary)
    lines = _lines(mask)
    if len(lines) < 5:
        return []
    ys = np.array([line.y for line in lines])
    seen = set()
    result = []
    for selected,target,spacing in _staff_hypotheses(ys,binary.shape[1],pixel_scale):
        if selected in seen:
            continue
        seen.add(selected)
        group = [lines[k] for k in selected]
        gaps=np.diff([line.y for line in group])
        median_gap=float(np.median(gaps))
        if np.max(abs(gaps-median_gap))>max(pixel_scale,median_gap*0.18):
            continue
        left, right = max(l.left for l in group), min(l.right for l in group)
        if right-left < max(65, 12*spacing):
            continue
        # Do not select every second/third row from dense ruled paper.
        extra_internal = any(k not in selected and target[0]<line.y<target[-1]
            and min(right,line.right)-max(left,line.left)>(right-left)*0.85
            for k,line in enumerate(lines))
        if extra_internal:
            continue
        # A sixth adjacent line makes this a ruling or tablature candidate.
        extended = False
        for y in [target[0]-spacing, target[-1]+spacing]:
            for line in lines:
                if abs(line.y-y) < max(1.2*pixel_scale, spacing*0.17):
                    overlap = min(right,line.right)-max(left,line.left)
                    if overlap > (right-left)*0.7:
                        extended = True
        if extended:
            continue
        support = []
        for line in group:
            at = int(round(line.y))
            strip = mask[max(0,at-2):at+3,left:right]
            support.append(float(np.any(strip>0,axis=0).mean()))
        if min(support) < config.min_line_support:
            continue
        crossings = _grid_columns(binary,left,right,group[0].y,group[-1].y,spacing)
        result.append(dict(left=left+offset,right=right+offset,ys=[l.y for l in group],
            spacing=spacing,support=support,grid_columns=crossings))
    return result


def _merge(candidates: list[dict]) -> list[dict]:
    result = []
    for candidate in sorted(candidates,key=lambda c:-(c['right']-c['left'])):
        match = next((r for r in result if abs(r['ys'][0]-candidate['ys'][0])<r['spacing']*0.4
                      and abs(r['ys'][-1]-candidate['ys'][-1])<r['spacing']*0.4
                      and min(r['right'],candidate['right'])>max(r['left'],candidate['left'])),None)
        if match is None:
            result.append(candidate)
        else:
            match['grid_columns'] = max(match['grid_columns'],candidate['grid_columns'])
    return sorted(result,key=lambda r:(r['ys'][0],r['left']))


def _gray_line_support(gray, left, right, ys, spacing, pixel_scale=1):
    # Confirm each proposed line against the grayscale gaps on both sides.
    # A closed binary mask can otherwise hide weak or missing ridges in texture.
    length = max(20, int(spacing*6)) | 1
    x0,x1 = max(0,left-length),min(gray.shape[1],right+length)
    y0,y1 = max(0,int(ys[0]-spacing)),min(gray.shape[0],int(ys[-1]+spacing)+2)
    ink = 255-gray[y0:y1,x0:x1]
    ink = cv2.morphologyEx(ink,cv2.MORPH_CLOSE,np.ones((1,2*int(pixel_scale)+1),np.uint8))
    runs = cv2.morphologyEx(ink,cv2.MORPH_OPEN,np.ones((1,length),np.uint8)).astype(float)
    radius = max(0,int(spacing*.15))
    support = []
    for y in ys:
        at = round(y)-y0
        line = runs[max(0,at-radius):min(runs.shape[0],at+radius+1),left-x0:right-x0].max(axis=0)
        gaps = [gap for gap in [y-spacing/2,y+spacing/2]
                if 0<=gap<gray.shape[0] and 0<=round(gap)<gray.shape[0]]
        # At an image border, a clamped "background" would be the line itself.
        background = np.mean([runs[round(gap)-y0,left-x0:right-x0] for gap in gaps],axis=0) if gaps else None
        support.append(float(np.mean(line-background>_MIN_GRAY_LINE_CONTRAST)) if background is not None else 0.0)
    return support


def _scan_gray(gray: np.ndarray, offset: int, config: DetectorConfig, pixel_scale: float,
               threshold_offset: int = 12) -> list[dict]:
    # Remove short dark symbols before computing the adaptive line threshold.
    # Thresholding first can both erase faint lines near notes and join letters.
    # An odd kernel has a centered anchor and does not shift grid boundaries.
    length = max(20, gray.shape[1]//22) | 1
    runs = cv2.morphologyEx(255-gray, cv2.MORPH_OPEN, np.ones((1, length), np.uint8))
    candidates = _scan(_binary(255-runs,threshold_offset), offset, config, pixel_scale)
    result=[]
    for c in candidates:
        left,right,sp=c['left']-offset,c['right']-offset,c['spacing']
        # Thresholding can hide a weak sixth rule while preserving five dark
        # ones. Search around its expected row to allow source-pixel rounding,
        # without reaching a neighboring member of the selected five lines.
        tolerance=min(max(1.2*pixel_scale,sp*.17),sp*.49)
        adjacent=[]
        for y in [c['ys'][0]-sp,c['ys'][-1]+sp]:
            adjacent.extend(range(max(0,int(np.ceil(y-tolerance))),
                                  min(gray.shape[0]-1,int(np.floor(y+tolerance)))+1))
        positions=sorted(set(c['ys']+adjacent))
        scores=dict(zip(positions,_gray_line_support(gray,left,right,positions,sp,pixel_scale)))
        if min(scores[y] for y in c['ys'])<config.min_line_support:
            continue
        if any(scores[y]>.7 for y in adjacent):
            continue
        result.append(c)
    return result


def _view_candidates(deskewed: np.ndarray, config: DetectorConfig, pixel_scale: float = 1,
                     threshold_offset: int = 12) -> list[dict]:
    candidates = _scan_gray(deskewed,0,config,pixel_scale,threshold_offset)
    w = deskewed.shape[1]
    for left,right in [(0,w//2),(w//4,3*w//4),(w//2,w)]:
        candidates.extend(_scan_gray(deskewed[:,left:right],left,config,pixel_scale,threshold_offset))
    if not candidates:
        # Short or curved fragments can be lost by a page-wide minimum run.
        # Retry smaller windows only when the normal pass found no structure.
        for divisor in [3,4]:
            span=w//divisor
            if span<70:
                continue
            for left in range(0,w-span+1,max(1,span//2)):
                candidates.extend(_scan_gray(deskewed[:,left:left+span],left,config,pixel_scale,threshold_offset))
            if candidates:
                break
    return candidates


def _scan_view(gray: np.ndarray, config: DetectorConfig, pixel_scale: float = 1) -> tuple:
    angle = _skew(_binary(gray),config.max_skew_degrees)
    transform = cv2.getRotationMatrix2D((gray.shape[1]/2,gray.shape[0]/2),angle,1)
    inverse = cv2.invertAffineTransform(transform)
    deskewed = cv2.warpAffine(gray,transform,(gray.shape[1],gray.shape[0]),borderValue=255)
    binary = _binary(deskewed)
    return _view_candidates(deskewed,config,pixel_scale),binary,angle,inverse,deskewed


def _gray_grid_columns(gray, left, right, top, bottom, spacing, threshold_offset=12):
    # Look for complete vertical rules, rather than stems ending inside a staff.
    length = max(8, int(np.ceil(bottom-top))+1) | 1
    x0,x1 = max(0,left-21),min(gray.shape[1],right+21)
    y0,y1 = max(0,int(top)-length),min(gray.shape[0],int(bottom)+length+1)
    ink = 255-gray[y0:y1,x0:x1]
    runs = cv2.morphologyEx(ink,cv2.MORPH_OPEN,np.ones((length,1),np.uint8))
    vertical = _binary(255-runs,threshold_offset)
    band = 255-gray[max(0,round(top)):min(gray.shape[0],round(bottom)+1),left:right].astype(float)
    # Interpolation can leave a weak bridge below a dark stem or notehead.
    # Supplemental rules must retain ink along their full length, rather than
    # getting most of their strength from a short dark body.
    coherent = band.min(axis=0)>=0.5*np.median(band,axis=0)
    vertical[:,np.arange(left-x0,right-x0)[~coherent]]=0
    return _grid_columns(vertical,left-x0,right-x0,top-y0,bottom-y0,spacing)


def _bounded_grid_columns(binary, left, right, top, bottom, spacing):
    # Stems can cross a small staff but usually continue outside it. Context
    # requires complete rules whose ends lie at both staff boundaries.
    y0, y1 = max(0, int(top-spacing*2)), min(binary.shape[0], int(bottom+spacing*2)+2)
    band = binary[y0:y1, left:right]
    if not band.size:
        return 0
    vertical = cv2.morphologyEx(band, cv2.MORPH_OPEN,
                               np.ones((max(8, int(spacing*3.5)) | 1, 1), np.uint8))
    _, _, stats, _ = cv2.connectedComponentsWithStats(vertical, connectivity=8)
    tolerance = max(1.0, spacing*0.25)
    return sum(abs(y+y0-top) <= tolerance and abs(y+y0+h-1-bottom) <= tolerance
               for _, y, _, h, _ in stats[1:])


def _source_ink(source, xs, ys, inverse):
    ix = np.rint(xs*inverse[0,0]+ys*inverse[0,1]+inverse[0,2]).astype(int)
    iy = np.rint(xs*inverse[1,0]+ys*inverse[1,1]+inverse[1,2]).astype(int)
    valid = (ix>=0)&(ix<source.shape[1])&(iy>=0)&(iy<source.shape[0])
    values = np.full(ix.shape,np.nan)
    values[valid] = 255-source[iy[valid],ix[valid]].astype(float)
    return values


def _source_adjacent_rule(source, candidate, inverse, pixel_scale):
    # Check the unwarped pixels: a faint sixth rule can disappear in a linear
    # warp. A narrow fixed strip follows the expected rule, never a neighboring
    # selected line; short ledger lines cannot supply 70% common coverage.
    left,right,sp = candidate['left'],candidate['right'],candidate['spacing']
    xs = np.arange(left,right,max(1,pixel_scale),dtype=float)
    radius = min(max(1.2*pixel_scale,sp*.17),sp*.49)
    offsets = np.linspace(-radius,radius,max(3,int(radius*4)+1))
    def ink(y, shifts):
        return _source_ink(source,xs[None,:],y+shifts[:,None],inverse)
    for y in [candidate['ys'][0]-sp,candidate['ys'][-1]+sp]:
        center = ink(y,offsets)
        sides = ink(y,np.array([-sp/2,sp/2]))
        valid = np.isfinite(center)&np.any(np.isfinite(sides),axis=0)
        background = np.sum(np.where(np.isfinite(sides),sides,0),axis=0)/np.maximum(1,np.isfinite(sides).sum(axis=0))
        # Each offset must support the same straight line. Combining maxima
        # across offsets would stitch staggered short pen marks into a rule.
        if np.any(np.mean(valid & (center-background>_MIN_GRAY_LINE_CONTRAST),axis=1)>.7):
            return True
    return False


def _source_grid_columns(source, left, right, top, bottom, sp, inverse, pixel_scale):
    # Fixed columns sampled from the source retain thin diagonal rails whose
    # post-warp morphology breaks. Compare each column with its two side gaps.
    xs = np.arange(left,right,dtype=float)[None,:]
    ys = np.arange(top,bottom+1,max(1,pixel_scale))[:,None]
    profile = np.zeros(xs.shape[1],dtype=bool)
    bounded = profile.copy()
    # Rails need not land on integer columns after rotation. Each quarter-pixel
    # offset must independently cover a complete line; do not merge row hits.
    for offset in [0,.25,.5,.75]:
        at = xs+offset
        center = _source_ink(source,at,ys,inverse)
        sides = np.stack([_source_ink(source,at-sp/2,ys,inverse),
                          _source_ink(source,at+sp/2,ys,inverse)])
        valid_sides = np.isfinite(sides).sum(axis=0)
        background = np.sum(np.where(np.isfinite(sides),sides,0),axis=0)/np.maximum(1,valid_sides)
        coherent = np.mean(np.isfinite(center)&(valid_sides>0)&(center-background>_MIN_GRAY_LINE_CONTRAST),axis=0)>.7
        outside_ys = np.array([top-sp/2,bottom+sp/2])[:,None]
        outside = _source_ink(source,at,outside_ys,inverse)
        outside_sides = np.stack([_source_ink(source,at-sp/2,outside_ys,inverse),
                                  _source_ink(source,at+sp/2,outside_ys,inverse)])
        outside_valid = np.isfinite(outside_sides).sum(axis=0)
        outside_background = np.sum(np.where(np.isfinite(outside_sides),outside_sides,0),axis=0)/np.maximum(1,outside_valid)
        profile |= coherent
        bounded |= coherent & np.all(np.isfinite(outside)&(outside_valid>0)&
                                    (outside-outside_background<=_MIN_GRAY_LINE_CONTRAST),axis=0)
    def count(values):
        # Neighboring alias columns can describe the same physical rail.
        positions = np.flatnonzero(values)
        return int(1+np.sum(np.diff(positions)>max(2,sp*.35))) if len(positions) else 0
    return count(profile),count(bounded)


def _source_staff_extent(source, width, ys, sp, inverse, pixel_scale, left, right):
    # A local proposal can cut off rails from the same connected five-line
    # structure. Extend context only through supported rules, never across a
    # wide blank gap into a separate aligned staff.
    step = max(1,pixel_scale)
    xs = np.arange(0,width,step,dtype=float)[None,:]
    rows = np.asarray(ys)[:,None]
    evidence = np.zeros((5,xs.shape[1]),dtype=bool)
    for offset in [-.5*pixel_scale,0,.5*pixel_scale]:
        at = rows+offset
        center = _source_ink(source,xs,at,inverse)
        sides = np.stack([_source_ink(source,xs,at-sp/2,inverse),
                          _source_ink(source,xs,at+sp/2,inverse)])
        valid = np.isfinite(sides).sum(axis=0)
        background = np.sum(np.where(np.isfinite(sides),sides,0),axis=0)/np.maximum(1,valid)
        evidence |= np.isfinite(center)&(valid>0)&(center-background>_MIN_GRAY_LINE_CONTRAST)
    connected = cv2.morphologyEx((evidence.sum(axis=0)>=3).astype(np.uint8)[None,:],
                                cv2.MORPH_CLOSE,np.ones((1,3),np.uint8))[0]
    edges = np.diff(np.pad(connected.astype(np.int8),(1,1)))
    runs = list(zip(np.flatnonzero(edges==1)*step,np.flatnonzero(edges==-1)*step))
    if not runs:
        return left,right
    start,end = max(runs,key=lambda r:max(0,min(right,r[1])-max(left,r[0])))
    if min(right,end)-max(left,start)<(right-left)*.5:
        return left,right
    return min(left,int(start)),max(right,min(width,int(end)))


def _regions(candidates, binary, inverse, to_working, width, height, xscale, yscale, gray=None,
             threshold_offset=12, grid_context=None, source_gray=None, pixel_scale=1):
    def original_point(x,y):
        point = inverse @ np.array([x,y,1.0])
        mapped = to_working @ np.array([point[0],point[1],1.0])
        mapped = mapped[:2] * [xscale,yscale]
        return [round(float(np.clip(mapped[0],0,width)),2),round(float(np.clip(mapped[1],0,height)),2)]

    regions = []
    for c in _merge(candidates):
        if source_gray is not None and _source_adjacent_rule(source_gray,c,inverse,pixel_scale):
            continue
        left,right,ys = c['left'],c['right'],c['ys']
        polygon = [original_point(x,y) for x,y in [(left,ys[0]),(right,ys[0]),(right,ys[-1]),(left,ys[-1])]]
        # After diagonal sampling the common horizontal run may start a few
        # pixels inside a border. Retain a bounded endpoint margin for rails.
        margin = int(np.ceil(c['spacing']*.75)) if source_gray is not None else 0
        rail_left,rail_right = max(0,left-margin),min(binary.shape[1],right+margin)
        crossings = max(c['grid_columns'],_grid_columns(binary,rail_left,rail_right,ys[0],ys[-1],c['spacing']))
        heads=_notehead_like_components(binary,left,right,ys[0],ys[-1],c['spacing'],require_stems=source_gray is not None)
        source_rails = None
        context_left,context_right = left,right
        if crossings<2 and heads<3 and gray is not None:
            crossings=max(crossings,_gray_grid_columns(gray,rail_left,rail_right,ys[0],ys[-1],c['spacing'],threshold_offset))
        if crossings<2 and heads<3 and source_gray is not None:
            source_rails = _source_grid_columns(source_gray,rail_left,rail_right,ys[0],ys[-1],c['spacing'],inverse,pixel_scale)
            if source_rails[0]<2:
                context_left,context_right = _source_staff_extent(source_gray,binary.shape[1],ys,c['spacing'],inverse,pixel_scale,left,right)
                if context_left<left or context_right>right:
                    source_rails = _source_grid_columns(source_gray,max(0,context_left-margin),min(binary.shape[1],context_right+margin),
                                                        ys[0],ys[-1],c['spacing'],inverse,pixel_scale)
            crossings = max(crossings,source_rails[0])
        status = 'uncertain' if crossings>=2 and heads<3 else 'present'
        region = StaffRegion(
            bbox=[min(p[0] for p in polygon),min(p[1] for p in polygon),max(p[0] for p in polygon),max(p[1] for p in polygon)],
            polygon=polygon,lines=[[original_point(left,y),original_point(right,y)] for y in ys],
            spacing_pixels=round(c['spacing']*(xscale+yscale)/2,2),line_support=[round(s,3) for s in c['support']],
            status=status,reason='five_lines_with_grid_crossings' if status=='uncertain' else
                'five_lines_with_notehead_like_components' if crossings>=2 else 'five_supported_equidistant_lines',
            notehead_like_components=int(heads))
        regions.append(region)
        if status == 'uncertain' and grid_context is not None:
            bounded = _bounded_grid_columns(binary,rail_left,rail_right,ys[0],ys[-1],c['spacing'])
            if bounded < 2 and threshold_offset != 12 and gray is not None:
                bounded = _bounded_grid_columns(_binary(gray,threshold_offset),rail_left,rail_right,ys[0],ys[-1],c['spacing'])
            if bounded < 2 and source_gray is not None:
                if source_rails is None:
                    source_rails = _source_grid_columns(source_gray,rail_left,rail_right,ys[0],ys[-1],c['spacing'],inverse,pixel_scale)
                bounded = max(bounded,source_rails[1])
            if bounded >= 2:
                context = region
                if context_left<left or context_right>right:
                    points = [original_point(x,y) for x,y in [(context_left,ys[0]),(context_right,ys[0]),
                                                               (context_right,ys[-1]),(context_left,ys[-1])]]
                    context = replace(region,polygon=points,
                        bbox=[min(p[0] for p in points),min(p[1] for p in points),max(p[0] for p in points),max(p[1] for p in points)],
                        lines=[[original_point(context_left,y),original_point(context_right,y)] for y in ys])
                grid_context.append(context)
    return regions


def _within_grid_context(region: StaffRegion, grid: StaffRegion) -> bool:
    reference = np.asarray(grid.lines, dtype=float)
    candidate = np.asarray(region.lines, dtype=float)
    direction = reference[0, 1]-reference[0, 0]
    length = np.linalg.norm(direction)
    if length == 0:
        return False
    direction /= length
    normal = np.array([-direction[1], direction[0]])
    tolerance = grid.spacing_pixels*0.5
    along, reference_along = candidate @ direction, reference @ direction
    if along.min() < reference_along.min()-tolerance or along.max() > reference_along.max()+tolerance:
        return False
    # Sort the five lines in the reference frame, independent of traversal
    # direction. Every endpoint must agree; matching only centers hides skew.
    reference_rows = np.sort((reference @ normal).mean(axis=1))
    rows = candidate @ normal
    rows = rows[np.argsort(rows.mean(axis=1))]
    return bool(np.all(abs(rows-reference_rows[:, None]) <= tolerance))


def _preserve_grid_context(regions: list[StaffRegion], grids: list[StaffRegion]) -> None:
    for region in regions:
        if (region.status == 'present' and region.notehead_like_components < 3
                and any(_within_grid_context(region, grid) for grid in grids)):
            region.status = 'uncertain'
            region.reason = 'five_lines_with_grid_context'


def _orientation_view(gray: np.ndarray, rotation: int) -> tuple[np.ndarray, np.ndarray]:
    if rotation == 0:
        return gray, np.eye(3)
    if rotation == 90:
        return (cv2.rotate(gray,cv2.ROTATE_90_CLOCKWISE),
                np.array([[0,1,0],[-1,0,gray.shape[0]-1],[0,0,1]],dtype=float))
    height,width = gray.shape
    transform = cv2.getRotationMatrix2D(((width-1)/2,(height-1)/2),-rotation,1)
    return _expanded_warp(gray, transform)


def _expanded_warp(gray: np.ndarray, transform: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    height,width = gray.shape
    transform = transform.copy()
    corners = np.array([[0,0,1],[width-1,0,1],[width-1,height-1,1],[0,height-1,1]],dtype=float)
    mapped = corners @ transform.T
    lower,upper = mapped.min(axis=0),mapped.max(axis=0)
    transform[:,2] -= lower
    size = tuple((np.ceil(upper-lower).astype(int)+1).tolist())
    view = cv2.warpAffine(gray,transform,size,flags=cv2.INTER_LINEAR,borderValue=255)
    return view,np.vstack([cv2.invertAffineTransform(transform),[0,0,1]])


def _scan_diagonal_view(working, view, to_working, config, pixel_scale):
    # Estimate on the coarse view, then sample the source only once. A second
    # interpolation can fragment borders and erase faint adjacent rules.
    angle = _skew(_binary(view),config.max_skew_degrees)
    residual = cv2.getRotationMatrix2D((view.shape[1]/2,view.shape[0]/2),angle,1)
    combined = np.vstack([residual,[0,0,1]]) @ np.linalg.inv(to_working)
    deskewed,inverse = _expanded_warp(working,combined[:2])
    binary = _binary(deskewed)
    return _view_candidates(deskewed,config,pixel_scale),binary,angle,inverse[:2],deskewed


def _content_bounds(gray):
    # Only choose scan widths/direction-estimation tiles here. Never crop out
    # vertical context: the sixth rule and grid rails still use the full source.
    ink = gray < 255-_MIN_GRAY_LINE_CONTRAST
    xs,ys = np.flatnonzero(ink.any(axis=0)),np.flatnonzero(ink.any(axis=1))
    return (int(xs[0]),int(ys[0]),int(xs[-1])+1,int(ys[-1])+1) if xs.size else None


def _local_direction_views(working, prepared, config):
    # A bent or oblique notebook has different rule directions in different
    # areas. The page-wide median need not align any complete staff group.
    for base_angle,rotation,source_inverse,deskewed in prepared:
        bounds = _content_bounds(deskewed)
        if bounds is None:
            continue
        x0,y0,x1,y1 = bounds
        tried = []
        for row in range(3):
            for column in range(2):
                left,right = x0+(x1-x0)*column//2,x0+(x1-x0)*(column+1)//2
                top,bottom = y0+(y1-y0)*row//3,y0+(y1-y0)*(row+1)//3
                if right-left<96 or bottom-top<48:
                    continue
                # Two valid residual directions can differ by twice the
                # configured limit (e.g. +4 and -4 with a five-degree limit).
                # Bound the final residual below, not just this extra rotation.
                correction = _skew(_binary(deskewed[top:bottom,left:right]),2*config.max_skew_degrees)
                if (abs(correction)<.25 or abs(base_angle+correction)>config.max_skew_degrees
                        or any(abs(correction-previous)<.5 for previous in tried)):
                    continue
                tried.append(correction)
                residual = cv2.getRotationMatrix2D((deskewed.shape[1]/2,deskewed.shape[0]/2),correction,1)
                combined = np.vstack([residual,[0,0,1]]) @ np.linalg.inv(np.vstack([source_inverse,[0,0,1]]))
                # Compose the transforms; do not interpolate the prepared view
                # a second time, which could erase faint adjacent rules/rails.
                updated,inverse = _expanded_warp(working,combined[:2])
                bounds = _content_bounds(updated)
                if bounds is not None:
                    yield updated,inverse[:2],base_angle+correction,rotation,correction,bounds[0],bounds[2]


def detect_image(image: Image.Image, config: DetectorConfig | None = None) -> DetectionResult:
    start = perf_counter()
    config = config or DetectorConfig()
    if config.max_side < 256 or not 0<=config.max_skew_degrees<=30 or not 0<config.min_line_support<=1:
        raise ValueError("Invalid detector configuration")
    image = _rgb(ImageOps.exif_transpose(image))
    width,height = image.size
    if max(width,height)<48 or min(width,height)<12:
        return DetectionResult('error',None,[width,height],error='Image must be at least 48 pixels on the long side and 12 on the short side')
    scale = min(1.0,config.max_side/max(width,height))
    gray = np.asarray(image.convert('L'))
    if scale < 1:
        gray = cv2.resize(gray,None,fx=scale,fy=scale,interpolation=cv2.INTER_AREA)
    sample=gray[::max(1,gray.shape[0]//128),::max(1,gray.shape[1]//128)]
    inverted = bool(np.median(sample)<120 and np.mean(sample<128)>0.60)
    if inverted:
        gray=255-gray
    # Morphology cannot increase the intensity range. Such inputs cannot pass
    # the existing strict grayscale-line contrast check at either threshold.
    flat=int(gray.max())-int(gray.min())<=_MIN_GRAY_LINE_CONTRAST
    best=(0,[],0.0,0,0,list(reversed(gray.shape)),1,12) if flat else None
    retry_views=[]
    local_views=[]
    local_correction=None
    grid_context=[]
    magnifications=[] if flat else [1]+([2,3] if max(gray.shape)<900 else [])
    # Preserve the complete existing C12->C8 search before diagonal retries.
    # The default residual skew range overlaps these 45-degree direction gaps.
    for rotations in ([(0,90),(45,135)] if not flat else []):
        retry_views=[]
        for magnification in magnifications:
            # Preserve gaps in the input: smooth interpolation can turn separated
            # letter strokes into artificial continuous horizontal runs.
            working=gray if magnification==1 else cv2.resize(gray,None,fx=magnification,fy=magnification,interpolation=cv2.INTER_NEAREST)
            xscale,yscale=width/working.shape[1],height/working.shape[0]
            for rotation in rotations:
                view,to_working=_orientation_view(working,rotation)
                if rotation in (45,135):
                    candidates,binary,angle,inverse,deskewed=_scan_diagonal_view(working,view,to_working,config,magnification)
                    to_working=np.eye(3)
                else:
                    candidates,binary,angle,inverse,deskewed=_scan_view(view,config,magnification)
                if magnification==1:
                    source_inverse=(to_working @ np.vstack([inverse,[0,0,1]]))[:2]
                    local_views.append((angle,rotation,source_inverse,deskewed))
                source_gray=working if rotation in (45,135) else None
                regions=_regions(candidates,binary,inverse,to_working,width,height,xscale,yscale,deskewed,grid_context=grid_context,
                                 source_gray=source_gray,pixel_scale=magnification)
                _preserve_grid_context(regions,grid_context)
                rank=2 if any(r.status=='present' for r in regions) else 1 if regions else 0
                if best is None or rank>best[0]:
                    best=(rank,regions,angle,rotation,len(candidates),list(reversed(binary.shape)),magnification,12)
                if rank==2:
                    break
                retry_views.append((binary,angle,inverse,deskewed,to_working,xscale,yscale,magnification,rotation,source_gray))
            if best[0]==2:
                break
        # Run the entire original pass first, so a weaker threshold cannot replace
        # a result found at a later scale or orientation. Reuse prepared pixels.
        if best[0]<2:
            for binary,angle,inverse,deskewed,to_working,xscale,yscale,magnification,rotation,source_gray in retry_views:
                candidates=_view_candidates(deskewed,config,magnification,8)
                regions=_regions(candidates,binary,inverse,to_working,width,height,xscale,yscale,deskewed,8,grid_context,source_gray,magnification)
                _preserve_grid_context(regions,grid_context)
                rank=2 if any(r.status=='present' for r in regions) else 1 if regions else 0
                if rank>best[0]:
                    best=(rank,regions,angle,rotation,len(candidates),list(reversed(binary.shape)),magnification,8)
                if rank==2:
                    break
        if best[0]==2:
            break
    if best[0]<2:
        for deskewed,inverse,angle,rotation,correction,left,right in _local_direction_views(gray,local_views,config):
            binary=_binary(deskewed)
            for threshold_offset in [12,8]:
                candidates=_view_candidates(deskewed[:,left:right],config,1,threshold_offset)
                candidates=[dict(c,left=c['left']+left,right=c['right']+left) for c in candidates]
                regions=_regions(candidates,binary,inverse,np.eye(3),width,height,width/gray.shape[1],height/gray.shape[0],
                                 deskewed,threshold_offset,grid_context,gray,1)
                _preserve_grid_context(regions,grid_context)
                rank=2 if any(r.status=='present' for r in regions) else 1 if regions else 0
                if rank>best[0]:
                    best=(rank,regions,angle,rotation,len(candidates),list(reversed(binary.shape)),1,threshold_offset)
                    local_correction=correction
                if best[0]==2:
                    break
            if best[0]==2:
                break
    _,regions,angle,rotation,candidate_count,working_size,magnification,threshold_offset=best
    status = 'present' if any(r.status=='present' for r in regions) else 'uncertain' if regions else 'absent'
    diagnostics={'method':'geometry-v2','calibrated_probability':False,'working_size':working_size,
                     'candidate_count':candidate_count,'polarity_inverted':inverted,
                     'rotation_correction_degrees':rotation,'sampling_magnification':magnification,
                     'scope':'five-line structure; no note transcription'}
    if threshold_offset!=12:
        diagnostics['grayscale_threshold_offset']=threshold_offset
    if local_correction is not None:
        diagnostics['local_direction_correction_degrees']=round(local_correction,3)
    return DetectionResult(status,True if status=='present' else False if status=='absent' else None,
        [width,height],regions,round(angle,3),round((perf_counter()-start)*1000,2),diagnostics=diagnostics)


def detect(path: str | Path, config: DetectorConfig | None = None) -> DetectionResult:
    start = perf_counter()
    try:
        result = detect_image(open_image(path),config)
    except (OSError, ValueError, cv2.error, Image.DecompressionBombError, Image.DecompressionBombWarning) as e:
        result = DetectionResult('error',None,[],error=f'{type(e).__name__}: {e}')
    result.source = str(Path(path).resolve())
    result.elapsed_ms = round((perf_counter()-start)*1000,2)
    return result
