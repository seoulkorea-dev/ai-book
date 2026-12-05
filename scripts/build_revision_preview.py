#!/usr/bin/env python3
"""Build the review HTML without changing the existing book pages."""
from pathlib import Path
import re
import shutil
from html.parser import HTMLParser
from html import escape
from urllib.parse import urlsplit, unquote

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "_site"
SRC = ROOT / "src/revision/chapters/ch01.html"
TEMPLATE = ROOT / "revision/chapters/ch01.html"
CITATIONS = {"openai-2023":10,"rohrbach-2018":11,"koenecke-2024":12,"vaswani-2017":13,"gemini-2023":14,"liu-2023":15,"petrov-2023":16,"ouyang-2022":17,"bai-2022":18,"moran-2024":19,"teo-2023":20,"anthropic-xml-tags":21,"zheng-2024":22,"brown-2020":23,"kojima-2022":24,"wang-2022":25,"yao-2023":26,"zhao-2021":27,"wei-2022":28,"turpin-2023":29,"anthropic-2025-cot-faithfulness":30,"openai-reasoning-best-practices":31,"anthropic-opus-4-6":32,"anthropic-thinking":33,"yao-2022":34,"wu-2022":35,"holtzman-2019":36,"anthropic-api-2026-10-21":37,"anthropic-model-migration":38,"ji-2023":39,"kalai-2025":40,"lewis-2020":41,"mata-2023":9,"reuters-2023-bard":42,"eso-2m1207b":43,"parasuraman-2010":44,"walters-2023":45,"nature-2023":46,"openai-classifier-2023":47,"liang-2023":48,"anthropic-economic-index-2025":49,"anthropic-mcp-2024":50,"anthropic-mcp-aaif-2025":51,"reuters-2018-amazon":52,"kr-copyright-act":53,"usco-zarya-2023":54,"usco-ai-guidance-2023":55,"getty-v-stability-2025":56,"nyt-v-openai-2023":57,"bartz-fair-use-2025":58,"bartz-settlement-2026":59,"eu-omnibus-2026":60,"kr-ai-basic-act":61,"msit-ai-act-2026":8,"msit-guideline-2026":62,"iea-2025":63,"lee-2025":64,"owasp-llm-2025":65,"anthropic-agents-2024":66,"eu-ai-act-2024":7,"dellacqua-2026":6,"nist-generative-ai":67,"google-ml-glossary":68,"google-generative-model":69}


PARTS = {
    1: (1, "생성형 AI의 이해", "기술의 범위와 생성 모델의 작동 원리"),
    3: (2, "생성형 AI 활용 기술", "요청·정보 전달·결과 검증"),
    6: (3, "생성형 AI의 실무 활용", "학습·업무·프로젝트·콘텐츠 제작"),
    10: (4, "AI 활용의 확장과 책임", "도구 선택·역량·윤리와 보안"),
}
SUBTITLES = {
    1: "기술의 범위와 모델·제품의 역할",
    2: "토큰 생성·학습·처리 한도",
    3: "목적과 조건을 전달하는 요청 설계",
    4: "작업에 필요한 자료와 지시의 구성",
    5: "원문 대조와 평가 기준에 따른 개선",
    6: "이해·학습·문헌 확인",
    7: "문서 작성·계산·해석과 검증",
    8: "범위·일정·위험과 담당자의 결정",
    9: "매체별 제작 조건과 결과 확인",
    10: "제품·모델·실행 권한의 구분",
    11: "행동 기반 역량 평가와 조직 확대",
    12: "공정성·권리·보안과 조직의 책임",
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
    body = source.read_text(encoding="utf-8")
    assert '<h2 id="principle">설계 원칙과 점검 질문</h2>' in body, f"Chapter {num}: missing closing section"
    closing = body.split('<h2 id="principle">', 1)[1]
    assert '<p class="principle">' in closing
    assert len(re.findall(r'<li>[^<]+\?</li>', closing)) == 3, f"Chapter {num}: expected three questions"
    assert not re.search(r'<h[23][^>]*>참고 (자료|문헌)</h[23]>', body), f"Chapter {num}: references belong in appendix"
    shell = TEMPLATE.read_text(encoding="utf-8")
    def citation(m):
        n = CITATIONS[m[1]]
        return f'<sup class="cite"><a href="../../appendix/references.html#bib-{n}">{n}</a></sup>'
    body = re.sub(r'<sup class="cite" data-ref="([^"]+)"></sup>', citation, body)
    nav = "\n".join(f'<li><a href="#{ident}">{title}</a></li>' for ident, title in re.findall(r'<h2 id="([^"]+)">([^<]+)</h2>', body))
    note = '<p class="preview-note" style="color:#625D52;font-size:14px">개정 집필 검토본 · 최종 출판 검수 전 · 20261206-r8</p>'
    shell = shell.replace("20261206-r5", "20261206-r8")
    shell = re.sub(r"<title>.*?</title>", f"<title>Chapter {num} {titles[num]} | 개정 검토본</title>", shell)
    items = "".join(f'<li><a href="ch{i:02d}.html"' + (' aria-current="page"' if i == num else "") + f'>Chapter {i} {title}</a></li>' for i, title in titles.items())
    shell = re.sub(r'(<nav class="sidenav"[^>]*>.*?<ul>).*?(</ul></nav>)', lambda m:m[1]+items+'<li><a href="../../index.html">기존 원고 목차</a></li>'+m[2], shell, count=1, flags=re.S)
    covers = (divider("Part", *PARTS[num]) if num in PARTS else "") + divider("Chapter", num, titles[num], SUBTITLES[num])
    html = re.sub(r'<article>.*?</article>', lambda _: covers+'<article>'+note+'\n'+body+'\n</article>', shell, count=1, flags=re.S)
    assert html.count('class="book-divider ') == (2 if num in PARTS else 1)
    html = re.sub(r'(<aside class="pagetoc"[^>]*>.*?<ol>).*?(</ol></aside>)', lambda m:m[1]+nav+m[2], html, count=1, flags=re.S)
    assert 'data-ref=' not in html
    if num == 1:
        assert len(re.findall(r'<table\b', html)) == 4
        assert len(re.findall(r'<svg\b', html)) == 2
    assert len(re.findall(r'<svg\b', html)) >= 1, f"Chapter {num}: missing figure"
    return html

def main():
    if SITE.exists():
        shutil.rmtree(SITE)
    SITE.mkdir()
    for name in ("assets", "chapters", "appendix"):
        shutil.copytree(ROOT / name, SITE / name)
    shutil.copy2(ROOT / "index.html", SITE / "index.html")
    (SITE / ".nojekyll").touch()
    sources = sorted((ROOT / "src/revision/chapters").glob("ch*.html"))
    assert len(sources) == 12
    titles = {}
    for source in sources:
        titles[int(source.stem[2:])] = re.search(r'<span class="h-title">([^<]+)</span>', source.read_text(encoding="utf-8"))[1]
    paths = []
    for source in sources:
        path = SITE / "revision/chapters" / source.name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(build_chapter(source, titles), encoding="utf-8")
        paths.append(path)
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
    print("Generated", len(paths), "review chapters")

if __name__ == "__main__":
    main()
