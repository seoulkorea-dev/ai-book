"""Deterministic checks for AI-Book examples, not AI product execution logs."""
import csv
from decimal import Decimal, ROUND_HALF_UP
from io import StringIO
D = Decimal

def round1(value):
    return value.quantize(D("0.1"), rounding=ROUND_HALF_UP)

def compound():
    expected = [["1040.0","1040.0","1040.7"],["1120.0","1124.9","1127.3"],["1200.0","1216.7","1221.0"],["1400.0","1480.2","1490.8"]]
    for n, wanted in zip((1, 3, 5, 10), expected):
        actual = [round1(D(1000)*(1+D("0.04")*n)), round1(D(1000)*D("1.04")**n), round1(D(1000)*(1+D("0.04")/12)**(12*n))]
        assert actual == list(map(D, wanted)), (n, actual)
        print("compound", n, *actual)

SAMPLE = '''ID,date,channel,amount
A01,2026.12.01,자사몰,100만원
A02,26/12/1,오픈마켓,"1,000,000"
A03,12월 2일,자사몰,50만원
A02,26/12/1,오픈마켓,"1,000,000"
A04,2026.12.03,자사몰,
A05,2026.12.03,오픈마켓,20만원'''

def clean_rows(source):
    rows = list(csv.DictReader(StringIO(source)))
    dates = {"2026.12.01":"2026-12-01","26/12/1":"2026-12-01","12월 2일":"2026-12-02","2026.12.03":"2026-12-03"}
    def amount(value):
        if not value:
            return None
        if value.endswith("만원"):
            return int(D(value[:-2])*10000)
        return int(value.replace(",", ""))
    groups = {}
    before = 0
    for row in rows:
        n = amount(row["amount"])
        before += n if n is not None else 0
        item = (dates[row["date"]], row["channel"], n)
        groups.setdefault(row["ID"], []).append((row, item))
    result, conflicts = {}, {}
    duplicates = 0
    for key, entries in groups.items():
        if any(item != entries[0][1] for _, item in entries):
            conflicts[key] = [row for row, _ in entries]
            continue
        result[key] = entries[0][1]
        duplicates += len(entries) - 1
    after = sum(v[2] for v in result.values() if v[2] is not None)
    missing = sum(v[2] is None for v in result.values())
    return (len(rows), len(result), before, after, duplicates, missing), conflicts

def clean():
    source = SAMPLE
    stats, conflicts = clean_rows(source)
    assert stats == (6,5,3700000,2700000,1,1) and not conflicts
    print("clean", *stats)
    # An extra row with a conflicting amount must quarantine all rows of A02.
    conflicting = source + '\nA02,26/12/1,오픈마켓,"900,000"'
    stats, conflicts = clean_rows(conflicting)
    assert stats == (7,4,4600000,1700000,0,1)
    assert set(conflicts) == {"A02"} and len(conflicts["A02"]) == 3
    # Simulate a correction approved by the source owner, retaining the original.
    corrected = source + '\nA02,26/12/1,오픈마켓,"1,000,000"'
    stats, conflicts = clean_rows(corrected)
    assert stats == (7,5,4700000,2700000,2,1) and not conflicts

def weighted():
    alternatives = [(4,5,2),(2,2,5),(3,3,4)]
    for weights, expected in [(("0.4","0.3","0.3"),("3.7","2.9","3.3")),(("0.2","0.2","0.6"),("3.0","3.8","3.6"))]:
        w = list(map(D,weights))
        assert sum(w)==1
        scores=[sum(D(x)*y for x,y in zip(a,w)) for a in alternatives]
        assert scores==list(map(D,expected))
        print("weighted",*scores)


def sales():
    """Compare actual Chapter 7 CSV and Table 7-5 expectations."""
    import re
    from html import unescape
    from pathlib import Path
    chapter = Path(__file__).resolve().parents[1] / "src/revision/chapters/ch07.html"
    blocks = re.findall(r"<pre><code>([\s\S]*?)</code></pre>", chapter.read_text(encoding="utf-8"))
    matches = [unescape(b) for b in blocks if b.startswith("월,채널,카테고리,")]
    assert len(matches) == 1, "Missing or duplicate Chapter 7 sales input"
    rows = list(csv.reader(StringIO(matches[0])))[1:]
    assert len(rows) == 10
    monthly, channels, categories, previous = {}, {}, {}, {}
    mismatches, flagged, affected = [], [], []
    for month, channel, category, amount, reported_mom, customers, reported_unit, note in rows:
        m, revenue, n = int(month.rstrip("월")), int(amount), int(customers)
        key = (m, channel, category)
        assert key not in previous
        monthly[m] = monthly.get(m, 0) + revenue
        channels[channel] = channels.get(channel, 0) + revenue
        categories[category] = categories.get(category, 0) + revenue
        unit = round1(D(revenue)*100/n)
        if unit != D(reported_unit):
            mismatches.append((key, "unit", unit))
        prior = previous.get((m-1, channel, category))
        if reported_mom:
            assert prior is not None
            mom = round1((D(revenue)/prior[0]-1)*100)
            if mom != D(reported_mom.rstrip("%")):
                mismatches.append((key, "mom", mom))
            if prior[1]:
                affected.append(key)
        quality = any(x in note for x in ("테스트 데이터", "누락 의심", "임시 집계"))
        if quality:
            flagged.append(key)
        previous[key] = (revenue, quality)
    assert monthly == {1:1200, 2:1080, 3:1350, 4:1320}
    assert channels == {"자사몰":3430, "오픈마켓":1520}
    assert categories == {"패션잡화":4600, "디지털가전":350}
    assert sum(monthly.values()) == sum(channels.values()) == sum(categories.values()) == 4950
    assert [round1((D(monthly[m])/monthly[m-1]-1)*100) for m in (2,3,4)] == list(map(D,("-10.0","25.0","-2.2")))
    assert mismatches == [((2,"자사몰","패션잡화"),"unit",D("6.0")), ((2,"자사몰","패션잡화"),"mom",D("-18.7"))]
    assert flagged == [(3,"자사몰","디지털가전"), (3,"오픈마켓","패션잡화"), (4,"오픈마켓","패션잡화")]
    assert affected == [(4,"자사몰","디지털가전"), (4,"오픈마켓","패션잡화")]
    print("sales", monthly, channels, categories, "mismatches", len(mismatches), "flagged", len(flagged), "affected", len(affected))

if __name__ == "__main__":
    compound()
    clean()
    weighted()
    sales()
