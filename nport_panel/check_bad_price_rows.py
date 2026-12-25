"""
check_bad_price_rows.py: bead cme-41y. Counts N-PORT holdings rows whose implied price
(value / shares) is more than 2x off the CUSIP's median for that report month (the same
tolerance absorption/scope.py uses to drop them), and the tau.parquet series-quarters whose
current or previous report contains one. For each touched pair it recomputes a simplified
share-based turnover (common price per CUSIP-month, no split rebase) with and without the
flagged rows, to show how much they move turnover. Counts only for the lame-duck event
series; the estimate is not rerun.

  python nport_panel/check_bad_price_rows.py
Output: results/nport_bad_price_rows.json
"""
import sys, json, glob
from pathlib import Path
import numpy as np, pandas as pd

ROOT = Path(__file__).resolve().parents[1]
args = sys.argv[1:] + [None] * 3
root = Path(args[0] or ROOT / "nport_panel_data")
events_csv = args[1] or ROOT / "results" / "lameduck_events.csv"
out = args[2] or ROOT / "results" / "nport_bad_price_rows.json"
hold = {}
flag_rows = tot_rows = 0
for f in sorted(glob.glob(str(root / "holdings" / "*.parquet"))):
    m = Path(f).stem
    h = pd.read_parquet(f)
    h = h[(h.shares > 0) & (h.value_usd > 0)]
    px = h.value_usd / h.shares
    med = px.groupby(h.cusip).transform("median")
    r = px / med
    bad = (r > 2) | (r < 0.5)
    h = h.assign(p=(h.value_usd / h.shares).groupby(h.cusip).transform("median"), bad=bad.values)
    tot_rows += len(h); flag_rows += int(bad.sum())
    hold[m] = h[["series_id", "report_date", "cusip", "shares", "p", "bad"]]
H = pd.concat(hold.values(), ignore_index=True)
H["report_date"] = pd.to_datetime(H.report_date)
touched_reports = set(map(tuple, H.loc[H.bad, ["series_id", "report_date"]].drop_duplicates().itertuples(index=False)))

t = pd.read_parquet(root / "tau.parquet")
t = t[t.prev_report_date.notna()]
key1 = list(zip(t.series_id, pd.to_datetime(t.report_date)))
key0 = list(zip(t.series_id, pd.to_datetime(t.prev_report_date)))
t["touched"] = [a in touched_reports or b in touched_reports for a, b in zip(key1, key0)]
tt = t[t.touched & t.tau.notna()]

def simple_turnover(h0, h1):
    m = h0.merge(h1, on="cusip", how="outer", suffixes=("0", "1"))
    m[["shares0", "shares1"]] = m[["shares0", "shares1"]].fillna(0.0)
    p = m.p1.fillna(m.p0)
    v0 = (m.shares0 * p).sum(); v1 = (m.shares1 * p).sum()
    if v0 + v1 <= 0: return np.nan
    return 0.5 * ((m.shares1 - m.shares0).abs() * p).sum() / (0.5 * (v0 + v1))

G = {k: g for k, g in H.groupby(["series_id", "report_date"])}
rows = []
for s, d1, d0 in zip(tt.series_id, pd.to_datetime(tt.report_date), pd.to_datetime(tt.prev_report_date)):
    a = G.get((s, d0)); b = G.get((s, d1))
    if a is None or b is None: continue
    keep = simple_turnover(a, b)
    drop = simple_turnover(a[~a.bad], b[~b.bad])
    rows.append((s, d1, keep, drop))
R = pd.DataFrame(rows, columns=["series_id", "report_date", "to_keep", "to_drop"])
R["ratio"] = R.to_keep / R.to_drop
ev = set(pd.read_csv(events_csv, dtype=str).series_id)
tv = t[t.tau.notna()]
res = {
    "holdings_rows": tot_rows, "bad_rows": flag_rows, "bad_share": flag_rows / tot_rows,
    "reports_touched": len(touched_reports),
    "tau_rows_with_tau": int(len(tv)), "tau_rows_touched": int(tv.touched.sum()),
    "tau_rows_touched_share": float(tv.touched.mean()),
    "series_touched": int(tv.series_id[tv.touched].nunique()), "series_total": int(tv.series_id.nunique()),
    "lameduck_event_series": len(ev),
    "lameduck_event_series_in_tau": int(tv.series_id.isin(ev).groupby(tv.series_id).first().sum()),
    "lameduck_event_series_touched": int(tv.series_id[tv.touched & tv.series_id.isin(ev)].nunique()),
    "lameduck_event_tau_rows_touched": int((tv.touched & tv.series_id.isin(ev)).sum()),
    "lameduck_event_tau_rows": int(tv.series_id.isin(ev).sum()),
    "turnover_ratio_keep_over_drop": {q: float(R.ratio.quantile(q)) for q in (0.5, 0.75, 0.9, 0.99)},
    "touched_pairs_turnover_moves_gt_10pct": int(((R.ratio - 1).abs() > 0.10).sum()),
    "touched_pairs_turnover_moves_gt_50pct": int(((R.ratio - 1).abs() > 0.50).sum()),
    "touched_pairs_recomputed": int(len(R)),
    "lameduck_event_pairs_moves_gt_10pct": int((((R.ratio - 1).abs() > 0.10) & R.series_id.isin(ev)).sum()),
    "lameduck_event_pairs_moves_gt_50pct": int((((R.ratio - 1).abs() > 0.50) & R.series_id.isin(ev)).sum()),
    "lameduck_event_series_moves_gt_10pct": int(R.series_id[((R.ratio - 1).abs() > 0.10) & R.series_id.isin(ev)].nunique()),
}
json.dump(res, open(out, "w"), indent=1, default=str)
open(out, "a").write("\n")
print(json.dumps(res, indent=1, default=str))
