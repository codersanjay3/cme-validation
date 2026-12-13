"""
fetch_13f_2024q4.py: bead cme-4ul. Downloads the 13F-HR filings for report date 2024-12-31
that empirical_tdi.py never fetched, into edgar_cache/filings/ (gitignored), with the same
file names and the same index-page parsing as empirical_tdi.fetch_holdings_xml.

Why they were missing: empirical_tdi.py skips a filing when
    y < START_YEAR or (y == END_YEAR and q > END_QUARTER)
with END_YEAR 2024 and END_QUARTER 3. That drops 2024Q4 only and keeps 2025 onward, so every
filer has 2024Q3 and 2025Q1 but no 2024Q4. Without 2024Q4 there is no 2024Q4 or 2025Q1
turnover, which is why the horizon stores and the kappa series skip those two quarters.

Scope: the 150 filers already in edgar_cache/filings, original 13F-HR only (no 13F-HR/A),
as in empirical_tdi.get_filings_for_cik. Accessions come from the cached submissions files,
including the older paged ones, as empirical_tdi.get_filings_for_cik reads them.

Needs SEC_CONTACT_EMAIL in the environment (SEC fair-access User-Agent). Rate: one request
per 0.12 s, as in empirical_tdi.py. Already cached files are not fetched again.

  python -I scripts/fetch_13f_2024q4.py
Output: edgar_cache/filings/<CIK10>/<acc>_index.htm and <acc>_<xml name> (gitignored),
        results/fetch_13f_2024q4.csv (one row per filing: cik, accession, filed, xml, rows)
"""
import csv, glob, json, os, re, sys, time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "edgar_cache"
REPORT_DATE = "2024-12-31"
RATE = 0.12

email = os.environ.get("SEC_CONTACT_EMAIL")
if not email:
    sys.exit("set SEC_CONTACT_EMAIL")
HEADERS = {"User-Agent": "CME-Validation " + email, "Accept-Encoding": "gzip, deflate"}


def get(url, cache_key):
    p = CACHE / cache_key
    if p.exists():
        return p.read_text(encoding="utf-8", errors="replace"), False
    time.sleep(RATE)
    r = requests.get(url, headers=HEADERS, timeout=30)
    r.raise_for_status()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(r.text)
    return r.text, True


def xml_name(idx_html):
    """Same choice rule as empirical_tdi.fetch_holdings_xml."""
    name = None
    for line in idx_html.splitlines():
        low = line.lower()
        if "infotable" in low and ".xml" in low:
            m = re.search(r'href="([^"]+\.xml)"', line, re.IGNORECASE)
            if m:
                return m.group(1).split("/")[-1]
        if "primary_doc.xml" in low or ("13f" in low and ".xml" in low):
            m = re.search(r'href="([^"]+\.xml)"', line, re.IGNORECASE)
            if m:
                name = m.group(1).split("/")[-1]
    return name


filers = sorted(Path(d).name for d in glob.glob(str(CACHE / "filings" / "*")))
todo, seen = [], set()
for cik in filers:
    # the "recent" block of <CIK10>.json, then the older paged files CIK<CIK10>-submissions-NNN.json
    # (large filers' 2024Q4 filings had already dropped out of "recent" when the cache was made)
    files = [CACHE / "submissions" / f"{cik}.json"] + sorted((CACHE / "submissions").glob(f"CIK{cik}-submissions-*.json"))
    for f in files:
        if not f.exists():
            continue
        d = json.load(open(f))
        r = d["filings"]["recent"] if "filings" in d else d
        for a, rd, fd, form in zip(r["accessionNumber"], r["reportDate"], r["filingDate"], r["form"]):
            k = a.replace("-", "")
            if form == "13F-HR" and rd == REPORT_DATE and k not in seen:
                seen.add(k)
                todo.append((cik, k, fd))

print(f"{len(todo)} filings for {REPORT_DATE} across {len({c for c, _, _ in todo})} filers")
out, n_req = [], 0
for i, (cik, acc, fd) in enumerate(todo):
    dash = f"{acc[:10]}-{acc[10:12]}-{acc[12:]}"
    base = f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc}"
    try:
        idx, new = get(f"{base}/{dash}-index.htm", f"filings/{cik}/{acc}_index.htm")
        n_req += new
        name = xml_name(idx)
        if not name:
            out.append((cik, acc, fd, "", 0)); print(f"  {cik} {acc}: no xml in index"); continue
        xml, new = get(f"{base}/{name}", f"filings/{cik}/{acc}_{name}")
        n_req += new
        rows = len(re.findall(r"<(?:\w+:)?infoTable[\s>]", xml, re.IGNORECASE))
        out.append((cik, acc, fd, name, rows))
    except requests.RequestException as e:
        out.append((cik, acc, fd, "ERROR " + type(e).__name__, 0))
        print(f"  {cik} {acc}: {type(e).__name__}")
    if (i + 1) % 20 == 0:
        print(f"  {i + 1}/{len(todo)} done, {n_req} requests")

with open(ROOT / "results" / "fetch_13f_2024q4.csv", "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["cik", "accession", "filed", "xml", "info_table_rows"])
    w.writerows(out)
print(f"done: {n_req} requests; {sum(1 for o in out if o[4] > 0)} of {len(out)} filings with info-table rows")
