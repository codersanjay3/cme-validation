"""
departures.py: the departure set for the control-pool rule (PREREGISTRATION.md section 3),
rebuilt from the find_events.py cache (stage2_cache/) with no network access and no fund
outcomes.

find_events.py searches two departure wordings ("no longer serve(s) as a portfolio
manager") but keeps the result only in memory. This rebuilds it from the cached EDGAR
full-text search pages and filing headers: one row per (series, departure filing).

The sole-vs-team split (section 9, item 7) is dropped. A sentence-level "will continue /
will remain" rule was coded and spot-checked on filing text only (no outcomes) on
2026-11-29: the "sole" group was full of co-managed funds ("(co-manager)", "will assume
sole portfolio management") and some "team" hits were the retiring manager staying on
("will continue ... through February 28, 2026"). The pre-registration says to drop the
split when no fixed rule can tell the groups apart.

Run from the repo root: python lameduck/departures.py
Output: results/lameduck_departures.csv (series_id, adsh, filed). Deterministic.
"""
import csv, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from find_events import CACHE, DEPART_Q  # noqa: E402


def departure_rows():
    rows = {}
    for q in DEPART_Q:
        key = "ld_" + re.sub(r"\W+", "_", q).strip("_")
        for f in sorted((CACHE / "efts").glob(f"{key}_*.json")):
            for h in json.loads(f.read_bytes())["hits"]["hits"]:
                rows.setdefault(h["_id"].split(":")[0], h["_source"]["file_date"])
    out, missing = [], 0
    for adsh, filed in sorted(rows.items()):
        p = CACHE / "hdr" / f"{adsh}.sgml"
        if not p.exists():
            missing += 1
            continue
        for sid in sorted(set(re.findall(r"<SERIES-ID>(S\d{9})", p.read_bytes().decode("latin-1")))):
            out.append({"series_id": sid, "adsh": adsh, "filed": filed})
    return out, len(rows), missing


def main():
    dep, n_fil, missing = departure_rows()
    with open(ROOT / "results" / "lameduck_departures.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["series_id", "adsh", "filed"])
        w.writeheader(); w.writerows(dep)
    print(json.dumps({"departure_filings": n_fil, "departure_headers_missing": missing,
                      "departure_series_rows": len(dep)}, indent=1))


if __name__ == "__main__":
    main()
