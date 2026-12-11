"""
test_fetch.py: checks tsr/fetch.py's Inline XBRL parser on a small synthetic report.
- index rows are assigned to the class whose section they follow;
- the shown index name comes from the table row;
- scale and sign are applied;
- the fund's own return is never kept, whether tagged with ClassAxis or (as some filers do)
  with an index axis and a class member.
Also: header ticker parsing, the ETF flag and the class rule of tsr/gates.py.
Run from the repo root: python tsr/test_fetch.py   (no network)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fetch  # noqa: E402

DOC = b"""<html xmlns="http://www.w3.org/1999/xhtml" xmlns:ix="http://www.xbrl.org/2013/inlineXBRL"
 xmlns:xbrli="http://www.xbrl.org/2003/instance" xmlns:xbrldi="http://xbrl.org/2006/xbrldi"><body>
<ix:header><ix:resources>
 <xbrli:context id="cA"><xbrli:entity><xbrli:identifier scheme="x">1</xbrli:identifier><xbrli:segment>
  <xbrldi:explicitMember dimension="oef:ClassAxis">abc:C000000001Member</xbrldi:explicitMember></xbrli:segment></xbrli:entity>
  <xbrli:period><xbrli:startDate>2024-01-01</xbrli:startDate><xbrli:endDate>2024-12-31</xbrli:endDate></xbrli:period></xbrli:context>
 <xbrli:context id="cB"><xbrli:entity><xbrli:identifier scheme="x">1</xbrli:identifier><xbrli:segment>
  <xbrldi:explicitMember dimension="oef:ClassAxis">abc:C000000002Member</xbrldi:explicitMember></xbrli:segment></xbrli:entity>
  <xbrli:period><xbrli:startDate>2024-01-01</xbrli:startDate><xbrli:endDate>2024-12-31</xbrli:endDate></xbrli:period></xbrli:context>
 <xbrli:context id="b1"><xbrli:entity><xbrli:identifier scheme="x">1</xbrli:identifier><xbrli:segment>
  <xbrldi:explicitMember dimension="oef:BroadBasedIndexAxis">abc:SP500Member</xbrldi:explicitMember></xbrli:segment></xbrli:entity>
  <xbrli:period><xbrli:startDate>2024-01-01</xbrli:startDate><xbrli:endDate>2024-12-31</xbrli:endDate></xbrli:period></xbrli:context>
 <xbrli:context id="f1"><xbrli:entity><xbrli:identifier scheme="x">1</xbrli:identifier><xbrli:segment>
  <xbrldi:explicitMember dimension="oef:AdditionalIndexAxis">abc:C000000001_NoLoadClassMember_1YRMember</xbrldi:explicitMember></xbrli:segment></xbrli:entity>
  <xbrli:period><xbrli:startDate>2024-01-01</xbrli:startDate><xbrli:endDate>2024-12-31</xbrli:endDate></xbrli:period></xbrli:context>
 <xbrli:context id="a1"><xbrli:entity><xbrli:identifier scheme="x">1</xbrli:identifier><xbrli:segment>
  <xbrldi:explicitMember dimension="oef:AdditionalIndexAxis">abc:R2000VMember</xbrldi:explicitMember></xbrli:segment></xbrli:entity>
  <xbrli:period><xbrli:startDate>2024-01-01</xbrli:startDate><xbrli:endDate>2024-12-31</xbrli:endDate></xbrli:period></xbrli:context>
</ix:resources></ix:header>
<p><ix:nonNumeric name="oef:ClassName" contextRef="cA">Class A</ix:nonNumeric></p>
<table><tr><td>Class A</td><td><ix:nonFraction name="oef:AvgAnnlRtrPct" contextRef="cA" scale="-2">99.9</ix:nonFraction></td></tr>
<tr><td>S&amp;P 500 Index</td><td><ix:nonFraction name="oef:AvgAnnlRtrPct" contextRef="b1" scale="-2">25.02</ix:nonFraction></td></tr>
<tr><td>Class A (incl. 5.75% sales charge)</td><td><ix:nonFraction name="oef:AvgAnnlRtrPct" contextRef="f1" scale="-2">88.8</ix:nonFraction></td></tr>
<tr><td>Russell 2000 Value Index</td><td><ix:nonFraction name="oef:AvgAnnlRtrPct" contextRef="a1" scale="-2" sign="-">1.5</ix:nonFraction></td></tr></table>
<table><tr><td>2024-12-31</td><td><ix:nonFraction name="oef:AcctVal" contextRef="b1">12502</ix:nonFraction></td><td><ix:nonFraction name="oef:AcctVal" contextRef="f1">77777</ix:nonFraction></td><td><ix:nonFraction name="oef:AcctVal" contextRef="cA">66666</ix:nonFraction></td></tr></table>
<p><ix:nonNumeric name="oef:ClassName" contextRef="cB">Class B</ix:nonNumeric></p>
<table><tr><td>S&amp;P 500 Index</td><td><ix:nonFraction name="oef:AvgAnnlRtrPct" contextRef="b1" scale="-2">25.02</ix:nonFraction></td></tr></table>
</body></html>"""


def test_parse():
    rows, classes = fetch.parse_ixbrl(DOC)
    assert classes == ["C000000001", "C000000002"], classes
    assert len(rows) == 3, rows
    assert all(abs(r["value"] - 0.999) > 1e-9 and abs(r["value"] - 0.888) > 1e-9 for r in rows), "fund return was kept"
    a = [r for r in rows if r["class"] == "C000000001"]
    assert [(r["axis"], r["name"]) for r in a] == [("broad", "S&P 500 Index"), ("additional", "Russell 2000 Value Index")]
    assert abs(a[0]["value"] - 0.2502) < 1e-12 and abs(a[1]["value"] + 0.015) < 1e-12
    b = [r for r in rows if r["class"] == "C000000002"]
    assert len(b) == 1 and b[0]["axis"] == "broad"
    _, _, lines = fetch.parse_ixbrl_full(DOC)
    assert [(l["axis"], l["value"]) for l in lines] == [("broad", 12502.0)], lines
    print("parser: classes assigned, names read, scale and sign applied, fund return not kept;")
    print("        line graph keeps the index value only (fund lines dropped)")


HDR = """<SEC-HEADER>
<SERIES-AND-CLASSES-CONTRACTS-DATA>
<EXISTING-SERIES-AND-CLASSES-CONTRACTS>
<SERIES>
<SERIES-ID>S000000001
<CLASS-CONTRACT>
<CLASS-CONTRACT-ID>C000000001
<CLASS-CONTRACT-TICKER-SYMBOL>ABCDX
</CLASS-CONTRACT>
<CLASS-CONTRACT>
<CLASS-CONTRACT-ID>C000000002
<CLASS-CONTRACT-TICKER-SYMBOL>abc
</CLASS-CONTRACT>
</SERIES>
<SERIES>
<SERIES-ID>S000000002
<CLASS-CONTRACT>
<CLASS-CONTRACT-ID>C000000003
</CLASS-CONTRACT>
</SERIES>
</EXISTING-SERIES-AND-CLASSES-CONTRACTS>
"""


def test_tickers_and_etf_flag():
    import pandas as pd
    import gates
    assert fetch.header_tickers(HDR) == {"S000000001": ["ABC", "ABCDX"], "S000000002": []}
    t = pd.DataFrame({"SERIES_ID": ["S1", "S2", "S3", "S4", "S5", "S6"], "cik": ["1", "1", "2", "2", "3", "3"],
                      "series_name": ["Vanguard Index", "Fund", "Select Sector SPDR", "Trust Fund", "Mutual", "Mutual 2"]})
    tick = {"S1": {"VFIAX", "VOO"}, "S2": {"ABCDX"}, "S3": {"XLE"}, "S5": {"MUTFX"}}
    d = gates.etf_flags(t, tick).set_index("SERIES_ID")
    # S1 has an ETF share class; S3 an exchange ticker; S4 has no ticker but its registrant
    # only has exchange tickers; S2 and S5 are mutual funds; S6 has no ticker in a mutual fund trust
    assert d.etf.to_dict() == {"S1": True, "S2": False, "S3": True, "S4": True, "S5": False, "S6": False}, d
    assert d.loc["S4", "etf_rule"] == "ETF-only registrant" and d.loc["S3", "etf_rule"] == "exchange ticker"
    print("ETF flag: exchange tickers, ETF share classes and ETF-only registrants flagged; mutual funds kept")


def test_class_rule():
    import gates

    def row(c, axis, v, member="m"):
        return {"class": c, "axis": axis, "member": member + axis, "name": "X Index", "start": "2023-12-31",
                "end": "2024-12-31", "value": v}
    j = {"report": "2024-12-31", "series": {"S1": ["C000000002", "C000000001"]},
         "index_rows": [row("C000000001", "additional", 0.20, "a"), row("C000000001", "additional", 0.25, "b"),
                        row("C000000002", "broad", 0.25), row("C000000002", "additional", 0.20)]}
    rows = gates.pick_class_rows(j, "S1")
    assert {r["class"] for r in rows} == {"C000000002"}, rows    # the class with a broad row wins
    j["series"]["S1"] = ["C000000001"]
    assert {r["axis"] for r in gates.pick_class_rows(j, "S1")} == {"additional"}   # fallback: first with rows
    assert gates.pick_class_rows({"report": "2024-12-31", "series": {}, "index_rows": []}, "S1") is None
    print("class rule: first class with a broad and an additional 1-year row, else fallbacks")



def test_prior_semiannual_by_series():
    blocks = [{"form": ["N-CSR", "N-CSRS", "N-CSRS"], "filingDate": ["2025-03-01", "2025-01-10", "2024-08-01"],
               "accessionNumber": ["a0", "a2", "a1"], "primaryDocument": ["d0", "d2", "d1"]},
              {"form": ["N-CSRS", "N-CSRS"], "filingDate": ["2024-09-01", "2024-07-01"],
               "accessionNumber": ["a3", "aold"], "primaryDocument": ["d3", "dold"]}]
    c = fetch.semiannual_before(blocks, "1", "2025-03-01")
    assert [f["acc"] for f in c] == ["a2", "a3", "a1"]       # older page included, pre-compliance dropped
    hdr = {"a2": {"S000000001": ["C000000001"]}, "a3": {"S000000002": ["C000000002"], "S000000001": ["C000000009"]},
           "a1": {"S000000003": ["C000000003"]}}
    rows = {"a2": set(), "a3": {"C000000002"}, "a1": {"C000000003"}}
    opened = []
    out = fetch.prior_semiannual_by_series(["S000000001", "S000000002", "S000000003", "S000000004"], c,
                                           lambda f: hdr[f["acc"]], lambda f: opened.append(f["acc"]) or rows[f["acc"]])
    assert out["S000000001"] == {"acc": "a2", "filed": "2025-01-10", "has_index_rows": False}   # newest listing it
    assert out["S000000002"]["acc"] == "a3" and out["S000000002"]["has_index_rows"]
    assert out["S000000003"]["acc"] == "a1" and out["S000000003"]["has_index_rows"]
    assert "S000000004" not in out
    assert opened == ["a2", "a3", "a1"]


def test_graph_return():
    import gates

    def lr(cls, end, v, m="IdxA"):
        return {"class": cls, "member": m, "end": end, "value": v, "name": m}
    j = {"report": "2024-12-31", "series": {"S000000001": ["C000000002"]},
         "line_rows": [lr("C000000001", "2022-12-31", 10000), lr("C000000001", "2023-12-31", 11000),   # other class
                       lr("C000000002", "2022-12-31", 20000), lr("C000000002", "2023-12-31", 21000),   # own class
                       lr("C000000002", "2024-12-31", 23100)]}
    r = gates.graph_return(j, "S000000001", "IdxA", 0.10)
    assert abs(r - 0.05) < 1e-12                     # own class first: 21000/20000 - 1
    assert gates.graph_return(j, "S000000001", "IdxA", 0.30) is not None   # own graph fails the E check
    assert abs(gates.graph_return(j, "S000000001", "IdxA", 0.30) - 0.10) < 1e-12  # so the other graph is used
    j2 = {"report": "2024-12-31", "series": {"S000000001": ["C000000001"]},
          "line_rows": [lr("C000000001", "2022-12-31", 10000), lr("C000000002", "2023-12-31", 21000)]}
    assert gates.graph_return(j2, "S000000001", "IdxA", 0.1) is None   # dates split over two graphs


def test_trailing12():
    import numpy as np
    import pandas as pd
    import flows
    months = list(pd.period_range("2020-01", "2021-06", freq="M"))
    del months[5]                                   # 2020-06 missing
    m = pd.DataFrame({"series_id": "S", "month": months, "lr": 0.01})
    t = flows.trailing12(m).to_numpy()
    by = dict(zip(m.month.astype(str), t))
    assert np.isnan(by["2021-01"])                  # window 2020-01..2020-12 has a gap
    assert np.isnan(by["2021-06"])                  # window 2020-06..2021-05 includes the gap
    m2 = pd.DataFrame({"series_id": "T", "month": pd.period_range("2020-01", "2021-02", freq="M"), "lr": 0.01})
    t2 = flows.trailing12(m2).to_numpy()
    assert np.isnan(t2[11]) and abs(t2[12] - 0.12) < 1e-12 and abs(t2[13] - 0.12) < 1e-12

if __name__ == "__main__":
    test_parse()
    test_tickers_and_etf_flag()
    test_class_rule()
    test_prior_semiannual_by_series()
    test_graph_return()
    test_trailing12()
    print("all tests passed")
