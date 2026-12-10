#!/usr/bin/env python3
"""Build the review HTML without changing the existing book pages."""
from pathlib import Path
import re
import shutil
from html.parser import HTMLParser
from html import escape
from prompt_presentation import display_examples
from urllib.parse import urlsplit, unquote

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "_site"
SRC = ROOT / "src/revision/chapters/ch01.html"
TEMPLATE = ROOT / "revision/chapters/ch01.html"
CITATIONS = {"openai-2023":10,"rohrbach-2018":11,"koenecke-2024":12,"vaswani-2017":13,"gemini-2023":14,"liu-2023":15,"petrov-2023":16,"ouyang-2022":17,"bai-2022":18,"moran-2024":19,"teo-2023":20,"anthropic-xml-tags":21,"zheng-2024":22,"brown-2020":23,"kojima-2022":24,"wang-2022":25,"yao-2023":26,"zhao-2021":27,"wei-2022":28,"turpin-2023":29,"anthropic-2025-cot-faithfulness":30,"openai-reasoning-best-practices":31,"anthropic-opus-4-6":32,"anthropic-thinking":33,"yao-2022":34,"wu-2022":35,"holtzman-2019":36,"anthropic-api-2026-10-21":37,"anthropic-model-migration":38,"ji-2023":39,"kalai-2025":40,"lewis-2020":41,"mata-2023":9,"reuters-2023-bard":42,"eso-2m1207b":43,"parasuraman-2010":44,"walters-2023":45,"nature-2023":46,"openai-classifier-2023":47,"liang-2023":48,"anthropic-economic-index-2025":49,"anthropic-mcp-2024":50,"anthropic-mcp-aaif-2025":51,"reuters-2018-amazon":52,"kr-copyright-act":53,"usco-zarya-2023":54,"usco-ai-guidance-2023":55,"getty-v-stability-2025":56,"nyt-v-openai-2023":57,"bartz-fair-use-2025":58,"bartz-settlement-2026":59,"eu-omnibus-2026":60,"kr-ai-basic-act":61,"msit-ai-act-2026":8,"msit-guideline-2026":62,"iea-2025":63,"lee-2025":64,"owasp-llm-2025":65,"anthropic-agents-2024":66,"eu-ai-act-2024":7,"dellacqua-2026":6,"nist-generative-ai":67,"google-ml-glossary":68,"google-generative-model":69,"kr-privacy-act":70,"aicpa-soc2":71,"iso-27001":72,"google-gemini-notebook-2026":73,"cmu-craft":74,"promptary-craft":75,"anthropic-opus-4-7":76,"anthropic-extended-thinking":77}


PARTS = {
    1: (1, "생성형 AI의 이해", "기술의 범위와 생성 모델의 작동 원리"),
    3: (2, "생성형 AI 활용 기술", "요청, 정보 전달, 결과 검증"),
    6: (3, "생성형 AI의 실무 활용", "학습, 업무, 프로젝트, 콘텐츠 제작"),
    10: (4, "AI 활용의 확장과 책임", "도구 선택, 역량, 윤리와 보안"),
}
SUBTITLES = {
    1: "기술의 범위와 모델과 제품의 역할",
    2: "토큰 생성, 학습, 처리 한도",
    3: "목적과 조건을 전달하는 요청 설계",
    4: "작업에 필요한 자료와 지시의 구성",
    5: "원문 대조와 평가 기준에 따른 개선",
    6: "이해, 학습, 문헌 확인",
    7: "문서 작성, 계산, 해석과 검증",
    8: "범위, 일정, 위험과 담당자의 결정",
    9: "매체별 제작 조건과 결과 확인",
    10: "제품, 모델, 실행 권한의 구분",
    11: "행동 기반 역량 평가와 조직 확대",
    12: "공정성, 권리, 보안과 조직의 책임",
}

def divider(kind, num, title, subtitle):
    return (
        f'<section class="book-divider {kind.lower()}-divider" id="{kind.lower()}-divider-{num}" aria-label="{kind} {num} 간지">'
        '<div class="book-divider-panel">'
        f'<div class="book-divider-number"><span aria-hidden="true"></span><p>{kind} {num}</p><span aria-hidden="true"></span></div>'
        '<div class="book-divider-heading">'
        f'<p class="book-divider-title">{escape(title)}</p>'
        f'<p class="book-divider-subtitle">{escape(subtitle)}</p>'
        '</div></div></section>'
    )

class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.links = []
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            assert attrs["id"] not in self.ids, f"Duplicate ID: {attrs['id']}"
            self.ids.add(attrs["id"])
        for key in ("href", "src"):
            if key in attrs:
                self.links.append(attrs[key])

def parse(html):
    p = Links()
    p.feed(html)
    return p

def build_chapter(source, titles):
    num = int(source.stem[2:])
    body = display_examples(source.read_text(encoding="utf-8"), source.stem)
    assert '<h2 id="principle">설계 원칙과 점검 질문</h2>' in body, f"Chapter {num}: missing closing section"
    closing = body.split('<h2 id="principle">', 1)[1]
    assert '<p class="principle">' in closing
    assert len(re.findall(r'<li>[^<]+\?</li>', closing)) == 3, f"Chapter {num}: expected three questions"
    assert not re.search(r'<h[23][^>]*>참고 (자료|문헌)</h[23]>', body), f"Chapter {num}: references belong in appendix"
    shell = TEMPLATE.read_text(encoding="utf-8")
    def citation(m):
        n = REFERENCE_ORDER[CITATIONS[m[1]]]
        return f'<sup class="cite"><a href="../appendix/references.html#bib-{n}">{n}</a></sup>'
    body = re.sub(r'<sup class="cite" data-ref="([^"]+)"></sup>', citation, body)
    nav = "\n".join(f'<li><a href="#{ident}">{title}</a></li>' for ident, title in re.findall(r'<h2 id="([^"]+)">([^<]+)</h2>', body))
    note = '<p class="preview-note" style="color:#625D52;font-size:14px">개정 집필 검토본, 최종 출판 검수 전, 20261210-prompt-layout</p>'
    shell = shell.replace("20261206-r5", "20261210-prompt-layout").replace('href="../../index.html"', 'href="../index.html"').replace("생성형 AI, 묻고 확인하고 활용하기", "묻고 확인하여 활용하는 생성형 AI")
    shell = re.sub(r"<title>.*?</title>", f"<title>Chapter {num} {titles[num]} | 개정 검토본</title>", shell)
    items = "".join(f'<li><a href="ch{i:02d}.html"' + (' aria-current="page"' if i == num else "") + f'>Chapter {i} {title}</a></li>' for i, title in titles.items())
    shell = re.sub(r'(<nav class="sidenav"[^>]*>.*?<ul>).*?(</ul></nav>)', lambda m:m[1]+'<li><a href="../index.html">전체 목차</a></li><li><a href="../prologue.html">시작하며</a></li>'+items+'<li><a href="../epilogue.html">마치며</a></li><li><a href="../appendix/prompts.html">부록 1. 프롬프트 예문</a></li><li><a href="../appendix/terms.html">부록 2. 용어 풀이</a></li><li><a href="../appendix/references.html">부록 3. 참고 자료</a></li>'+m[2], shell, count=1, flags=re.S)
    covers = (divider("Part", *PARTS[num]) if num in PARTS else "") + divider("Chapter", num, titles[num], SUBTITLES[num])
    html = re.sub(r'<article>.*?</article>', lambda _: covers+'<article>'+note+'\n'+body+'\n</article>', shell, count=1, flags=re.S)
    assert html.count('class="book-divider ') == (2 if num in PARTS else 1)
    html = re.sub(r'(<aside class="pagetoc"[^>]*>.*?<ol>).*?(</ol></aside>)', lambda m:m[1]+nav+m[2], html, count=1, flags=re.S)
    assert 'data-ref=' not in html
    assert "생성형 AI, 묻고 확인하고 활용하기" not in html
    # Verify preservation against the current source, not a historical count.
    assert len(re.findall(r'<table\b', html)) == len(re.findall(r'<table\b', body))
    assert len(re.findall(r'<svg\b', html)) == len(re.findall(r'<svg\b', body))
    assert len(re.findall(r'<svg\b', html)) >= 1, f"Chapter {num}: missing figure"
    return html


def supplementary_page(body, title, depth, titles):
    prefix = "../" * depth
    relative = "" if depth == 1 else "../"
    nav = '<li><a href="'+relative+'index.html">전체 목차</a></li><li><a href="'+relative+'prologue.html">시작하며</a></li>'
    nav += "".join(f'<li><a href="{relative}chapters/ch{i:02d}.html">Chapter {i} {escape(t)}</a></li>' for i,t in titles.items())
    nav += f'<li><a href="{relative}epilogue.html">마치며</a></li>'
    nav += "".join(f'<li><a href="{relative}appendix/{p}.html">{t}</a></li>' for p,t in (("prompts","부록 1. 프롬프트 예문"),("terms","부록 2. 용어 풀이"),("references","부록 3. 참고 자료")))
    return f'<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{escape(title)}</title><link rel="stylesheet" href="{prefix}assets/style.css?v=20261210-prompt-layout"><link rel="stylesheet" href="{prefix}assets/revision.css?v=20261210-prompt-layout"></head><body><header class="topbar"><a class="brand" href="{relative}index.html">묻고 확인하여 활용하는 생성형 AI</a><span>개정 검토본</span></header><div class="layout"><nav class="sidenav" aria-label="개정 목차"><h2>개정 원고</h2><ul>{nav}</ul></nav><main id="main"><article>{body}</article></main></div></body></html>'

def prepare_references(sources):
    intro = (ROOT / "src/revision/prologue.html").read_text(encoding="utf-8")
    order = list(dict.fromkeys(int(n) for n in re.findall(r'#bib-(\d+)', intro)))
    for source in sources:
        for key in re.findall(r'data-ref="([^"]+)"', source.read_text(encoding="utf-8")):
            n = CITATIONS[key]
            if n not in order:
                order.append(n)
    raw = (ROOT / "appendix/references.html").read_text(encoding="utf-8")
    records = {int(n): t for n,t in re.findall(r'<li id="bib-(\d+)">([\s\S]*?)</li>', raw)}
    used = len(order)
    order += [n for n in sorted(records) if n not in order]
    assert set(order) == set(records), "Missing bibliography entry"
    global REFERENCE_ORDER
    REFERENCE_ORDER = {old: i for i,old in enumerate(order,1)}
    items = "".join(f'<li id="bib-{i}">{records[old]}</li>' for i,old in enumerate(order[:used],1))
    supplemental = "".join(f'<li id="bib-{i}">{records[old]}</li>' for i,old in enumerate(order[used:],used+1))
    body = '<h1><span class="h-num">Appendix 3</span> <span class="h-title">참고 자료</span></h1><p class="lead">본문에서 처음 인용되는 순서로 번호를 부여합니다. 같은 자료는 동일한 번호를 사용합니다.</p><ol class="bib">'+items+'</ol>'
    if supplemental:
        body += f'<h2 id="supplemental">추가 참고 자료</h2><p>기존 원고에서 보존한 참고 자료입니다.</p><ol class="bib" start="{used+1}">{supplemental}</ol>'
    return body

def build_toc(titles):
    items = ['<p class="toc-front"><a href="prologue.html">시작하며</a></p>']
    for n, title in titles.items():
        if n in PARTS:
            if n != 1:
                items.append('</ol></section>')
            part, part_title, _ = PARTS[n]
            items.append(f'<section class="toc-part"><h3>Part {part}. {escape(part_title)}</h3><ol class="toc-chapters" start="{n}">')
        items.append(f'<li><a href="chapters/ch{n:02d}.html"><span class="toc-chapter-num">Chapter {n}</span> {escape(title)}</a></li>')
    items.append('</ol></section>')
    items.append('<p class="toc-back"><a href="epilogue.html">마치며</a></p>')
    items.append('<section class="toc-part"><h3>부록</h3><ul class="toc-appendices"><li><a href="appendix/prompts.html">부록 1. 프롬프트 예문</a></li><li><a href="appendix/terms.html">부록 2. 용어 풀이</a></li><li><a href="appendix/references.html">부록 3. 참고 자료</a></li></ul></section>')
    return "".join(items)


def build_supplements(titles, sources, references):
    files = []
    for name, depth in (("index",1),("prologue",1),("epilogue",1),("appendix/prompts",2),("appendix/terms",2),("appendix/references",2)):
        body = references if name == "appendix/references" else (ROOT / ("src/revision/"+name+".html")).read_text(encoding="utf-8")
        if name == "appendix/prompts":
            body = display_examples(body, "prompts")
        if name == "index":
            marker = '<div class="book-toc-entries"></div>'
            assert body.count(marker) == 1
            body = body.replace(marker, '<div class="book-toc-entries">'+build_toc(titles)+'</div>')
        if name == "prologue":
            body = re.sub(r'(#bib-)(\d+)("?>)(\d+)(</a>)', lambda m:m[1]+str(REFERENCE_ORDER[int(m[2])])+m[3]+str(REFERENCE_ORDER[int(m[2])])+m[5],body)
        if name == "epilogue":
            principles = []
            for i, source in enumerate(sources,1):
                s = source.read_text(encoding="utf-8")
                principle = re.search(r'<p class="principle">([\s\S]*?)</p>',s)[1]
                principles.append(f'<li><b>Chapter {i}. {escape(titles[i])}</b> — {principle}</li>')
            body = body.replace('<div class="chapter-principles"></div>', '<ul>'+"".join(principles)+'</ul>')
        path = SITE / ("revision/"+name+".html")
        path.parent.mkdir(parents=True,exist_ok=True)
        page_title = {"index": "묻고 확인하여 활용하는 생성형 AI", "prologue": "시작하며 | 개정 검토본"}.get(name, name+" | 개정 검토본")
        path.write_text(supplementary_page(body, page_title, depth, titles),encoding="utf-8")
        files.append(path)
    return files

def main():
    if SITE.exists():
        shutil.rmtree(SITE)
    SITE.mkdir()
    for name in ("assets", "chapters", "appendix"):
        shutil.copytree(ROOT / name, SITE / name)
    shutil.copy2(ROOT / "index.html", SITE / "legacy.html")
    (SITE / ".nojekyll").touch()
    sources = sorted((ROOT / "src/revision/chapters").glob("ch*.html"))
    assert len(sources) == 12
    titles = {}
    for source in sources:
        titles[int(source.stem[2:])] = re.search(r'<span class="h-title">([^<]+)</span>', source.read_text(encoding="utf-8"))[1]
    references = prepare_references(sources)
    paths = []
    for source in sources:
        path = SITE / "revision/chapters" / source.name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(build_chapter(source, titles), encoding="utf-8")
        paths.append(path)
    paths += build_supplements(titles, sources, references)
    # Keep the legacy source intact; the public entry point opens the current book.
    root = SITE / "index.html"
    root.write_text(
        '<!doctype html><html lang="ko"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        '<title>묻고 확인하여 활용하는 생성형 AI</title>'
        '<meta name="description" content="실무에서 믿고 쓰는 AI 활용 기준과 검증 습관">'
        '<meta http-equiv="refresh" content="0; url=revision/index.html">'
        '<link rel="canonical" href="revision/index.html"></head>'
        '<body><main><h1>묻고 확인하여 활용하는 생성형 AI</h1>'
        '<p>실무에서 믿고 쓰는 AI 활용 기준과 검증 습관</p>'
        '<p><a href="revision/index.html">최신 원고 읽기</a></p></main></body></html>',
        encoding="utf-8")
    assert '<title>묻고 확인하여 활용하는 생성형 AI</title>' in (SITE / "revision/index.html").read_text(encoding="utf-8")
    toc_page = (SITE / "revision/index.html").read_text(encoding="utf-8")
    intro_page = (SITE / "revision/prologue.html").read_text(encoding="utf-8")
    assert 'id="toc"' in toc_page and 'id="why"' not in toc_page
    assert 'id="why"' in intro_page and 'id="toc"' not in intro_page
    assert 'id="fig-0-1"' in intro_page and 'id="fig-0-1"' not in toc_page
    paths.append(root)
    for path in paths:
        doc = parse(path.read_text(encoding="utf-8"))
        for href in doc.links:
            u = urlsplit(href)
            if u.scheme or u.netloc:
                continue
            target = (path.parent / unquote(u.path)).resolve() if u.path else path
            assert target.is_file(), f"Missing asset or page: {path.name}: {href}"
            if u.fragment:
                assert u.fragment in (doc.ids if target == path else parse(target.read_text(encoding="utf-8")).ids), f"Missing anchor: {path.name}: {href}"
    css = SITE / "assets/style.css"
    assert css.is_file() and css.stat().st_size > 0
    for link in re.findall(r'url\(["\']?([^)"\']+)["\']?\)', css.read_text(encoding="utf-8")):
        if not urlsplit(link).scheme:
            assert (css.parent / link).is_file(), f"Missing CSS asset: {link}"
    print("PASS: review HTML generated; local CSS, font assets, links and citation anchors checked.")
    print("Generated", len(paths), "review pages")

if __name__ == "__main__":
    main()
