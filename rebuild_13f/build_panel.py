"""
build_panel.py: full-universe, share-based, unit-consistent 13F panel.

Input: the SEC Form 13F Data Sets zips in sec13f_cache/ (see download.py).
Each zip has tab-separated SUBMISSION, COVERPAGE and INFOTABLE files keyed by
ACCESSION_NUMBER. Column names follow the SEC's data-set readme; the reader
matches them case-insensitively and fails loudly if a required one is missing.

Rules (each answers a problem found in the audit, docs/novelty-audit/):
1. Units. 13F market value is in thousands of dollars for filings made before
   2023-01-03 and in dollars from that date (SEC data-set readme). VALUE is put
   in dollars using the FILING date, so late amendments are handled too. Then a
   per-filing implied-price check rescales filings that kept the old unit (or
   switched early): see to_dollars().
2. Share counts only. Rows with SSHPRNAMTTYPE != "SH" (principal amounts) and
   option rows (PUTCALL set) are dropped.
3. Filing types. 13F-HR and 13F-HR/A only; 13F-NT notices carry no holdings.
4. Amendments. Per (CIK, period): the latest original-or-RESTATEMENT filing is
   the base; every NEW HOLDINGS amendment filed after it adds its rows.
5. Turnover is share-based. Every position in period t is valued at one common
   price per CUSIP for period t (median of VALUE/SHARES across all filers), so
   price moves cannot create turnover. Exited positions use the period-t price
   if any filer still holds the CUSIP, else the t-1 price.
       turnover = 0.5 * sum |N_t - N_{t-1}| * P / (0.5 * (sum N_t * P + sum N_{t-1} * P))
   tau = 63 / turnover, clipped to [5, 2000] trading days (as in the paper).
   A split-rebased variant rebases a position's earlier share count by k only if
   the share ratio is within 2% of k AND the CUSIP's common price ratio is within
   10% of 1/k (price-confirmed; the share-ratio-only rule used until 2026-11-21
   mistook half-sales and doublings for splits, bead cme-d0m).
6. Row-level implied-price check (bead cme-23d, added 2026-12-08), after rules
   1-4 and before turnover: see check_implied_price(). The per-filing unit check
   in to_dollars() only catches whole filings near 1000x; single rows (or whole
   filings) off by 10x to 10^7x in value OR in shares remained, e.g. CIK 1589176
   in 2018Q2-Q3 (values about 500,000x too large) and share counts that made one
   filer 99.8% of share-weighted value in 2017Q3.

Outputs (in panel_13f/, gitignored):
  filings.parquet    one row per accession: cik, period, filing_date, kind
  positions/<period>.parquet  cik, period, cusip, shares, value_usd (after rules 1-4 and 6)
  stage/<zip>.parquet         compact per-zip staging rows (can be deleted after a build)
  tau.parquet        cik, period, turnover, tau, turnover_split, tau_split,
                     n_positions, aum_usd
  build_report.json  row counts at every step, so each rule's effect is logged

Usage: python rebuild_13f/build_panel.py [--cache sec13f_cache] [--out panel_13f] [--tau-only]
Deterministic; no randomness.
"""
import argparse, io, json, zipfile
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
UNIT_CUTOFF = pd.Timestamp("2023-01-03")
FIRST_PERIOD = "2013Q1"   # earliest report period kept (data sets begin with 2013 filings)
TAU_LO, TAU_HI = 5.0, 2000.0
SPLITS = (2, 3, 4, 5, 6, 8, 10, 20)
ROW_TOL = 1.0              # log10: a row is flagged if its implied price is more than 10x off the reference
SIDE_TOL = np.log10(3)     # log10: "agrees with the filer's adjacent report" means within 3x
MIN_HOLDERS = 3            # cross-filer reference price needs at least this many holders
PLACEHOLDER_CUSIP = r"0+|9+"

def _read(zf, stem, cols):
    names = {Path(n).name.upper(): n for n in zf.namelist()}
    key = next((k for k in names if k.startswith(stem) and k.endswith((".TSV", ".TXT"))), None)
    if key is None:
        raise KeyError(f"{stem} file not found in {zf.filename}: {sorted(names)}")
    with zf.open(names[key]) as fh:
        header = fh.readline().decode("utf-8", errors="replace").rstrip("\r\n").split("\t")
    upper = {h.strip().upper(): h for h in header}
    missing = [c for c in cols if c not in upper]
    if missing:
        raise KeyError(f"{key} in {zf.filename} lacks columns {missing}; has {header}")
    with zf.open(names[key]) as fh:
        df = pd.read_csv(fh, sep="\t", dtype=str, keep_default_na=False, quoting=3,
                         on_bad_lines="warn", usecols=[upper[c] for c in cols], encoding_errors="replace")
    df.columns = [c.strip().upper() for c in df.columns]
    return df[cols]

def _date(s):
    d = pd.to_datetime(s, format="%d-%b-%Y", errors="coerce")
    bad = d.isna() & s.ne("")
    if bad.any():
        d[bad] = pd.to_datetime(s[bad], errors="coerce")
    return d

def _quarter(d):
    return d.dt.year.astype("Int64").astype(str) + "Q" + d.dt.quarter.astype("Int64").astype(str)

def load_zip(path, report):
    with zipfile.ZipFile(path) as zf:
        sub = _read(zf, "SUBMISSION", ["ACCESSION_NUMBER", "FILING_DATE", "SUBMISSIONTYPE", "CIK", "PERIODOFREPORT"])
        cov = _read(zf, "COVERPAGE", ["ACCESSION_NUMBER", "ISAMENDMENT", "AMENDMENTTYPE", "REPORTTYPE"])
        inf = _read(zf, "INFOTABLE", ["ACCESSION_NUMBER", "CUSIP", "VALUE", "SSHPRNAMT", "SSHPRNAMTTYPE", "PUTCALL"])
    r = report.setdefault(Path(path).name, {})
    r["submissions"], r["infotable_rows"] = len(sub), len(inf)
    f = sub.merge(cov, on="ACCESSION_NUMBER", how="left")
    f = f[f.SUBMISSIONTYPE.str.upper().isin(["13F-HR", "13F-HR/A"])]
    f = f[~f.REPORTTYPE.str.upper().str.contains("NOTICE", na=False)]
    f["filing_date"], f["period_end"] = _date(f.FILING_DATE), _date(f.PERIODOFREPORT)
    f = f.dropna(subset=["filing_date", "period_end"])
    amend = f.ISAMENDMENT.str.upper().eq("Y")
    newh = f.AMENDMENTTYPE.str.upper().str.contains("NEW HOLDINGS", na=False)
    f["kind"] = np.where(amend & newh, "new_holdings", np.where(amend, "restatement", "original"))
    f["cik"] = f.CIK.str.lstrip("0")
    f["period"] = _quarter(f.period_end)
    f = f.rename(columns={"ACCESSION_NUMBER": "accession"})[["accession", "cik", "period", "filing_date", "kind"]]
    r["holdings_filings"] = len(f)
    inf = inf[inf.ACCESSION_NUMBER.isin(f.accession)]
    keep = inf.SSHPRNAMTTYPE.str.upper().eq("SH") & inf.PUTCALL.str.strip().eq("")
    r["rows_dropped_not_shares_or_options"] = int((~keep).sum())
    inf = inf[keep].rename(columns={"ACCESSION_NUMBER": "accession"})
    inf["shares"] = pd.to_numeric(inf.SSHPRNAMT.str.replace(",", ""), errors="coerce").astype("float64")
    inf["value_raw"] = pd.to_numeric(inf.VALUE.str.replace(",", ""), errors="coerce").astype("float64")
    inf["cusip"] = inf.CUSIP.str.upper().str.strip()
    inf = inf.dropna(subset=["shares", "value_raw"])
    inf = inf[(inf.shares > 0) & (inf.value_raw > 0) & (inf.cusip.str.len() >= 8)]
    return f, inf[["accession", "cusip", "shares", "value_raw"]]

def resolve_amendments(filings):
    """Return the accessions that make up each (cik, period) holdings report."""
    f = filings.sort_values(["cik", "period", "filing_date", "accession"])
    base = f[f.kind != "new_holdings"].groupby(["cik", "period"]).tail(1)[["cik", "period", "accession", "filing_date"]]
    base = base.rename(columns={"accession": "base_acc", "filing_date": "base_date"})
    nh = f[f.kind == "new_holdings"].merge(base, on=["cik", "period"], how="inner")
    nh = nh[nh.filing_date >= nh.base_date]
    use = pd.concat([base.rename(columns={"base_acc": "accession"})[["cik", "period", "accession"]],
                     nh[["cik", "period", "accession"]]], ignore_index=True)
    return use.drop_duplicates()

def to_dollars(info):
    """Rule 1 plus a per-filing implied-price check.

    The filing-date rule alone is not enough: some filers kept reporting in
    thousands after 2023-01-03 (practitioner reports of a few percent of
    reports as late as 2026Q2; StoneX disclosed misreporting from 2022Q4 to
    2025Q1; Barclays amended a 2024 filing). For each accession, compare the
    median implied price (value / shares) with the cross-sectional median
    price of the same CUSIP and period (CUSIPs held by at least 3 filers). A
    filing whose median ratio sits near 1/1000 is rescaled up, near 1000 down.
    Returns (info with value_usd, counts of rescaled accessions).
    """
    info = info.copy()
    dated = info.filing_date < UNIT_CUTOFF
    info["value_usd"] = np.where(dated, info.value_raw * 1000.0, info.value_raw)
    p = info.value_usd / info.shares
    grp = info.groupby(["period", "cusip"])
    ref = p.groupby([info.period, info.cusip]).transform("median")
    n_holders = grp.cik.transform("nunique")
    ratio = (p / ref).where(n_holders >= 3)
    acc_ratio = ratio.groupby(info.accession).transform("median")
    up = acc_ratio.between(1 / 3000, 1 / 300)
    down = acc_ratio.between(300, 3000)
    info.loc[up, "value_usd"] *= 1000.0
    info.loc[down, "value_usd"] /= 1000.0
    counts = {"rows_by_date_in_thousands": int(dated.sum()), "rows_by_date_in_dollars": int((~dated).sum()),
              "accessions_rescaled_up": int(info.loc[up, "accession"].nunique()),
              "accessions_rescaled_down": int(info.loc[down, "accession"].nunique())}
    return info, counts

def classify_rows(cur, prev=None, nxt=None):
    """Rule 6 classification for one period's positions (bead cme-23d).

    cur, prev, nxt: positions (cik, period, cusip, shares, value_usd) for periods
    t, t-1 and t+1 as built by rules 1-4 (prev/nxt may be None). Returns a copy
    of cur with columns ref (reference price, NaN if none) and action:
      placeholder   CUSIP is all zeros or all nines -> dropped.
      ok            implied price within 10x of the reference, or no reference.
      value         flagged, the value is wrong -> value = shares x reference.
      shares        flagged, the share count is wrong -> shares = value / reference.
      drop          flagged, side unknown -> dropped.
      two_holder    CUSIP with exactly two holders whose implied prices differ by
                    more than 100x -> both rows dropped (no usable median; the
                    midpoint would put the right holder 10x or more off).
    Reference price = median of value/shares across filers for the CUSIP in t,
    where at least MIN_HOLDERS filers hold it. A row is flagged if its implied
    price is more than 10x off the reference. The side comes from the same
    filer's report of the same CUSIP in t-1 (else t+1), using only adjacent rows
    that pass the check in their own period: shares within 3x of the adjacent
    count and value-implied shares (value / reference) not -> value wrong; the
    reverse -> shares wrong; otherwise (no clean adjacent row, or neither
    agrees) -> drop.
    """
    cur = cur.copy()
    ph = cur.cusip.str.fullmatch(PLACEHOLDER_CUSIP)
    ref, bad, lp = _implied_price_flags(cur[~ph])
    cur["ref"] = ref.reindex(cur.index)
    adj = pd.Series(np.nan, index=cur.index)
    key = pd.MultiIndex.from_frame(cur[["cik", "cusip"]])
    for other in (prev, nxt):
        if other is None or other.empty:
            continue
        o = other[~other.cusip.str.fullmatch(PLACEHOLDER_CUSIP)]
        o = o[~_implied_price_flags(o)[1]]
        sh = o.set_index(["cik", "cusip"]).shares
        sh = sh[~sh.index.duplicated()]
        adj = adj.fillna(pd.Series(sh.reindex(key).to_numpy(), index=cur.index))
    with np.errstate(divide="ignore", invalid="ignore"):
        s_ok = np.abs(np.log10(cur.shares / adj)) < SIDE_TOL
        v_ok = np.abs(np.log10(cur.value_usd / cur.ref / adj)) < SIDE_TOL
    bad = bad.reindex(cur.index, fill_value=False)
    c = cur[~ph]
    spread = (lp.groupby(c.cusip).transform("max") - lp.groupby(c.cusip).transform("min")).reindex(cur.index)
    two = (c.groupby("cusip").cik.transform("nunique") == 2).reindex(cur.index, fill_value=False) & (spread > 2 * ROW_TOL)
    cur["action"] = np.select([ph, two, bad & s_ok & ~v_ok, bad & v_ok & ~s_ok, bad],
                              ["placeholder", "two_holder", "value", "shares", "drop"], "ok")
    return cur

def check_implied_price(cur, prev=None, nxt=None):
    """Rule 6: apply classify_rows(). Returns (cleaned positions, counts)."""
    c = classify_rows(cur, prev, nxt)
    a = c.action
    fv, fs = a.eq("value"), a.eq("shares")
    c.loc[fv, "value_usd"] = c.shares[fv] * c.ref[fv]
    c.loc[fs, "shares"] = c.value_usd[fs] / c.ref[fs]
    counts = {"rows_in": int(len(c)), "rows_dropped_placeholder_cusip": int(a.eq("placeholder").sum()),
              "rows_flagged": int(a.isin(["value", "shares", "drop"]).sum()),
              "rows_value_repaired": int(fv.sum()), "rows_shares_repaired": int(fs.sum()),
              "rows_dropped_side_unknown": int(a.eq("drop").sum()),
              "rows_dropped_two_holder_spread": int(a.eq("two_holder").sum()),
              "filer_quarters_touched": int(c.cik[a.ne("ok")].nunique())}
    c = c[a.isin(["ok", "value", "shares"])].drop(columns=["ref", "action"])
    counts["rows_out"] = int(len(c))
    return c.reset_index(drop=True), counts

def _implied_price_flags(p):
    """Reference price (cross-filer median, CUSIPs with >= MIN_HOLDERS filers), flag, log10 implied price."""
    pr = p.value_usd / p.shares
    n = p.groupby("cusip").cik.transform("nunique")
    ref = pr.groupby(p.cusip).transform("median").where(n >= MIN_HOLDERS)
    lp = np.log10(pr)
    bad = (lp - np.log10(ref)).abs() > ROW_TOL          # NaN reference -> not flagged
    return ref, bad, lp

def clean_pass(posdir, periods):
    """Apply rule 6 to every positions file in place. Reads the rules 1-4 files for
    t-1, t and t+1 (kept in memory before overwriting), so each period's side
    decision uses its neighbours as built, not as cleaned."""
    raw, totals = {}, {}
    def get(q):
        if q not in raw and (posdir / f"{q}.parquet").exists():
            raw[q] = pd.read_parquet(posdir / f"{q}.parquet")
        return raw.get(q)
    for i, q in enumerate(periods):
        prev = get(periods[i - 1]) if i > 0 and qnum(periods[i]) - qnum(periods[i - 1]) == 1 else None
        nxt = get(periods[i + 1]) if i + 1 < len(periods) and qnum(periods[i + 1]) - qnum(q) == 1 else None
        clean, c = check_implied_price(get(q), prev, nxt)
        clean.to_parquet(posdir / f"{q}.parquet", index=False)
        for k, v in c.items():
            totals[k] = totals.get(k, 0) + v
        totals.setdefault("by_period", {})[q] = c
        for old in [k for k in raw if qnum(k) < qnum(q)]:
            del raw[old]
    return totals

def qnum(q):
    return int(q[:4]) * 4 + int(q[5])

def _split_rebase(prev_sh, cur_sh, price_ratio):
    """Rebase the earlier share count by k (k or 1/k in SPLITS) only when BOTH the
    filer's share ratio is within 2% of k AND the CUSIP's common price ratio
    (period t over t-1) is within 10% of 1/k. Without the price check, selling
    exactly half or doubling a position was read as a split (bead cme-d0m)."""
    prev_sh = np.asarray(prev_sh, dtype="float64")
    out = prev_sh.copy()
    with np.errstate(divide="ignore", invalid="ignore"):
        r = np.asarray(cur_sh, dtype="float64") / prev_sh
        pr = np.asarray(price_ratio, dtype="float64")
        for k in SPLITS:
            for f in (k, 1.0 / k):
                hit = (np.abs(r / f - 1) < 0.02) & (np.abs(pr * f - 1) < 0.10) & (out == prev_sh) & (prev_sh > 0)
                out = np.where(hit, prev_sh * f, out)
    return out

def turnover_panel(pos):
    price = (pos.assign(p=pos.value_usd / pos.shares).groupby(["period", "cusip"]).p.median().rename("p_common"))
    periods = sorted(pos.period.unique())
    nxt = {a: b for a, b in zip(periods, periods[1:])
           if (int(b[:4]) * 4 + int(b[5])) - (int(a[:4]) * 4 + int(a[5])) == 1}
    rows = []
    for a, b in nxt.items():
        pa, pb = pos[pos.period == a], pos[pos.period == b]
        m = pa[["cik", "cusip", "shares"]].merge(pb[["cik", "cusip", "shares"]], on=["cik", "cusip"], how="outer",
                                                 suffixes=("_0", "_1")).fillna({"shares_0": 0.0, "shares_1": 0.0})
        m = m[m.cik.isin(set(pa.cik) & set(pb.cik))]
        pr_b = price.xs(b, level="period") if b in price.index.get_level_values(0) else pd.Series(dtype=float)
        pr_a = price.xs(a, level="period")
        m["p"] = m.cusip.map(pr_b).fillna(m.cusip.map(pr_a))
        m = m.dropna(subset=["p"])
        both = (m.shares_0 > 0) & (m.shares_1 > 0)
        m["shares_0s"] = m.shares_0.astype("float64")
        pratio = (m.cusip.map(pr_b) / m.cusip.map(pr_a)).to_numpy()
        m.loc[both, "shares_0s"] = _split_rebase(m.loc[both, "shares_0"].to_numpy(), m.loc[both, "shares_1"].to_numpy(),
                                                 pratio[both.to_numpy()])
        g = m.assign(tr=(m.shares_1 - m.shares_0).abs() * m.p, trs=(m.shares_1 - m.shares_0s).abs() * m.p,
                     v0=m.shares_0 * m.p, v0s=m.shares_0s * m.p, v1=m.shares_1 * m.p).groupby("cik")
        t = g[["tr", "trs", "v0", "v0s", "v1"]].sum()
        t["turnover"] = 0.5 * t.tr / (0.5 * (t.v0 + t.v1))
        t["turnover_split"] = 0.5 * t.trs / (0.5 * (t.v0s + t.v1))
        t["period"] = b
        rows.append(t[["period", "turnover", "turnover_split"]].reset_index())
    tau = pd.concat(rows, ignore_index=True)
    for c, n in (("turnover", "tau"), ("turnover_split", "tau_split")):
        tau[n] = np.clip(63.0 / tau[c].where(tau[c] > 1e-3), TAU_LO, TAU_HI)
    size = pos.groupby(["cik", "period"]).agg(n_positions=("cusip", "nunique"), aum_usd=("value_usd", "sum")).reset_index()
    return tau.merge(size, on=["cik", "period"], how="left")

def tau_pass(posdir, periods):
    taus = []
    for a, b in zip(periods, periods[1:]):
        if (int(b[:4]) * 4 + int(b[5])) - (int(a[:4]) * 4 + int(a[5])) != 1:
            continue
        pair = pd.concat([pd.read_parquet(posdir / f"{a}.parquet"), pd.read_parquet(posdir / f"{b}.parquet")])
        t = turnover_panel(pair)
        taus.append(t[t.period == b])
    return pd.concat(taus, ignore_index=True) if taus else pd.DataFrame()

def tau_only(out):
    posdir = out / "positions"
    periods = sorted((f.stem for f in posdir.glob("*.parquet")), key=lambda q: (int(q[:4]), int(q[5])))
    if not periods:
        raise SystemExit(f"no positions in {posdir}; run a full build first")
    tau = tau_pass(posdir, periods)
    tau.to_parquet(out / "tau.parquet", index=False)
    rp = out / "build_report.json"
    summary = json.loads(rp.read_text()) if rp.exists() else {}
    summary.update({"tau_rows": int(len(tau)), "tau_median": float(tau.tau.median()) if len(tau) else None,
                    "tau_split_median": float(tau.tau_split.median()) if len(tau) else None,
                    "tau_recomputed_from_positions": True})
    rp.write_text(json.dumps(summary, indent=1, default=str))
    print(json.dumps({k: summary[k] for k in ("tau_rows", "tau_median", "tau_split_median")}, indent=1))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", default=str(ROOT / "sec13f_cache"))
    ap.add_argument("--out", default=str(ROOT / "panel_13f"))
    ap.add_argument("--tau-only", action="store_true",
                    help="recompute tau.parquet from existing positions/ (turnover rules changed, holdings rules not)")
    args = ap.parse_args()
    cache, out = Path(args.cache), Path(args.out)
    out.mkdir(exist_ok=True)
    if args.tau_only:
        return tau_only(out)
    # Streaming build: the full universe does not fit in memory at once.
    # Pass 1: one zip at a time -> compact staging parquet (rows tagged with period).
    # Pass 2: one period at a time -> amendments, units, aggregation.
    # Pass 3: two consecutive periods at a time -> turnover (same turnover_panel as tested).
    import pyarrow.dataset as ds
    import shutil
    stage, posdir = out / "stage", out / "positions"
    for d in (stage, posdir):
        shutil.rmtree(d, ignore_errors=True)   # never mix outputs of two builds
        d.mkdir(parents=True)
    report, F = {}, []
    zips = sorted(cache.glob("*.zip"))
    if not zips:
        raise SystemExit(f"no zips in {cache}; run rebuild_13f/download.py first")
    for z in zips:
        f, i = load_zip(z, report)
        F.append(f)
        i = i.merge(f[["accession", "period"]], on="accession").sort_values("period")
        i.to_parquet(stage / f"{z.stem}.parquet", index=False)
        print(f"{z.name}: {len(f)} holdings filings, {len(i)} share rows", flush=True)
        del i
    filings = pd.concat(F, ignore_index=True).drop_duplicates("accession")
    # The data sets start with filings made in 2013; report periods far earlier
    # (e.g. 1987, 2001) are filer date errors. Keep periods from FIRST_PERIOD on.
    pkey = filings.period.str[:4].astype(int) * 4 + filings.period.str[5].astype(int)
    too_early = pkey < (int(FIRST_PERIOD[:4]) * 4 + int(FIRST_PERIOD[5]))
    report["_filings_dropped_period_before_" + FIRST_PERIOD] = int(too_early.sum())
    filings = filings[~too_early]
    filings.to_parquet(out / "filings.parquet", index=False)
    use = resolve_amendments(filings)
    meta = use.merge(filings[["accession", "filing_date"]], on="accession")
    dataset = ds.dataset(str(stage), format="parquet")
    periods = sorted(meta.period.unique(), key=lambda q: (int(q[:4]), int(q[5])))
    unit_counts = {"rows_by_date_in_thousands": 0, "rows_by_date_in_dollars": 0,
                   "accessions_rescaled_up": 0, "accessions_rescaled_down": 0}
    n_pos, ciks = 0, set()
    for q in periods:
        rows = dataset.to_table(filter=ds.field("period") == q,
                                columns=["accession", "cusip", "shares", "value_raw"]).to_pandas()
        rows = rows.merge(meta[meta.period == q], on="accession")
        if rows.empty:
            continue
        rows, c = to_dollars(rows)
        for k in unit_counts:
            unit_counts[k] += c[k]
        p = rows.groupby(["cik", "period", "cusip"], as_index=False)[["shares", "value_usd"]].sum()
        p.to_parquet(posdir / f"{q}.parquet", index=False)
        n_pos += len(p); ciks |= set(p.cik)
        print(f"{q}: {len(p)} positions, {p.cik.nunique()} filers", flush=True)
    del dataset
    done = [q for q in periods if (posdir / f"{q}.parquet").exists()]
    implied_price_check = clean_pass(posdir, done)
    print(json.dumps({k: v for k, v in implied_price_check.items() if k != "by_period"}), flush=True)
    tau = tau_pass(posdir, done)
    tau.to_parquet(out / "tau.parquet", index=False)
    summary = {"zips": len(zips), "holdings_filings": int(len(filings)),
               "amendment_kinds": filings.kind.value_counts().to_dict(),
               "reports_used": int(use.groupby(["cik", "period"]).ngroups),
               **unit_counts,
               "implied_price_check": implied_price_check,
               "positions_before_implied_price_check": int(n_pos),
               "positions": int(implied_price_check["rows_out"]), "institutions": len(ciks), "periods": done,
               "tau_rows": int(len(tau)), "tau_median": float(tau.tau.median()) if len(tau) else None,
               "tau_split_median": float(tau.tau_split.median()) if len(tau) else None,
               "per_zip": report}
    (out / "build_report.json").write_text(json.dumps(summary, indent=1, default=str))
    print(json.dumps({k: v for k, v in summary.items() if k not in ("per_zip", "periods")}, indent=1, default=str))

if __name__ == "__main__":
    main()
