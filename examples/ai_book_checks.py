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

def clean():
    source = """ID,date,channel,amount
A01,2026.12.01,자사몰,100만원
A02,26/12/1,오픈마켓,"1,000,000"
A03,12월 2일,자사몰,50만원
A02,26/12/1,오픈마켓,"1,000,000"
A04,2026.12.03,자사몰,
A05,2026.12.03,오픈마켓,20만원"""
    rows = list(csv.DictReader(StringIO(source)))
    dates = {"2026.12.01":"2026-12-01","26/12/1":"2026-12-01","12월 2일":"2026-12-02","2026.12.03":"2026-12-03"}
    def amount(value):
        if not value:
            return None
        if value.endswith("만원"):
            return int(D(value[:-2])*10000)
        return int(value.replace(",", ""))
    result = {}
    before = 0
    duplicates = 0
    for row in rows:
        n = amount(row["amount"])
        before += n if n is not None else 0
        item = (dates[row["date"]], row["channel"], n)
        key = row["ID"]
        if key in result:
            assert result[key] == item, "Conflicting transaction ID: "+key
            duplicates += 1
        else:
            result[key] = item
    after = sum(v[2] for v in result.values() if v[2] is not None)
    missing = sum(v[2] is None for v in result.values())
    assert (len(rows),len(result),before,after,duplicates,missing) == (6,5,3700000,2700000,1,1)
    print("clean",len(rows),len(result),before,after,duplicates,missing)

def weighted():
    alternatives = [(4,5,2),(2,2,5),(3,3,4)]
    for weights, expected in [(("0.4","0.3","0.3"),("3.7","2.9","3.3")),(("0.2","0.2","0.6"),("3.0","3.8","3.6"))]:
        w = list(map(D,weights))
        assert sum(w)==1
        scores=[sum(D(x)*y for x,y in zip(a,w)) for a in alternatives]
        assert scores==list(map(D,expected))
        print("weighted",*scores)

if __name__ == "__main__":
    compound()
    clean()
    weighted()
