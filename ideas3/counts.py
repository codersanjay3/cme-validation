"""
counts.py: outcome-free counts behind docs/novelty-audit/ideas-round3-2026-12-08.md.

Counts and names only. No fund flow, return, turnover, price or net-asset field is
read. No network access. Deterministic (no randomness; every tie is broken by a
stated sort).

Inputs (read-only, gitignored caches):
  --nport-cache  folder with the SEC Form N-PORT Data Set zips (*_nport.zip) and the
                 team's equity series list equity_series_2023q1.csv
                 (written by stage2/nport_coverage.py from the 2023Q1 zip: a series is
                 equity if at least 80% of its reported value is common stock, ASSET_CAT
                 EC in shares, and it holds at least 20 such stocks).
  --sec13f-cache folder with the SEC Form 13F Data Set zips (*form13f.zip).
Only these tables are read: N-PORT SUBMISSION, REGISTRANT, FUND_REPORTED_INFO (series
id and name only); 13F SUBMISSION, COVERPAGE, OTHERMANAGER, OTHERMANAGER2. Holdings
tables are never opened.

Idea 1 (tailored shareholder reports, FYE cohorts)
  Universe: series on the 2023Q1 equity list with at least one N-PORT filing
  (NPORT-P or NPORT-P/A) whose FILING_DATE is in calendar 2024.
  FYE: SUBMISSION.REPORT_ENDING_PERIOD, which is Form N-PORT Item A.3.a "Date of
  fiscal year-end" (data-set readme). It is the only fiscal-year-end field in the
  data sets; REPORT_DATE (Item A.3.b) is the period the report covers and is not used.
  A series' FYE month is the most common REPORT_ENDING_PERIOD month across its 2024
  filings; a tie goes to the month on its latest 2024 filing (FILING_DATE, then
  accession number).
  ETF-named: the series name on its latest 2024 filing contains the word "ETF"
  (regex \\bETF\\b, any case).
  Gate 1 check: non-December FYE months with at least 150 non-ETF-named series. A
  rough "active" variant also drops names containing the word INDEX; it is a name
  screen only, not a verified index-fund flag.

Idea 3 (wealth-manager consolidation, 13F holdings-to-notice switches)
  Filer CIK = SUBMISSION.CIK with leading zeros removed.
  Per (CIK, report quarter) the filing type is taken from the latest ORIGINAL filing
  (13F-HR or 13F-NT; amendments repeat the type and are skipped), by FILING_DATE then
  accession. HR covers holdings and combination reports; NT is a notice.
  A switch is a quarter whose type is NT while the same CIK's previous filed quarter
  is HR. Year = calendar year of the notice's report quarter; 2013 to 2026 counted.
  OTHERMANAGER2 link: some other CIK's 13F-HR or 13F-HR/A for the same quarter or the
  next one lists the switcher in OTHERMANAGER2 ("other included managers"), matched on
  CIK (leading zeros removed) or on the switcher's 13F file number (028-...) taken
  from any of its own cover pages. A looser variant also accepts an exact normalized
  name match. Also reported: notices that themselves list a manager reporting for the
  filer (OTHERMANAGER table).

Idea 2 (mutual fund to ETF conversions, candidate list; needs manual verification)
  Series name per N-PORT report; a name is ETF-named by the same \\bETF\\b rule.
  Candidate pair (old, new):
    old: never ETF-named, last report at least 5 months before the last report month
         in the data (so it stopped filing);
    new: ETF-named on its first report, first report at least 3 months after the first
         report month in the data (so it is new, not just entering the data set);
    new's first report date is between 92 days before and 183 days after old's last
    report date;
    normalized names (upper case, punctuation removed, words ETF FUND FUNDS THE INC
    TRUST PORTFOLIO SHARES CLASS SERIES LLC CORP removed) have a difflib similarity of
    at least 0.90 (old's last name vs new's first name).
  Same registrant is not required (most conversions move into a separate ETF trust);
  it is reported per pair. Same-series renames that add "ETF" are counted separately;
  most are funds that were already ETFs (for example the Select Sector SPDRs).

Output: results/ideas3_counts.json
Usage (repo root): .venv/bin/python -I ideas3/counts.py --nport-cache PATH --sec13f-cache PATH
"""
import argparse, csv, difflib, json, re, zipfile
from collections import defaultdict
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
YEARS = range(2013, 2027)
ETF_RE = r"\bETF\b"
STOP_RE = r"\b(ETF|FUND|FUNDS|THE|INC|TRUST|PORTFOLIO|SHARES|CLASS|SERIES|LLC|CORP)\b"
SIM_MIN, WIN_BEFORE_D, WIN_AFTER_D = 0.90, 92, 183

DOC = {  # values reported in docs/novelty-audit/ideas-round3-2026-12-08.md
    "idea1_equity_list": 6294, "idea1_filed_2024": 5984, "idea1_non_etf": 4617, "idea1_etf": 1367,
    "idea1_non_etf_by_month": {1: 71, 2: 115, 3: 315, 4: 130, 5: 211, 6: 264,
                               7: 169, 8: 273, 9: 469, 10: 829, 11: 131, 12: 1640},
    "idea3_filer_ciks": 16557, "idea3_switches": 516,
    "idea2_candidates": 81,
    "idea2_by_year": {2020: 2, 2021: 4, 2022: 11, 2023: 17, 2024: 11, 2025: 18, 2026: 18},
}


def read_table(zf, stem, cols):
    """One tab-separated table from a data-set zip, only the given columns, all strings."""
    names = {Path(n).name.upper(): n for n in zf.namelist()}
    key = stem.upper() + ".TSV"
    if key not in names:
        raise KeyError(f"{stem}.tsv not in {zf.filename}")
    with zf.open(names[key]) as fh:
        df = pd.read_csv(fh, sep="\t", dtype=str, keep_default_na=False, quoting=csv.QUOTE_NONE,
                         usecols=lambda c: c.strip().upper() in cols, encoding_errors="replace")
    df.columns = [c.strip().upper() for c in df.columns]
    missing = [c for c in cols if c not in df.columns]
    if missing:
        raise KeyError(f"{stem} in {zf.filename} lacks {missing}")
    return df[cols]


def ddate(s):
    return pd.to_datetime(s, format="%d-%b-%Y", errors="coerce")


def inputs(paths):
    return [{"file": p.name, "bytes": p.stat().st_size} for p in paths]


# ---------------------------------------------------------------- N-PORT

def load_nport(cache):
    zips = sorted(cache.glob("*_nport.zip"))
    if not zips:
        raise SystemExit(f"no *_nport.zip in {cache}")
    parts = []
    for p in zips:
        with zipfile.ZipFile(p) as zf:
            sub = read_table(zf, "SUBMISSION", ["ACCESSION_NUMBER", "FILING_DATE", "SUB_TYPE",
                                                "REPORT_ENDING_PERIOD", "REPORT_DATE"])
            reg = read_table(zf, "REGISTRANT", ["ACCESSION_NUMBER", "CIK", "REGISTRANT_NAME"])
            fri = read_table(zf, "FUND_REPORTED_INFO", ["ACCESSION_NUMBER", "SERIES_ID", "SERIES_NAME"])
        parts.append(sub.merge(reg, on="ACCESSION_NUMBER", how="left").merge(fri, on="ACCESSION_NUMBER", how="left"))
    r = pd.concat(parts, ignore_index=True).drop_duplicates("ACCESSION_NUMBER")
    r["filing_date"] = ddate(r.FILING_DATE)
    r["fye"] = ddate(r.REPORT_ENDING_PERIOD)
    r["report_date"] = ddate(r.REPORT_DATE)
    r["etf_named"] = r.SERIES_NAME.str.contains(ETF_RE, case=False, regex=True, na=False)
    return r, zips


def idea1(r, eq_path):
    eq = pd.read_csv(eq_path, dtype=str, keep_default_na=False)
    eq_ids = set(eq.SERIES_ID)
    x = r[(r.filing_date.dt.year == 2024) & r.SERIES_ID.isin(eq_ids)].dropna(subset=["fye"])
    x = x.sort_values(["SERIES_ID", "filing_date", "ACCESSION_NUMBER"]).assign(m=lambda d: d.fye.dt.month)
    g = x.groupby("SERIES_ID")
    latest = g.tail(1).set_index("SERIES_ID")

    def fye_month(s):   # mode; tie -> month on the latest filing
        vc = s.value_counts()
        top = vc[vc == vc.max()].index
        return int(s.iloc[-1]) if len(top) > 1 and s.iloc[-1] in top else int(top.min())

    fye = g.m.agg(fye_month)
    n_months = g.m.nunique()
    name = latest.SERIES_NAME.reindex(fye.index)
    etf = name.str.contains(ETF_RE, case=False, regex=True, na=False)
    index_named = name.str.contains(r"\bINDEX\b", case=False, regex=True, na=False)
    by = lambda mask: {int(k): int(v) for k, v in fye[mask].value_counts().sort_index().items()}
    non_etf, etf_m, rough_active = by(~etf), by(etf), by(~etf & ~index_named)
    for d in (non_etf, etf_m, rough_active):
        for k in range(1, 13):
            d.setdefault(k, 0)
    non_etf, etf_m, rough_active = (dict(sorted(d.items())) for d in (non_etf, etf_m, rough_active))
    gate = lambda d: sorted(k for k, v in d.items() if k != 12 and v >= 150)
    diff = {k: non_etf[k] - DOC["idea1_non_etf_by_month"][k] for k in range(1, 13)
            if non_etf[k] != DOC["idea1_non_etf_by_month"][k]}
    return {
        "rules": {
            "universe": "series on equity_series_2023q1.csv with an N-PORT filing (NPORT-P or NPORT-P/A) filed in calendar 2024",
            "fye_field": "SUBMISSION.REPORT_ENDING_PERIOD (Form N-PORT Item A.3.a, date of fiscal year-end); REPORT_DATE not used",
            "fye_month": "most common REPORT_ENDING_PERIOD month across the series' 2024 filings; tie goes to its latest 2024 filing",
            "etf_named": "series name on the latest 2024 filing matches \\bETF\\b, any case",
            "equity_list_rule": "stage2/nport_coverage.py on 2023q1_nport.zip: >= 80% of reported value in common stock (EC, NS) and >= 20 such stocks",
        },
        "equity_series_on_2023q1_list": len(eq_ids),
        "filed_in_2024": int(len(fye)),
        "not_filed_in_2024": len(eq_ids) - int(len(fye)),
        "series_with_more_than_one_fye_month_in_2024": int((n_months > 1).sum()),
        "non_etf_named": int((~etf).sum()),
        "etf_named": int(etf.sum()),
        "non_etf_by_fye_month": non_etf,
        "etf_by_fye_month": etf_m,
        "december_share_of_non_etf": round(non_etf[12] / max(1, int((~etf).sum())), 4),
        "gate1": {
            "rule": "non-December FYE months with >= 150 non-ETF-named equity series (doc gate needs >= 6, on active series)",
            "months_passing": gate(non_etf), "n_months_passing": len(gate(non_etf)),
            "rough_active_variant": {
                "rule": "also drop names containing the word INDEX (name screen only, not a verified index flag)",
                "series": int((~etf & ~index_named).sum()),
                "by_fye_month": rough_active,
                "months_passing": gate(rough_active), "n_months_passing": len(gate(rough_active)),
            },
        },
        "vs_doc": {
            "doc": {k: DOC[k] for k in ("idea1_equity_list", "idea1_filed_2024", "idea1_non_etf", "idea1_etf")},
            "doc_non_etf_by_month": DOC["idea1_non_etf_by_month"],
            "totals_match": (len(eq_ids), int(len(fye)), int((~etf).sum()), int(etf.sum()))
                            == (DOC["idea1_equity_list"], DOC["idea1_filed_2024"], DOC["idea1_non_etf"], DOC["idea1_etf"]),
            "month_differences_here_minus_doc": diff,
        },
    }


def norm_name(x):
    x = re.sub(STOP_RE, " ", str(x).upper())
    return " ".join(re.sub(r"[^A-Z0-9 ]", " ", x).split())


def idea2(r, eq_path):
    eq_ids = set(pd.read_csv(eq_path, dtype=str, keep_default_na=False).SERIES_ID)
    x = r[r.SERIES_ID.str.fullmatch(r"S\d{9}", na=False)].dropna(subset=["report_date"])
    x = x.sort_values(["SERIES_ID", "report_date", "filing_date", "ACCESSION_NUMBER"])
    g = x.groupby("SERIES_ID")
    s = pd.DataFrame({"first_rd": g.report_date.min(), "last_rd": g.report_date.max(),
                      "first_name": g.SERIES_NAME.first(), "last_name": g.SERIES_NAME.last(),
                      "first_cik": g.CIK.first(), "last_cik": g.CIK.last(),
                      "first_reg": g.REGISTRANT_NAME.first(), "last_reg": g.REGISTRANT_NAME.last(),
                      "any_etf": g.etf_named.any(), "first_etf": g.etf_named.first(), "last_etf": g.etf_named.last()})
    lo, hi = x.report_date.min(), x.report_date.max()
    rename = s[~s.first_etf & s.last_etf]
    gained = x[x.SERIES_ID.isin(rename.index) & x.etf_named].groupby("SERIES_ID").report_date.min()

    old = s[~s.any_etf & (s.last_rd < hi - pd.DateOffset(months=5))].copy()
    new = s[s.first_etf & (s.first_rd > lo + pd.DateOffset(months=3))].copy()
    old["nn"], new["nn"] = old.last_name.map(norm_name), new.first_name.map(norm_name)
    index = defaultdict(set)   # first two normalized words -> old series (speeds the scan)
    for sid, nn in old.nn.items():
        for w in nn.split()[:2]:
            index[w].add(sid)
    rows = []
    for nid, n in new.sort_index().iterrows():
        cands = sorted(set().union(*[index.get(w, set()) for w in n.nn.split()[:2]]) if n.nn else set())
        for oid in cands:
            o = old.loc[oid]
            gap = (n.first_rd - o.last_rd).days
            if not (-WIN_BEFORE_D <= gap <= WIN_AFTER_D):
                continue
            sim = difflib.SequenceMatcher(None, o.nn, n.nn).ratio()
            if sim < SIM_MIN:
                continue
            rows.append({"old_series_id": oid, "old_name": o.last_name, "old_registrant_cik": o.last_cik.lstrip("0"),
                         "old_registrant": o.last_reg, "old_last_report": str(o.last_rd.date()),
                         "new_series_id": nid, "new_name": n.first_name, "new_registrant_cik": n.first_cik.lstrip("0"),
                         "new_registrant": n.first_reg, "new_first_report": str(n.first_rd.date()),
                         "name_similarity": round(sim, 3), "exact_normalized_name": o.nn == n.nn,
                         "same_registrant_cik": o.last_cik == n.first_cik,
                         "old_on_2023q1_equity_list": oid in eq_ids})
    pairs = sorted(rows, key=lambda d: (d["new_first_report"], d["new_series_id"], d["old_series_id"]))
    yr = lambda ps: {int(k): int(v) for k, v in pd.Series([p["new_first_report"][:4] for p in ps], dtype="int64")
                     .value_counts().sort_index().items()} if ps else {}
    exact = [p for p in pairs if p["exact_normalized_name"]]
    return {
        "label": "CANDIDATE LIST, NOT VERIFIED: name matches only; each pair needs checking against the reorganization filing",
        "rules": {
            "etf_named": "series name matches \\bETF\\b, any case",
            "old": "never ETF-named; last report at least 5 months before the last report month in the data",
            "new": "ETF-named on its first report; first report at least 3 months after the first report month in the data",
            "timing": f"new first report between {WIN_BEFORE_D} days before and {WIN_AFTER_D} days after old last report",
            "names": f"normalized-name difflib similarity >= {SIM_MIN} (stop words: {STOP_RE})",
            "registrant": "not required to match; reported per pair",
            "year": "calendar year of the new ETF series' first report",
            "not_read": "net assets and all flow, return and price fields (counts and names only)",
        },
        "data_report_months": [str(lo.date()), str(hi.date())],
        "candidate_pairs": len(pairs),
        "distinct_new_etf_series": len({p["new_series_id"] for p in pairs}),
        "distinct_old_series": len({p["old_series_id"] for p in pairs}),
        "pairs_same_registrant_cik": sum(p["same_registrant_cik"] for p in pairs),
        "pairs_old_on_2023q1_equity_list": sum(p["old_on_2023q1_equity_list"] for p in pairs),
        "pairs_by_year": yr(pairs),
        "exact_normalized_name_pairs": len(exact),
        "exact_normalized_name_pairs_by_year": yr(exact),
        "pairs": pairs,
        "same_series_renamed_to_etf": {
            "note": "same SERIES_ID, first name not ETF-named, last name ETF-named; mostly funds that were already ETFs (renames), not conversions",
            "count": int(len(rename)),
            "by_year_first_etf_name": {int(k): int(v) for k, v in gained.dt.year.value_counts().sort_index().items()},
            "series": [{"series_id": i, "first_name": rename.first_name[i], "last_name": rename.last_name[i],
                        "first_etf_named_report": str(gained[i].date())} for i in rename.index],
        },
        "vs_doc": {"doc_candidates": DOC["idea2_candidates"], "doc_by_year": DOC["idea2_by_year"]},
    }


# ---------------------------------------------------------------- 13F

def norm_fileno(s):
    return s.str.upper().str.replace(r"\s", "", regex=True)


def norm_mgr(s):
    s = s.str.upper().str.replace(r"/[A-Z]{2,3}/?\s*$", "", regex=True)
    return s.str.replace(r"[^A-Z0-9 ]", " ", regex=True).str.split().str.join(" ")


def idea3(cache):
    zips = sorted(cache.glob("*form13f.zip"))
    if not zips:
        raise SystemExit(f"no *form13f.zip in {cache}")
    S, CV, O1, O2 = [], [], [], []
    for p in zips:
        with zipfile.ZipFile(p) as zf:
            S.append(read_table(zf, "SUBMISSION", ["ACCESSION_NUMBER", "FILING_DATE", "SUBMISSIONTYPE", "CIK", "PERIODOFREPORT"]))
            CV.append(read_table(zf, "COVERPAGE", ["ACCESSION_NUMBER", "REPORTTYPE", "FORM13FFILENUMBER", "FILINGMANAGER_NAME"]))
            O1.append(read_table(zf, "OTHERMANAGER", ["ACCESSION_NUMBER", "CIK", "FORM13FFILENUMBER", "NAME"]))
            O2.append(read_table(zf, "OTHERMANAGER2", ["ACCESSION_NUMBER", "CIK", "FORM13FFILENUMBER", "NAME"]))
    sub = pd.concat(S, ignore_index=True).drop_duplicates("ACCESSION_NUMBER")
    cov = pd.concat(CV, ignore_index=True).drop_duplicates("ACCESSION_NUMBER")
    o1, o2 = pd.concat(O1, ignore_index=True), pd.concat(O2, ignore_index=True)
    f = sub.merge(cov, on="ACCESSION_NUMBER", how="left")
    f["cik"] = f.CIK.str.strip().str.lstrip("0")
    f["filing_date"], f["period_end"] = ddate(f.FILING_DATE), ddate(f.PERIODOFREPORT)
    f = f.dropna(subset=["filing_date", "period_end"])
    f["q"] = f.period_end.dt.to_period("Q")
    f["stype"] = f.SUBMISSIONTYPE.str.strip().str.upper()
    f["is_nt"] = f.stype.str.startswith("13F-NT")

    raw_ciks, ciks = int(sub.CIK.nunique()), int(f.cik.nunique())
    orig = f[~f.stype.str.endswith("/A")].sort_values(["cik", "q", "filing_date", "ACCESSION_NUMBER"])
    b = orig.groupby(["cik", "q"]).tail(1).sort_values(["cik", "q"]).copy()
    b["prev_nt"] = b.groupby("cik").is_nt.shift(1)
    b["prev_q"] = b.groupby("cik").q.shift(1)
    sw = b[b.is_nt & (b.prev_nt == False)].copy()   # noqa: E712 (NaN for a CIK's first quarter)
    sw["year"] = sw.q.dt.year
    sw = sw[sw.year.isin(list(YEARS))]
    sw["consecutive"] = [(a - p).n == 1 for a, p in zip(sw.q, sw.prev_q)]

    # who lists whom in OTHERMANAGER2, by quarter
    hr = f[f.stype.isin(["13F-HR", "13F-HR/A"])][["ACCESSION_NUMBER", "cik", "q"]]
    lst = o2.merge(hr, on="ACCESSION_NUMBER").rename(columns={"cik": "lister"})
    lst["m_cik"] = lst.CIK.str.strip().str.lstrip("0")
    lst["m_fn"] = norm_fileno(lst.FORM13FFILENUMBER)
    lst["m_name"] = norm_mgr(lst.NAME)
    own_fn = f.assign(fn=norm_fileno(f.FORM13FFILENUMBER.fillna("")))
    own_fn = own_fn[own_fn.fn.str.match(r"^\d{2,3}-\d+$")].groupby("cik").fn.agg(set)
    own_nm = f.assign(nm=norm_mgr(f.FILINGMANAGER_NAME.fillna(""))).groupby("cik").nm.agg(lambda v: set(v) - {""})
    by_cik = lst[lst.m_cik != ""].groupby(["m_cik", "q"]).lister.agg(set)
    by_fn = lst[lst.m_fn != ""].groupby(["m_fn", "q"]).lister.agg(set)
    by_nm = lst[lst.m_name != ""].groupby(["m_name", "q"]).lister.agg(set)

    def listed(c, q, use_name):
        out = set()
        for qq in (q, q + 1):
            out |= by_cik.get((c, qq), set())
            for fn in own_fn.get(c, set()):
                out |= by_fn.get((fn, qq), set())
            if use_name:
                for nm in own_nm.get(c, set()):
                    out |= by_nm.get((nm, qq), set())
        return out - {c}

    sw["linked"] = [bool(listed(c, q, False)) for c, q in zip(sw.cik, sw.q)]
    sw["linked_or_name"] = [bool(listed(c, q, True)) for c, q in zip(sw.cik, sw.q)]
    names_rep = set(o1[(o1.CIK.str.strip() != "") | (o1.FORM13FFILENUMBER.str.strip() != "") | (o1.NAME.str.strip() != "")].ACCESSION_NUMBER)
    sw["notice_names_reporting_manager"] = sw.ACCESSION_NUMBER.isin(names_rep)

    per_year = {}
    for y in YEARS:
        e = sw[sw.year == y]
        per_year[y] = {"switch_events": int(len(e)), "switch_ciks": int(e.cik.nunique()),
                       "consecutive_quarter_events": int(e.consecutive.sum()),
                       "named_in_othermanager2_same_or_next_quarter": int(e.linked.sum()),
                       "named_incl_name_match": int(e.linked_or_name.sum()),
                       "notice_lists_reporting_manager": int(e.notice_names_reporting_manager.sum())}
    first = sw.sort_values(["cik", "q"]).groupby("cik").head(1)

    def variant(amend, order, comb):   # sensitivity of the switch count to the rule
        v = f if amend else f[~f.stype.str.endswith("/A")]
        if not comb:
            v = v[v.REPORTTYPE.str.upper().ne("13F COMBINATION REPORT")]
        if order == "quarter":
            v = v.sort_values(["cik", "q", "filing_date", "ACCESSION_NUMBER"]).groupby(["cik", "q"]).tail(1)
            v = v.sort_values(["cik", "q"])
        else:
            v = v.sort_values(["cik", "filing_date", "ACCESSION_NUMBER"])
        prev = v.groupby("cik").is_nt.shift(1)
        e = v[v.is_nt & (prev == False) & v.q.dt.year.isin(list(YEARS))]   # noqa: E712
        return {"amendments_included": amend, "sequence": order, "combination_reports_kept": comb,
                "switch_events": int(len(e)), "switch_ciks": int(e.cik.nunique())}

    variants = [variant(a, o, c) for a in (False, True) for o in ("quarter", "filing") for c in (True, False)]
    return {
        "rules": {
            "cik": "SUBMISSION.CIK with leading zeros removed",
            "type_per_quarter": "latest original filing (13F-HR or 13F-NT, amendments skipped) per (CIK, report quarter)",
            "switch": "quarter typed NT whose previous filed quarter (same CIK) is typed HR; year = report-quarter year",
            "othermanager2_link": "another CIK's 13F-HR or 13F-HR/A for the same or next quarter lists the switcher in OTHERMANAGER2, by CIK or by the switcher's own 13F file number",
            "name_variant": "also accepts an exact normalized manager-name match",
        },
        "zips": len(zips),
        "submissions": int(len(sub)),
        "submission_types": {k: int(v) for k, v in sub.SUBMISSIONTYPE.value_counts().sort_index().items()},
        "filer_ciks": ciks,
        "filer_ciks_raw_strings": raw_ciks,
        "switch_events": int(len(sw)),
        "switch_ciks": int(sw.cik.nunique()),
        "switch_events_consecutive_quarter": int(sw.consecutive.sum()),
        "named_in_othermanager2_same_or_next_quarter": int(sw.linked.sum()),
        "named_incl_name_match": int(sw.linked_or_name.sum()),
        "notice_lists_reporting_manager": int(sw.notice_names_reporting_manager.sum()),
        "first_switch_per_cik_by_year": {int(k): int(v) for k, v in first.year.value_counts().sort_index().items()},
        "per_year": per_year,
        "switch_rule_variants": variants,
        "coverage_note": "no 2013Q1 13F zip in the cache; 2026 covers filings made through August 2026",
        "vs_doc": {"doc_filer_ciks": DOC["idea3_filer_ciks"], "doc_switches": DOC["idea3_switches"]},
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--nport-cache", default=str(ROOT / "nport_cache"))
    ap.add_argument("--sec13f-cache", default=str(ROOT / "sec13f_cache"))
    ap.add_argument("--equity-list", default=None, help="default: <nport-cache>/equity_series_2023q1.csv")
    ap.add_argument("--out", default=str(ROOT / "results" / "ideas3_counts.json"))
    a = ap.parse_args()
    ncache, fcache = Path(a.nport_cache), Path(a.sec13f_cache)
    eq_path = Path(a.equity_list) if a.equity_list else ncache / "equity_series_2023q1.csv"
    r, nzips = load_nport(ncache)
    out = {
        "script": "ideas3/counts.py",
        "source_doc": "docs/novelty-audit/ideas-round3-2026-12-08.md",
        "inputs": {"nport_zips": inputs(nzips), "equity_list": inputs([eq_path])[0],
                   "sec13f_zips": inputs(sorted(fcache.glob("*form13f.zip")))},
        "idea1_fye_cohorts": idea1(r, eq_path),
        "idea3_13f_notice_switches": idea3(fcache),
        "idea2_conversion_candidates": idea2(r, eq_path),
    }
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    i1, i3, i2 = out["idea1_fye_cohorts"], out["idea3_13f_notice_switches"], out["idea2_conversion_candidates"]
    print(json.dumps({"idea1": {k: i1[k] for k in ("filed_in_2024", "non_etf_named", "etf_named", "non_etf_by_fye_month")}
                      | {"gate1_months": i1["gate1"]["n_months_passing"], "vs_doc": i1["vs_doc"]["month_differences_here_minus_doc"]},
                      "idea3": {k: i3[k] for k in ("filer_ciks", "filer_ciks_raw_strings", "switch_events", "switch_ciks",
                                                   "named_in_othermanager2_same_or_next_quarter")},
                      "idea2": {k: i2[k] for k in ("candidate_pairs", "distinct_new_etf_series", "pairs_by_year")}}, indent=1))


if __name__ == "__main__":
    main()
