"""Read-only source subset of F-013/F-015/F-021; never a full figure PASS."""
import argparse
import json
import math
import re
import xml.etree.ElementTree as ET
from pathlib import Path


def tag(e):
    return e.tag.rsplit('}', 1)[-1]


def number(s):
    return float(str(s).removesuffix('px'))


def defaults(guide):
    """Read approved defaults, rather than silently freezing a previous Guide."""
    lines = guide.splitlines()
    result = {}
    for kind in ('F3', 'F5'):
        row = next((l for l in lines if l.startswith('| '+kind+' |')), '')
        cells = [c.strip() for c in row.strip('|').split('|')]
        if len(cells) != 6:
            raise ValueError(f'cannot read {kind} palette')
        stroke = re.fullmatch(r'(#[0-9A-Fa-f]{6}), ([0-9.]+)px (실선|점선\([0-9 ]+\))', cells[4])
        if not stroke or not re.fullmatch(r'#[0-9A-Fa-f]{6}', cells[2]):
            raise ValueError(f'unsupported {kind} style')
        result[kind] = dict(fill=cells[2].lower(), stroke=stroke[1].lower(), width=float(stroke[2]), header=cells[3].lower(), dash=[] if stroke[3]=='실선' else list(map(float,re.findall(r'\d+',stroke[3]))))
    m = re.search(r'폭 (\d+)px SVG 기준으로[^\n]*?유효 길이 (\d+)px 이상', guide)
    n = re.search(r'(\d+)px 웹 출력에서 가장 작은 글자는 (\d+)px 이상', guide)
    if not m or not n:
        raise ValueError('cannot read F-013/F-021 default thresholds')
    result.update(base=float(m[1]), line=float(m[2]), web=float(n[1]), font=float(n[2]))
    return result


def segments(e):
    """Explicit absolute M/L/H/V, line, polyline only. Unknown geometry is not PASS."""
    if tag(e)=='line':
        return [math.hypot(number(e.get('x2','0'))-number(e.get('x1','0')),number(e.get('y2','0'))-number(e.get('y1','0')))]
    if tag(e)=='polyline':
        coords=list(map(float,re.split(r'[\s,]+',e.get('points','').strip())))
        if len(coords)<4 or len(coords)%2: raise ValueError('bad polyline')
        points=list(zip(coords[::2],coords[1::2]));return [math.dist(a,b) for a,b in zip(points,points[1:])]
    if tag(e)!='path': raise ValueError('unsupported edge')
    d=e.get('d','');tokens=re.findall(r'[A-Za-z]|[-+]?(?:\d*\.\d+|\d+\.?\d*)(?:[eE][-+]?\d+)?',d)
    if not tokens or re.sub(r'[\s,]+','',d)!=''.join(tokens):raise ValueError('unsupported path syntax')
    i=0;p=None;lengths=[]
    while i<len(tokens):
        cmd=tokens[i];i+=1
        if cmd in ('M','L'):
            q=(float(tokens[i]),float(tokens[i+1]));i+=2
        elif cmd=='H' and p is not None:q=(float(tokens[i]),p[1]);i+=1
        elif cmd=='V' and p is not None:q=(p[0],float(tokens[i]));i+=1
        else:raise ValueError('unsupported path geometry')
        if cmd=='M':lengths=[]
        elif p is not None:lengths.append(math.dist(p,q))
        p=q
    if not lengths:raise ValueError('no last straight segment')
    return lengths


def complete_dashes(lengths, cover, pattern, offset):
    if any(x<=0 for x in pattern):raise ValueError('unsupported dash pattern')
    if len(pattern)%2:pattern=pattern*2
    cycle=sum(pattern);lo=sum(lengths[:-1]);hi=sum(lengths)-cover
    if hi<lo:return 0
    count=0
    start=math.floor((lo+offset)/cycle)*cycle-offset
    while start<hi:
        q=start
        for i,d in enumerate(pattern):
            if i%2==0 and q>=lo-1e-6 and q+d<=hi+1e-6:count+=1
            q+=d
        start+=cycle
    return count


def check_svg(root,specs,design):
    rows=[];ids={e.get('id'):e for e in root.iter() if e.get('id')};parents={c:p for p in root.iter() for c in p}
    width=float((root.get('viewBox') or root.get('viewbox')).split()[2]);scale=width/design['base']
    def add(rule,ident,status,detail):rows.append(dict(rule=rule,element=ident,status=status,detail=detail))
    def prop(e,name,default=None):
        while e is not None:
            if name in e.attrib:return e.get(name)
            e=parents.get(e)
        return default
    def unsupported(e):
        while e is not None:
            if e.get('transform') or e.get('style'):return True
            e=parents.get(e)
        return False
    for e in root.iter():
        ident=e.get('id') or ''.join(e.itertext()).strip() or tag(e)
        if tag(e)=='text':
            try:
                if unsupported(e):raise ValueError('style/transform requires computed rendering')
                size=number(prop(e,'font-size'))*design['web']/width
                add('F-021',ident,'PASS' if size>=design['font']-1e-6 else 'FAIL',f'normalized source size {size:.2f}px, minimum {design["font"]:g}px')
            except (ValueError,TypeError):add('F-021',ident,'UNVERIFIED','requires computed rendering')
        mark=prop(e,'marker-end')
        if mark and mark!='none' and tag(e) in ('path','line','polyline','polygon','rect','circle','ellipse'):
            try:
                if unsupported(e):raise ValueError('style/transform requires rendering')
                m=ids[re.fullmatch(r'url\(#([^)]*)\)',mark)[1]]
                vb=list(map(float,(m.get('viewBox') or m.get('viewbox')).split()));mw=number(m.get('markerWidth') or m.get('markerwidth'));mh=number(m.get('markerHeight') or m.get('markerheight'))
                units=m.get('markerUnits',m.get('markerunits','strokeWidth'))
                if vb[2]!=vb[3] or mw!=mh or units not in ('strokeWidth','userSpaceOnUse') or m.get('transform'):raise ValueError('unsupported marker geometry')
                cover=mw*(number(prop(e,'stroke-width','1')) if units=='strokeWidth' else 1)
                lengths=segments(e);visible=lengths[-1]-cover;minimum=design['line']*scale
                dash=prop(e,'stroke-dasharray','none');n=None
                if dash!='none':n=complete_dashes(lengths,cover,list(map(float,re.split(r'[\s,]+',dash.strip()))),number(prop(e,'stroke-dashoffset','0')))
                status='CANDIDATE' if visible<minimum-1e-6 or (n is not None and n<2) else 'PASS'
                add('F-013',ident,status,f'last segment minus full marker viewport {visible:.2f}px; minimum {minimum:.2f}px; full dashes {n if n is not None else "solid"}; render geometry separate')
            except (ValueError,TypeError,KeyError,IndexError,AttributeError):add('F-013',ident,'UNVERIFIED','requires actual path/marker measurement')
    if specs is None:
        add('F-015','figure','UNVERIFIED','no independently reviewed terminal inventory')
        return rows
    for spec in specs:
        typ=spec['type'];body=ids.get(spec['body_id']);header=ids.get(spec.get('header_id'));problems=[];expected=design.get(typ)
        if typ not in ('F3','F5') or expected is None:
            add('F-015',spec['body_id'],'UNVERIFIED','only F3/F5 checked');continue
        if body is None:
            add('F-015',spec['body_id'],'FAIL','declared body missing');continue
        if unsupported(body):
            add('F-015',spec['body_id'],'UNVERIFIED','computed style required');continue
        if (prop(body,'fill','').lower(),prop(body,'stroke','').lower())!=(expected['fill'],expected['stroke']):problems.append('body fill/stroke differs')
        try:
            if abs(number(prop(body,'stroke-width'))-expected['width']*scale)>.01:problems.append('stroke width differs')
            d=prop(body,'stroke-dasharray','none');dash=[] if d=='none' else list(map(float,re.split(r'[\s,]+',d.strip())))
            if len(dash)!=len(expected['dash']) or any(abs(a-b*scale)>.01 for a,b in zip(dash,expected['dash'])):problems.append('dash differs')
        except (ValueError,TypeError):problems.append('unreadable stroke')
        if typ=='F3':
            if header is None or prop(header,'fill','').lower()!=expected['header']:problems.append('header missing or wrong fill')
            title=ids.get(spec.get('title_id'));desc=ids.get(spec.get('description_id'))
            if title is None or prop(title,'fill','').lower()!='#ffffff' or prop(title,'font-weight') not in ('700','bold','800','900'):problems.append('white bold header title missing')
            if desc is None or desc is title or not ''.join(desc.itertext()).strip():problems.append('separate description missing')
        add('F-015',spec['body_id'],'FAIL' if problems else 'PASS','; '.join(problems) or 'declared terminal source style matches; semantic/placement review separate')
    if not specs:add('F-015','figure','UNVERIFIED','no terminal declared; semantic reviewer must justify N/A')
    return rows


def audit(source,spec,design):
    rows=[];seen=set()
    for f in sorted(Path(source).rglob('*.html')):
        s=f.read_text(encoding='utf-8')
        for m in re.finditer(r'<figure\b[^>]*\bid=["\']([^"\']+)["\'][^>]*>(.*?)</figure>',s,re.S):
            for svg in re.finditer(r'<svg\b.*?</svg>',m[2],re.S):
                ident=m[1]
                if ident in seen:raise ValueError(f'duplicate figure ID: {ident}')
                seen.add(ident)
                for row in check_svg(ET.fromstring(svg[0]),spec.get(ident),design):rows.append({'figure':ident,**row})
    if not seen or not set(spec)<=seen:raise ValueError('empty or mismatched figure inventory')
    counts={s:sum(x['status']==s for x in rows) for s in ('PASS','FAIL','CANDIDATE','UNVERIFIED')}
    status='FAIL' if counts['FAIL'] else 'UNVERIFIED' if counts['CANDIDATE'] or counts['UNVERIFIED'] else 'PASS'
    return {'source_check_status':status,'quality_status':'UNVERIFIED','figures':sorted(seen),'counts':counts,'checks':rows}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source',required=True);p.add_argument('--spec',required=True);p.add_argument('--guide',required=True);a=p.parse_args()
    try:result=audit(a.source,json.loads(Path(a.spec).read_text(encoding='utf-8')),defaults(Path(a.guide).read_text(encoding='utf-8')))
    except (OSError,ValueError,TypeError,KeyError,ET.ParseError,AttributeError) as e:result={'source_check_status':'UNVERIFIED','quality_status':'UNVERIFIED','error':str(e)}
    print(json.dumps(result,ensure_ascii=False,indent=2));return {'PASS':0,'FAIL':1,'UNVERIFIED':2}[result['source_check_status']]


if __name__=='__main__':raise SystemExit(main())
