"""
rule6_continuing_drops.py: how much does rule 6's whole-row drop bias turnover
for continuing positions? (audit finding on PR #27, older-prs #0)

Rule 6 (rebuild_13f/build_panel.py) drops a row when the side of a price error
is unknown ('drop') or when its CUSIP has two holders priced more than 100x
apart ('two_holder'). Turnover uses shares x one common price, so a wrong value
never moves it; but if the share count of a dropped row was right and the filer
holds the same position at t-1 and t+1, the drop creates a fake full sale at t
and a fake rebuy at t+1.

This script measures that:
1. For every period t, classify the rules 1-4 rows exactly as clean_pass() does
   (neighbours t-1 and t+1 as built, not as cleaned).
2. Among rows with action 'drop' or 'two_holder', count "continuing" rows: the
   same filer holds the same CUSIP in the cleaned panel at t-1 and at t+1, and
   the row's shares are within 3x (SIDE_TOL) of both.
3. Counterfactual: put those rows back into the cleaned panel (value = shares x
   the CUSIP reference price, else shares x the filer's own t-1 implied price),
   recompute turnover with build_panel.turnover_panel() for every period pair
   that touches them, and compare tau_split with panel_13f/tau.parquet.

Inputs: panel_13f/pre_cme-23d/positions (rules 1-4) and panel_13f/positions,
panel_13f/tau.parquet (rebuilt with rule 6). Read only; the panel is not changed.
Run from the repo root: python scoping/rule6_continuing_drops.py
Output: results/scoping_rule6_continuing_drops.json. Deterministic.
"""
import json, sys
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "rebuild_13f"))
import build_panel as bp

RAW = ROOT / "panel_13f" / "pre_cme-23d" / "positions"
NEW = ROOT / "panel_13f" / "positions"
TAU = ROOT / "panel_13f" / "tau.parquet"
OUT = ROOT / "results" / "scoping_rule6_continuing_drops.json"


def periods_in(d):
    return sorted((f.stem for f in Path(d).glob("*.parquet")), key=bp.qnum)


def main():
    periods = periods_in(RAW)
    raw, new = {}, {}
    get_raw = lambda q: raw.setdefault(q, pd.read_parquet(RAW / f"{q}.parquet"))
    get_new = lambda q: new.setdefault(q, pd.read_parquet(NEW / f"{q}.parquet"))
    adj = lambda a, b: bp.qnum(b) - bp.qnum(a) == 1
    restore, by_action, check = {}, {}, {"drop": 0, "two_holder": 0}
    for i, q in enumerate(periods):
        prev = get_raw(periods[i - 1]) if i > 0 and adj(periods[i - 1], q) else None
        nxt = get_raw(periods[i + 1]) if i + 1 < len(periods) and adj(q, periods[i + 1]) else None
        c = bp.classify_rows(get_raw(q), prev, nxt)
        check["drop"] += int(c.action.eq("drop").sum())
        check["two_holder"] += int(c.action.eq("two_holder").sum())
        d = c[c.action.isin(["drop", "two_holder"])]
        if prev is None or nxt is None or d.empty:
            continue
        p_new, n_new = get_new(periods[i - 1]), get_new(periods[i + 1])
        m = d.merge(p_new[["cik", "cusip", "shares", "value_usd"]].rename(
                columns={"shares": "sh_prev", "value_usd": "v_prev"}), on=["cik", "cusip"], how="left")
        m = m.merge(n_new[["cik", "cusip", "shares"]].rename(columns={"shares": "sh_next"}),
                    on=["cik", "cusip"], how="left")
        in_t = m.cik.isin(set(get_new(q).cik))     # filer still has a cleaned report at t
        cont = in_t & m.sh_prev.notna() & m.sh_next.notna()
        with np.errstate(divide="ignore", invalid="ignore"):
            ok = (np.abs(np.log10(m.shares / m.sh_prev)) < bp.SIDE_TOL) & \
                 (np.abs(np.log10(m.shares / m.sh_next)) < bp.SIDE_TOL)
        for a in ("drop", "two_holder"):
            s = by_action.setdefault(a, {"rows_in_periods_with_both_neighbours": 0, "continuing": 0,
                                          "continuing_shares_within_3x_of_both": 0})
            s["rows_in_periods_with_both_neighbours"] += int((m.action == a).sum())
            s["continuing"] += int(((m.action == a) & cont).sum())
            s["continuing_shares_within_3x_of_both"] += int(((m.action == a) & cont & ok).sum())
        r = m[cont & ok].copy()
        price = r.ref.where(r.ref.notna(), r.v_prev / r.sh_prev)
        r["value_usd"] = r.shares * price
        restore[q] = r[["cik", "period", "cusip", "shares", "value_usd"]]
        for old in [k for k in raw if bp.qnum(k) < bp.qnum(q) - 1]:
            del raw[old]
        for old in [k for k in new if bp.qnum(k) < bp.qnum(q) - 1]:
            del new[old]
    # Counterfactual turnover for every pair (a, b) with restored rows in a or b.
    rows = pd.concat(restore.values(), ignore_index=True)
    pairs = sorted({(a, b) for a, b in zip(periods, periods[1:]) if adj(a, b) and (a in restore or b in restore)},
                   key=lambda x: bp.qnum(x[0]))
    new.clear()
    taus = []
    for a, b in pairs:
        pa = pd.concat([pd.read_parquet(NEW / f"{a}.parquet"), restore.get(a, rows.iloc[:0])], ignore_index=True)
        pb = pd.concat([pd.read_parquet(NEW / f"{b}.parquet"), restore.get(b, rows.iloc[:0])], ignore_index=True)
        t = bp.turnover_panel(pd.concat([pa, pb], ignore_index=True))
        t = t[t.period == b]
        hit = set(restore.get(a, rows.iloc[:0]).cik) | set(restore.get(b, rows.iloc[:0]).cik)
        taus.append(t[t.cik.isin(hit)])
    cf = pd.concat(taus, ignore_index=True)[["cik", "period", "turnover_split", "tau_split"]]
    base = pd.read_parquet(TAU)[["cik", "period", "turnover_split", "tau_split"]]
    j = cf.merge(base, on=["cik", "period"], suffixes=("_fix", "_built"), how="inner")
    with np.errstate(divide="ignore", invalid="ignore"):
        dl = np.log(j.tau_split_fix / j.tau_split_built)
    fin = np.isfinite(dl)
    out = {
        "check_vs_build_report": {"rows_drop": check["drop"], "rows_two_holder": check["two_holder"]},
        "by_action": by_action,
        "rows_restored_in_counterfactual": int(len(rows)),
        "filer_quarters_with_restored_rows": int(rows[["cik", "period"]].drop_duplicates().shape[0]),
        "restored_value_usd_at_reference_price": round(float(rows.value_usd.sum()), 0),
        "horizons_in_panel": int(len(base)),
        "horizons_touched": int(len(j)),
        "horizons_tau_split_changed": int((fin & (np.abs(dl) > 1e-9)).sum()),
        "horizons_tau_split_moved_more_than_1_5x": int((fin & (np.abs(dl) > np.log(1.5))).sum()),
        "median_abs_log_change_touched": round(float(np.median(np.abs(dl[fin]))), 4) if fin.any() else None,
        "mean_turnover_split_touched": {"built": round(float(j.turnover_split_built.mean()), 4),
                                        "fix": round(float(j.turnover_split_fix.mean()), 4)},
        "median_tau_split_panel": {"built": round(float(base.tau_split.median()), 1),
                                   "with_fix_on_touched_rows": round(float(
                                       base.set_index(["cik", "period"]).tau_split.where(
                                           lambda s: ~s.index.isin(pd.MultiIndex.from_frame(j[["cik", "period"]])))
                                       .dropna().pipe(lambda s: pd.concat([s, j.set_index(["cik", "period"]).tau_split_fix]))
                                       .median()), 1)},
    }
    OUT.write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
