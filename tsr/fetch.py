"""
fetch.py: the first annual tailored shareholder report (TSR) of each target fund series,
for the count gates of idea 1 in docs/novelty-audit/ideas-round3-2026-12-08.md.

The SEC tailored shareholder report rule (compliance 2024-07-24) requires an annual
report that compares the fund's return with an "appropriate broad-based securities market
index" and allows additional (narrower) indexes. Reports are filed inside Form N-CSR and
tagged in Inline XBRL (oef taxonomy): index rows of the average annual return table carry
oef:AvgAnnlRtrPct in a context whose only dimension is oef:BroadBasedIndexAxis or
oef:AdditionalIndexAxis.

What is read and kept (blindness, see tsr/README.md):
- kept: filing date, report period, series and class ids (filing header), and for each
  index row: axis (broad or additional), member, the name shown in the table row, period,
  value. Index returns are public market data, not fund outcomes.
- never kept: the fund's own returns (contexts with oef:ClassAxis), expenses, holdings,
  flows. The HTML itself is not stored.

Targets: non-ETF-named equity series on nport_cache/equity_series_2023q1.csv that filed
N-PORT in 2024 (the idea 1 universe in ideas3/counts.py), each with its first fiscal
year-end on or after 2024-07-25. ETFs whose names lack the word ETF are removed afterwards
from share-class tickers in the cached headers (tsr/gates.py, etf_flags).

Run from the repo root (needs SEC_CONTACT_EMAIL, see APIS.md; about 6 requests a second):
    python tsr/fetch.py [--limit N]
Cache: tsr_cache/ (gitignored): sub/ submissions JSON, hdr/ filing headers, ix/ one
extracted JSON per filing. Resumable; deterministic given the SEC files.
"""
import argparse
import json
import os
import re
import sys
import time
from pathlib import Path

import pandas as pd
import requests
from lxml import etree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ideas3"))
from counts import ETF_RE, load_nport  # noqa: E402

CACHE = ROOT / "tsr_cache"
PAUSE = 0.16
RULE_DATE = pd.Timestamp("2024-07-25")   # first annual period ending after the 2024-07-24 compliance date
IX = "{http://www.xbrl.org/2013/inlineXBRL}"
XBRLI = "{http://www.xbrl.org/2003/instance}"
XDI = "{http://xbrl.org/2006/xbrldi}"
XHTML = "{http://www.w3.org/1999/xhtml}"
FAILED = []
INDEX_AXES = {"oef:BroadBasedIndexAxis": "broad", "oef:AdditionalIndexAxis": "additional"}
CLASS_RE = re.compile(r"C\d{9}")
# Some filers (mostly Fidelity: members like C000016598_NoLoadClassMember_1YRMember) tag a
# share class's OWN return with an index axis. Those are fund returns, not index returns,
# and are dropped: a member that embeds a class id and "Class", or a row label that names a
# share class and no index.
CLASS_MEMBER_RE = re.compile(r"C\d{9}.*Class", re.I)
INDEX_WORDS = re.compile(r"INDEX|S&P|RUSSELL|MSCI|BLOOMBERG|FTSE|CRSP|WILSHIRE|DOW JONES|NASDAQ|BENCHMARK|COMPOSITE|"
                         r"AVERAGE|ICE |BOFA|MORNINGSTAR|LIPPER|STOXX|NIKKEI|TOPIX|CPI|CONSUMER PRICE|TREASURY|BILL", re.I)
CLASS_WORDS = re.compile(r"\bCLASS\b|SALES CHARGE|\bLOAD\b|\bSHARES\b|INVESTOR|INSTITUTIONAL|ADMIRAL|ADVISOR|\bNAV\b|"
                         r"WITH(OUT)? |FUND\b|PORTFOLIO\b", re.I)


def is_fund_row(r):
    return bool(CLASS_MEMBER_RE.search(r.get("member") or "")) or bool(
        CLASS_WORDS.search(r.get("name") or "") and not INDEX_WORDS.search(r.get("name") or ""))


def session():
    ua = os.environ.get("SEC_CONTACT_EMAIL")
    if not ua:
        sys.exit("Set SEC_CONTACT_EMAIL (see APIS.md).")
    s = requests.Session()
    s.headers["User-Agent"] = "CME-Validation " + ua
    return s


def get(s, url, path=None, binary=False, tries=4):
    """Cached GET. With s=None it reads the cache only (no network) and returns None on a miss."""
    if path is not None and path.exists():
        return path.read_bytes() if binary else path.read_text()
    if s is None:
        return None
    for t in range(tries):
        time.sleep(PAUSE * (1 + 3 * t))
        try:
            r = s.get(url, timeout=60)
            if r.status_code == 404:
                return None
            r.raise_for_status()
            data = r.content if binary else r.text
            if path is not None:
                path.parent.mkdir(parents=True, exist_ok=True)
                (path.write_bytes if binary else path.write_text)(data)
            return data
        except requests.RequestException as e:
            if t == tries - 1:   # give up on this URL, log it, carry on (rerun to retry)
                FAILED.append({"url": url, "error": str(e)[:200]})
                return None
    return None


def targets(nport_cache, etf=False):
    """etf=False: the non-ETF universe (idea 1 gates). etf=True: ETF-named series (falsification F4)."""
    r, _ = load_nport(nport_cache)
    eq = set(pd.read_csv(nport_cache / "equity_series_2023q1.csv", dtype=str, keep_default_na=False).SERIES_ID)
    x = r[(r.filing_date.dt.year == 2024) & r.SERIES_ID.isin(eq)].dropna(subset=["fye"])
    x = x.sort_values(["SERIES_ID", "filing_date", "ACCESSION_NUMBER"]).assign(m=x.fye.dt.month, d=x.fye.dt.day)
    g = x.groupby("SERIES_ID")

    def mode_last(s):   # same tie rule as ideas3/counts.py: mode, ties to the latest filing
        vc = s.value_counts()
        top = vc[vc == vc.max()].index
        return s.iloc[-1] if len(top) > 1 and s.iloc[-1] in top else top.min()

    t = pd.DataFrame({"fye_month": g.m.agg(mode_last), "series_name": g.SERIES_NAME.last(), "cik": g.CIK.last()})
    is_etf = t.series_name.str.contains(ETF_RE, case=False, regex=True, na=False)
    t = t[is_etf] if etf else t[~is_etf]
    end = [pd.Timestamp(2024, m, 1) + pd.offsets.MonthEnd(0) for m in t.fye_month]
    end = [e if e >= RULE_DATE else e + pd.DateOffset(years=1) + pd.offsets.MonthEnd(0) for e in end]
    t["target_end"] = [e.strftime("%Y-%m-%d") for e in end]
    t["cik"] = t.cik.str.lstrip("0")
    return t.reset_index()


def submission_blocks(s, cik):
    """The submissions 'recent' block plus every older page that reaches back past mid-2024."""
    raw = get(s, f"https://data.sec.gov/submissions/CIK{int(cik):010d}.json", CACHE / "sub" / f"{cik}.json")
    if raw is None:
        return []
    j = json.loads(raw)
    blocks = [j["filings"]["recent"]]
    for f in j["filings"].get("files", []):   # older pages, only if they reach back past mid-2024
        if f.get("filingTo", "") >= "2024-07-01":
            more = get(s, "https://data.sec.gov/submissions/" + f["name"], CACHE / "sub" / f["name"])
            if more:
                blocks.append(json.loads(more))
    return blocks


def semiannual_before(blocks, cik, annual_filed, start="2024-07-25"):
    """Every N-CSRS with start <= filing date < annual_filed, from all blocks, newest first."""
    out = {}
    for b in blocks:
        for i, form in enumerate(b["form"]):
            if form == "N-CSRS" and start <= b["filingDate"][i] < annual_filed:
                out[b["accessionNumber"][i]] = {"acc": b["accessionNumber"][i], "filed": b["filingDate"][i],
                                                "doc": b["primaryDocument"][i], "cik": cik}
    return sorted(out.values(), key=lambda f: (f["filed"], f["acc"]), reverse=True)


def prior_semiannual_by_series(target_series, candidates, header_fn, class_rows_fn):
    """For each target series: the newest candidate N-CSRS whose header lists that series, and
    whether that filing's index rows cover one of the series' classes. header_fn(f) gives
    {sid: [class ids]}; class_rows_fn(f) gives the set of classes with index rows (called only
    for filings that list a target series). Returns {sid: {acc, filed, has_index_rows}}."""
    out, rows_cache = {}, {}
    for f in candidates:
        left = [sid for sid in target_series if sid not in out]
        if not left:
            break
        ser = header_fn(f)
        hit = [sid for sid in left if sid in ser]
        if not hit:
            continue
        if f["acc"] not in rows_cache:
            rows_cache[f["acc"]] = set(class_rows_fn(f))
        for sid in hit:
            out[sid] = {"acc": f["acc"], "filed": f["filed"],
                        "has_index_rows": bool(rows_cache[f["acc"]] & set(ser[sid]))}
    return out


def ncsr_filings(s, cik):
    blocks = submission_blocks(s, cik)
    out = []
    for b in blocks:
        for i, form in enumerate(b["form"]):
            if form == "N-CSR" and b["filingDate"][i] >= "2024-07-25":
                out.append({"acc": b["accessionNumber"][i], "filed": b["filingDate"][i],
                            "report": b.get("reportDate", [""] * len(b["form"]))[i],
                            "doc": b["primaryDocument"][i], "cik": cik})
    return out


def header(s, f):
    acc = f["acc"]
    raw = get(s, f"https://www.sec.gov/Archives/edgar/data/{f['cik']}/{acc.replace('-', '')}/{acc}.hdr.sgml",
              CACHE / "hdr" / f"{acc}.sgml")
    if raw is None:
        return {}
    series = {}
    for blk in re.findall(r"<SERIES>(.*?)</SERIES>", raw, re.S):
        sid = re.search(r"<SERIES-ID>(S\d{9})", blk)
        if sid:
            series[sid.group(1)] = sorted(set(re.findall(r"<CLASS-CONTRACT-ID>(C\d{9})", blk)))
    return series


def header_tickers(raw):
    """Share-class ticker symbols per series in a filing header (SGML): {series id: [tickers]}."""
    out = {}
    for blk in re.findall(r"<SERIES>(.*?)</SERIES>", raw or "", re.S):
        sid = re.search(r"<SERIES-ID>(S\d{9})", blk)
        if sid:
            out[sid.group(1)] = sorted({t.strip().upper() for t in
                                        re.findall(r"<CLASS-CONTRACT-TICKER-SYMBOL>([^\s<]+)", blk)})
    return out


def row_name(el):
    tr = el
    while tr is not None and tr.tag != XHTML + "tr":
        tr = tr.getparent()
    if tr is None:
        return ""
    cells = [c for c in tr if c.tag in (XHTML + "td", XHTML + "th")]
    return " ".join("".join(cells[0].itertext()).split()) if cells else ""


def number(el):
    txt = "".join(el.itertext()).strip().replace(",", "")
    if txt in ("", "-", "\u2014"):   # blank, hyphen or em dash placeholder
        return None
    try:
        v = float(txt) * 10 ** int(el.get("scale", "0"))
    except ValueError:
        return None
    return -v if el.get("sign") == "-" else v


def parse_ixbrl(html_bytes):
    rows, classes, _ = parse_ixbrl_full(html_bytes)
    return rows, classes


def parse_ixbrl_full(html_bytes):
    """Index rows of the average annual return table, the share classes in document order,
    and index rows of the line graph (oef:AcctVal: growth of a fixed investment at each
    plotted date). Fund rows are never kept in either table."""
    root = etree.fromstring(html_bytes, etree.XMLParser(recover=True, huge_tree=True))
    ctx = {}
    for c in root.iter(XBRLI + "context"):
        dims = {m.get("dimension"): m.text for m in c.iter(XDI + "explicitMember")}
        st, en, inst = (c.find(f".//{XBRLI}{k}") for k in ("startDate", "endDate", "instant"))
        ctx[c.get("id")] = (dims, st.text if st is not None else None, (en if en is not None else inst).text)
    rows, lines, current, classes = [], [], None, []
    for el in root.iter(IX + "nonFraction", IX + "nonNumeric"):
        dims, st, en = ctx.get(el.get("contextRef"), ({}, None, None))
        if "oef:ClassAxis" in dims:
            m = CLASS_RE.search(dims["oef:ClassAxis"] or "")
            current = m.group(0) if m else dims["oef:ClassAxis"]
            if current not in classes:
                classes.append(current)
            continue   # fund facts: never kept
        if el.get("name") not in ("oef:AvgAnnlRtrPct", "oef:AcctVal") or len(dims) != 1:
            continue
        (axis, member), = dims.items()
        if axis not in INDEX_AXES:
            continue
        row = {"class": current, "axis": INDEX_AXES[axis], "member": member, "name": row_name(el), "start": st, "end": en}
        if is_fund_row(row):
            continue   # a fund's own figure under an index axis: never kept
        row["value"] = number(el)
        (rows if el.get("name") == "oef:AvgAnnlRtrPct" else lines).append(row)
    return rows, classes, lines


def extras(s):
    """For each cached annual report: add its line-graph index rows, and for each target series
    the newest semiannual report (N-CSRS) filed between the compliance date and that annual
    report whose header lists the series, with a flag for index rows covering the series'
    classes (prior_semiannual_by_series, 2026-12-10). Counts and index data only.

    The 2026-12-09 run wrote only `prior_semiannual`: the registrant's single latest N-CSRS,
    from the submissions 'recent' block only (lower bounds). The per-series field was
    fetched on 2026-12-26 (owner-approved run); to retry failed URLs, drop the field from the
    affected cache files and rerun."""
    files = sorted((CACHE / "ix").glob("*.json"))
    for k, f in enumerate(files):
        j = json.loads(f.read_text())
        if "line_rows" in j and "prior_semiannual" in j and "prior_semiannual_by_series" in j:
            continue
        if "line_rows" not in j:
            raw = get(s, f"https://www.sec.gov/Archives/edgar/data/{j['cik']}/{j['acc'].replace('-', '')}/{j['doc']}",
                      binary=True)
            j["line_rows"] = parse_ixbrl_full(raw)[2] if raw else None
        sub = json.loads((CACHE / "sub" / f"{j['cik']}.json").read_text())["filings"]["recent"]
        semi = [i for i, form in enumerate(sub["form"]) if form == "N-CSRS" and "2024-07-25" <= sub["filingDate"][i] < j["filed"]]
        prior = None
        if semi:
            i = semi[0]   # newest first: the latest one before the annual report
            sf = {"acc": sub["accessionNumber"][i], "filed": sub["filingDate"][i], "doc": sub["primaryDocument"][i],
                  "cik": j["cik"]}
            ser = header(s, sf)
            overlap = {sid: cl for sid, cl in ser.items() if sid in j["target_series"]}
            flagged = []
            if overlap:
                raw = get(s, f"https://www.sec.gov/Archives/edgar/data/{j['cik']}/{sf['acc'].replace('-', '')}/{sf['doc']}",
                          binary=True)
                srows = parse_ixbrl(raw)[0] if raw else []
                have = {r["class"] for r in srows}
                flagged = sorted(sid for sid, cl in overlap.items() if have & set(cl))
            prior = {"acc": sf["acc"], "filed": sf["filed"], "series_overlap": sorted(overlap),
                     "series_with_index_rows": flagged}
        j["prior_semiannual"] = prior

        def class_rows(sf):
            raw = get(s, f"https://www.sec.gov/Archives/edgar/data/{sf['cik']}/{sf['acc'].replace('-', '')}/{sf['doc']}",
                      binary=True)
            return {r["class"] for r in (parse_ixbrl(raw)[0] if raw else [])}

        cands = semiannual_before(submission_blocks(s, j["cik"]), j["cik"], j["filed"])
        j["prior_semiannual_by_series"] = prior_semiannual_by_series(
            j["target_series"], cands, lambda sf: header(s, sf), class_rows)
        f.write_text(json.dumps(j))
        if k % 100 == 0:
            print(f"extras {k}/{len(files)}", flush=True)
    (CACHE / "failed.json").write_text(json.dumps(FAILED, indent=1))
    print(f"extras done; {len(FAILED)} URLs failed", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--nport-cache", default=str(ROOT / "nport_cache"))
    ap.add_argument("--limit", type=int, default=0, help="only the first N registrants (testing)")
    ap.add_argument("--purge", action="store_true", help="drop fund rows from cached files (no network)")
    ap.add_argument("--extras", action="store_true", help="add line-graph index rows and prior semiannual flags")
    ap.add_argument("--etf", action="store_true", help="ETF-named series instead (F4): targets_etf.csv, ix_etf/")
    a = ap.parse_args()
    if a.extras:
        extras(session())
        return
    if a.purge:
        n = 0
        for f in sorted((CACHE / "ix").glob("*.json")):
            j = json.loads(f.read_text())
            keep = [r for r in j["index_rows"] if not is_fund_row(r)]
            if len(keep) != len(j["index_rows"]):
                n += len(j["index_rows"]) - len(keep)
                j["index_rows"] = keep
                f.write_text(json.dumps(j))
        print(f"purged {n} fund rows from the cache")
        return
    s = session()
    t = targets(Path(a.nport_cache), etf=a.etf)
    CACHE.mkdir(parents=True, exist_ok=True)   # a fresh clone has no tsr_cache/ yet
    t.to_csv(CACHE / ("targets_etf.csv" if a.etf else "targets.csv"), index=False)
    ixdir = CACHE / ("ix_etf" if a.etf else "ix")
    want = t.groupby("cik").apply(lambda g: dict(zip(g.SERIES_ID, g.target_end))).to_dict()
    ciks = sorted(want)[: a.limit or None]
    print(f"{len(t)} target series, {len(want)} registrants", flush=True)
    n_fil = n_kept = 0
    for k, cik in enumerate(ciks):
        ends = set(want[cik].values())
        for f in ncsr_filings(s, cik):
            if f["report"] not in ends:
                continue
            n_fil += 1
            out = ixdir / f"{f['acc']}.json"
            if out.exists():
                n_kept += 1
                continue
            ser = header(s, f)
            hit = {sid: cl for sid, cl in ser.items() if want[cik].get(sid) == f["report"]}
            if not hit:
                continue
            raw = get(s, f"https://www.sec.gov/Archives/edgar/data/{cik}/{f['acc'].replace('-', '')}/{f['doc']}",
                      binary=True)
            rows, classes = parse_ixbrl(raw) if raw else ([], [])
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(json.dumps({**f, "series": ser, "target_series": sorted(hit), "classes_in_doc": classes,
                                       "index_rows": rows}))
            n_kept += 1
        if k % 50 == 0:
            print(f"{k}/{len(ciks)} registrants, {n_fil} matching N-CSR, {n_kept} parsed", flush=True)
    print(f"done: {n_fil} matching N-CSR filings, {n_kept} parsed", flush=True)
    (CACHE / "failed.json").write_text(json.dumps(FAILED, indent=1))
    print(f"{len(FAILED)} URLs failed after retries (tsr_cache/failed.json); rerun to retry them", flush=True)


if __name__ == "__main__":
    main()
