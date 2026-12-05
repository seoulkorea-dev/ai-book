#!/usr/bin/env python3
"""Build the review HTML without changing the existing book pages."""
from pathlib import Path
import re
import shutil
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "_site"
SRC = ROOT / "src/revision/chapters/ch01.html"
TEMPLATE = ROOT / "revision/chapters/ch01.html"
CITATIONS = {"openai-2023": 10, "rohrbach-2018": 11, "koenecke-2024": 12}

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

def build_chapter():
    body = SRC.read_text(encoding="utf-8")
    shell = TEMPLATE.read_text(encoding="utf-8")
    def citation(m):
        n = CITATIONS[m[1]]
        return f'<sup class="cite"><a href="../../appendix/references.html#bib-{n}">{n}</a></sup>'
    body = re.sub(r'<sup class="cite" data-ref="([^"]+)"></sup>', citation, body)
    def table(m):
        inner = m[1]
        cols = len(re.findall(r'<th>.*?</th>', inner, flags=re.S))
        labels = re.findall(r'<tr>\s*<t[dh]>(.*?)</t[dh]>', inner, flags=re.S)
        widest = max(sum(1 if ord(c)>127 else .55 for c in re.sub(r'<[^>]+>', '', x)) for x in labels)
        width = int(widest + 2.999)
        return f'<table><colgroup><col style="width:{width}em">' + "<col>"*(cols-1) + "</colgroup>" + inner + "</table>"
    body = re.sub(r'<table\b[^>]*><colgroup>.*?</colgroup>(.*?)</table>', table, body, flags=re.S)
    nav = "\n".join(f'<li><a href="#{ident}">{title}</a></li>' for ident, title in re.findall(r'<h2 id="([^"]+)">([^<]+)</h2>', body))
    note = '<p class="preview-note" style="color:#625D52;font-size:14px">개정 집필 초안 · 기존 원고 및 main 변경 없음</p>'
    html = re.sub(r'<article>.*?</article>', lambda _: '<article>'+note+'\n'+body+'\n</article>', shell, count=1, flags=re.S)
    html = re.sub(r'(<aside class="pagetoc"[^>]*>.*?<ol>).*?(</ol></aside>)', lambda m:m[1]+nav+m[2], html, count=1, flags=re.S)
    assert 'data-ref=' not in html
    assert len(re.findall(r'<table>', html)) == 7, "Unexpected table count; update validation after approved changes"
    return html

def main():
    if SITE.exists():
        shutil.rmtree(SITE)
    SITE.mkdir()
    for name in ("assets", "chapters", "appendix"):
        shutil.copytree(ROOT / name, SITE / name)
    shutil.copy2(ROOT / "index.html", SITE / "index.html")
    (SITE / ".nojekyll").touch()
    path = SITE / "revision/chapters/ch01.html"
    path.parent.mkdir(parents=True)
    html = build_chapter()
    path.write_text(html, encoding="utf-8")
    doc = parse(html)
    for href in doc.links:
        u = urlsplit(href)
        if u.scheme or u.netloc:
            continue
        target = (path.parent / unquote(u.path)).resolve() if u.path else path
        assert target.is_file(), f"Missing asset or page: {href}"
        if u.fragment:
            assert u.fragment in (doc.ids if target == path else parse(target.read_text(encoding="utf-8")).ids), f"Missing anchor: {href}"
    css = SITE / "assets/style.css"
    assert css.is_file() and css.stat().st_size > 0
    for link in re.findall(r'url\(["\']?([^)"\']+)["\']?\)', css.read_text(encoding="utf-8")):
        if not urlsplit(link).scheme:
            assert (css.parent / link).is_file(), f"Missing CSS asset: {link}"
    print("PASS: review HTML generated; local CSS, font assets, links and citation anchors checked.")
    print(path.relative_to(ROOT))

if __name__ == "__main__":
    main()
