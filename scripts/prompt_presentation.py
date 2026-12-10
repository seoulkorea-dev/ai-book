"""Display-only transformation for the reviewed 119 source pre blocks."""
import re
import hashlib
import warnings
from html import unescape

COUNTS = {'ch01':0,'ch02':7,'ch03':23,'ch04':6,'ch05':11,'ch06':9,'ch07':11,'ch08':11,'ch09':6,'ch10':0,'ch11':0,'ch12':2,'prompts':33}
DIGESTS = {
'ch01':'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855',
'ch02':'528329612f35d7f39642906e054245f5af2f268cc38f878f0e44298b6f9c1de1',
'ch03':'fa2233ffdd040f427fc185633e1ece23de5ef0b2f20455bc9615305775629e6d',
'ch04':'6c3caf8e44b6ccde1ba5d5417b1092c1ff52b88b24f7caefff954c7455dd6b27',
'ch05':'fb946ca58c4ac71a1a8bb00ee9dd8375c4b8ed144213e9e0e0de71f7a9a28bc6',
'ch06':'4ecf9acf90fe039b343542d1bb42a182fde861c02a66724cdf12836c1804c655',
'ch07':'d87829965728a7af34e68caf73efe782fbaef8e9f8b7bad3ab300acd11b6f628',
'ch08':'ab1612f633f096b1e0703204be2915bcdc2ea6393ffd80c446efd0dc44cf8441',
'ch09':'58d841b5ebfd2793399b9a178343a096271e7bc453356a562622790fbceff42d',
'ch10':'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855',
'ch11':'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855',
'ch12':'7cde77f3dda8adb7eb6fc37e4c040f4231d1431a84831573cb8f73d6a6dda77e',
'prompts':'e2ca39b4605432b1af131c46df582d9966cf465b4ea7c1e4695d0938a320c0fe'}
ROLES = {'ch03': {4:'개선 전 프롬프트',5:'개선 후 프롬프트',6:'개선 전 프롬프트',7:'개선 후 프롬프트',10:'예상 결과',11:'입력 자료'}, 'ch04':{4:'개선 전 추출 결과',5:'개선 후 구조'}, 'ch05':{2:'검토 기록'}, 'ch07':{4:'입력 자료',7:'입력 자료',9:'예상 결과'}, 'ch12':{1:'AI 사용 표기'}}
PRE = re.compile(r'<pre><code>(.*?)</code></pre>',re.S)
MIXED = re.compile(r'(?m)^(요청(?: [AB])?|예상 오류|예상 문장 [AB]|가상 오류|예상 결과|확인 계산|판정|확인 기준|검증할 답):[ \t]*')

def box(label, content, kind):
    return f'<div class="prompt-box prompt-{kind}-box"><div class="prompt-label">{label}</div><pre class="prompt-{kind}"><code>{content}</code></pre></div>'

def display_examples(body, key):
    """Keep original source intact; report unreviewed source drift without blocking a proof build."""
    if key not in COUNTS:
        return body
    blocks = list(PRE.finditer(body))
    digest = hashlib.sha256('\0'.join(unescape(m[1]) for m in blocks).encode()).hexdigest()
    if len(blocks) != COUNTS[key] or len(re.findall(r'<pre\b',body)) != len(blocks) or digest != DIGESTS[key]:
        warnings.warn(f'{key}: prompt classification UNVERIFIED; reclassify changed blocks before approval')
        return body
    i = 0
    def convert(m):
        nonlocal i
        i += 1
        v = m[1]
        if key=='ch03' and 12<=i<=15:
            a,b=v.split('\n\n[예상 결과]\n',1)
            return box('프롬프트',a,'input')+'\n'+box('예상 결과',b,'output')
        if key=="ch03" and i==23:
            return "\n".join(box(f"{j}단계 프롬프트", line.split(": ",1)[1],"input") for j,line in enumerate(v.splitlines(),1))
        if key=='ch12' and i==2:
            a,b=v.removeprefix('[프롬프트 A]\n').split('\n\n[프롬프트 B]\n',1)
            return box('프롬프트 A',a,'input')+'\n'+box('프롬프트 B',b,'input')
        if (key=='ch02' and i<=5) or (key=='ch05' and 5<=i<=10):
            markers=list(MIXED.finditer(v)); parts=[]
            if not markers: raise ValueError(f'{key}/{i}: missing reviewed markers')
            if markers[0].start(): parts.append(box('입력 자료',v[:markers[0].start()].rstrip('\n'),'data'))
            for j,k in enumerate(markers):
                label=k[1]; value=v[k.end():markers[j+1].start() if j+1<len(markers) else len(v)].rstrip('\n')
                kind='input' if label.startswith('요청') else 'output' if label.startswith(('예상','가상 오류','검증할 답')) else 'data'
                label=label.replace('요청','프롬프트',1) if kind=='input' else label
                parts.append(box(label,value,kind))
            return '\n'.join(parts)
        label=ROLES.get(key,{}).get(i,'프롬프트')
        kind='input' if '프롬프트' in label else 'output' if '결과' in label or label=='개선 후 구조' else 'data'
        return box(label,v,kind)
    result=PRE.sub(convert,body)
    if key=='ch03':
        for title in ('개선 전','개선 후'):
            result=result.replace(f'<h3>{title}</h3>\n','',1)
    return result
