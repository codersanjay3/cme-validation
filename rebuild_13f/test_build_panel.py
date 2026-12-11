"""
test_build_panel.py: checks build_panel.py on a hand-built data set whose
answers are worked out below. Run: python rebuild_13f/test_build_panel.py

Filer 1 crosses the 2023 unit change: 2022Q3 filed in thousands, 2022Q4 in dollars.
  Q3: AAA 100 sh, value 1 ($1,000, $10/sh); BBB 50 sh, value 1 ($1,000, $20/sh).
  Q4: AAA 100 sh, value 1,000 ($10/sh); CCC 25 sh, value 1,000 ($40/sh). BBB exited.
  Common prices: AAA $10 (both filers), BBB no Q4 holder -> Q3 price $20, CCC $40.
  trades = 50*20 + 25*40 = 2,000; v0 = 1,000 + 1,000 = 2,000; v1 = 1,000 + 1,000 = 2,000
  turnover = 0.5*2,000 / (0.5*4,000) = 0.5 -> tau = 126.
  Without the unit fix Q3 would be read as $1 and $1, giving a wildly different number.
Filer 2 tests amendments and row filters.
  Q3 original (filed 2022-11-01): AAA 100 sh, value 1. Q3 RESTATEMENT (filed 2023-01-20, dollars):
  AAA 200 sh, value 2,000. Base for Q3 = restatement -> AAA 200 at $10.
  Q4 original (filed 2023-02-01): AAA 200 sh, value 2,000, plus a PUT row and a PRN row (both dropped).
  Q4 NEW HOLDINGS amendment (filed 2023-03-01): DDD 10 sh, value 500 ($50).
  trades = 10*50 = 500; v0 = 2,000; v1 = 2,000 + 500 = 2,500 -> turnover = 0.5*500/(0.5*4,500) = 0.1111
Filer 3 tests the split rebase: EEE 100 sh at $100 (value 10, thousands) -> 200 sh at $50 (value 10,000).
  raw: trades = 100*50 = 5,000; v0 = 5,000; v1 = 10,000 -> 0.3333. split-rebased: no trade -> turnover 0.
Filer 6 sells exactly half: FFF 100 sh at $10 (value 1, thousands) -> 50 sh at $10 (value 500).
  The share ratio is 1/2 but the price is unchanged, so it is a trade, not a reverse split:
  trades = 50*10 = 500; v0 = 1,000; v1 = 500 -> turnover = split-rebased turnover = 1/3.
  (The share-ratio-only rule used before 2026-11-21 gave split-rebased turnover 0; bead cme-d0m.)
A 13F-NT notice (filer 4) must be ignored.
Filer 5 kept reporting in thousands after the rule change: 2022Q4 filed 2023-02-15, AAA 100 sh, value 1.
  The implied-price check (AAA held by 3 filers at $10) must rescale it to $1,000.
Row-level implied-price check (rule 6, bead cme-23d). GGG is held by filers 7, 8, 10, 11 at $10
(Q3: 100 sh, value 1 in thousands each). In Q4 (dollars):
  filer 7: GGG 100 sh, value 5,000,000 ($50,000/sh, 5000x: outside the 1000x unit window). Shares match
    its Q3 report, so the value is wrong -> value = 100 x $10 = $1,000; turnover 0, AUM $1,000.
  filer 8: GGG 20,000 sh, value 1,000 ($0.05/sh, 200x). Value / $10 = 100 sh matches Q3, so the share
    count is wrong -> shares = 100; turnover 0 (unrepaired: 0.5*19,900*10/(0.5*(1,000+200,000)) = 0.99).
  filer 9 (no Q3 report): KKK 50 sh, value 100,000 ($2,000/sh vs $20 for filers 10 and 11, 100x) -> no
    adjacent report, side unknown -> dropped; placeholder CUSIP 999999999 -> dropped.
  filers 10, 11: GGG 100 sh, value 1,000; KKK 50 sh, value 1,000 ($20). Both also hold JJJ, held by no
    one else: filer 10 10 sh, value 100 ($10); filer 11 10 sh, value 1,000,000 ($100,000). Two holders
    10,000x apart -> both rows dropped. Filer 10 turnover = 0.5*1,000 / (0.5*(1,000 + 2,000)) = 1/3
    (keeping JJJ at the midpoint price $50,005 would give 0.997).
clean_pass() (the path main() runs): writing the Q3 and Q4 positions to a positions/ folder and
running clean_pass must give the same files as check_implied_price with as-built neighbours. With a
quarter gap (2022Q2, 2022Q4), Q4 has no neighbour, so filers 7 and 8 cannot be repaired and are dropped.
"""
import io, sys, tempfile, zipfile
from pathlib import Path
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_panel as bp

SUB = ["ACCESSION_NUMBER", "FILING_DATE", "SUBMISSIONTYPE", "CIK", "PERIODOFREPORT"]
COV = ["ACCESSION_NUMBER", "REPORTCALENDARORQUARTER", "ISAMENDMENT", "AMENDMENTNO", "AMENDMENTTYPE", "REPORTTYPE"]
INF = ["ACCESSION_NUMBER", "INFOTABLE_SK", "NAMEOFISSUER", "TITLEOFCLASS", "CUSIP", "VALUE", "SSHPRNAMT",
       "SSHPRNAMTTYPE", "PUTCALL", "INVESTMENTDISCRETION"]

subs = [("A1", "10-NOV-2022", "13F-HR", "0000000001", "30-SEP-2022"),
        ("A2", "10-FEB-2023", "13F-HR", "0000000001", "31-DEC-2022"),
        ("B1", "01-NOV-2022", "13F-HR", "0000000002", "30-SEP-2022"),
        ("B2", "20-JAN-2023", "13F-HR/A", "0000000002", "30-SEP-2022"),
        ("B3", "01-FEB-2023", "13F-HR", "0000000002", "31-DEC-2022"),
        ("B4", "01-MAR-2023", "13F-HR/A", "0000000002", "31-DEC-2022"),
        ("C1", "05-NOV-2022", "13F-HR", "0000000003", "30-SEP-2022"),
        ("C2", "05-FEB-2023", "13F-HR", "0000000003", "31-DEC-2022"),
        ("D1", "05-FEB-2023", "13F-NT", "0000000004", "31-DEC-2022"),
        ("E1", "15-FEB-2023", "13F-HR", "0000000005", "31-DEC-2022"),
        ("F1", "05-NOV-2022", "13F-HR", "0000000006", "30-SEP-2022"),
        ("F2", "05-FEB-2023", "13F-HR", "0000000006", "31-DEC-2022")]
for c in ("7", "8", "10", "11"):
    subs.append(("G" + c, "05-NOV-2022", "13F-HR", c.zfill(10), "30-SEP-2022"))
for c in ("7", "8", "9", "10", "11"):
    subs.append(("H" + c, "05-FEB-2023", "13F-HR", c.zfill(10), "31-DEC-2022"))
covs = [("A1", "30-SEP-2022", "N", "", "", "13F HOLDINGS REPORT"),
        ("A2", "31-DEC-2022", "N", "", "", "13F HOLDINGS REPORT"),
        ("B1", "30-SEP-2022", "N", "", "", "13F HOLDINGS REPORT"),
        ("B2", "30-SEP-2022", "Y", "1", "RESTATEMENT", "13F HOLDINGS REPORT"),
        ("B3", "31-DEC-2022", "N", "", "", "13F HOLDINGS REPORT"),
        ("B4", "31-DEC-2022", "Y", "1", "NEW HOLDINGS", "13F HOLDINGS REPORT"),
        ("C1", "30-SEP-2022", "N", "", "", "13F HOLDINGS REPORT"),
        ("C2", "31-DEC-2022", "N", "", "", "13F HOLDINGS REPORT"),
        ("D1", "31-DEC-2022", "N", "", "", "13F NOTICE"),
        ("E1", "31-DEC-2022", "N", "", "", "13F HOLDINGS REPORT"),
        ("F1", "30-SEP-2022", "N", "", "", "13F HOLDINGS REPORT"),
        ("F2", "31-DEC-2022", "N", "", "", "13F HOLDINGS REPORT")]
covs += [(a, d, "N", "", "", "13F HOLDINGS REPORT") for a, d in
         [("G" + c, "30-SEP-2022") for c in ("7", "8", "10", "11")] +
         [("H" + c, "31-DEC-2022") for c in ("7", "8", "9", "10", "11")]]
infs = [("A1", "AAA000001", "1", "100", "SH", ""), ("A1", "BBB000001", "1", "50", "SH", ""),
        ("A2", "AAA000001", "1000", "100", "SH", ""), ("A2", "CCC000001", "1000", "25", "SH", ""),
        ("B1", "AAA000001", "1", "100", "SH", ""),
        ("B2", "AAA000001", "2000", "200", "SH", ""),
        ("B3", "AAA000001", "2000", "200", "SH", ""), ("B3", "AAA000001", "300", "10", "SH", "Put"),
        ("B3", "ZZZ000001", "900", "1000", "PRN", ""),
        ("B4", "DDD000001", "500", "10", "SH", ""),
        ("C1", "EEE000001", "10", "100", "SH", ""), ("C2", "EEE000001", "10000", "200", "SH", ""),
        ("D1", "AAA000001", "5", "5", "SH", ""),
        ("E1", "AAA000001", "1", "100", "SH", ""),
        ("F1", "FFF000001", "1", "100", "SH", ""), ("F2", "FFF000001", "500", "50", "SH", "")]
infs += [("G" + c, "GGG000001", "1", "100", "SH", "") for c in ("7", "8", "10", "11")]
infs += [("H7", "GGG000001", "5000000", "100", "SH", ""),
         ("H8", "GGG000001", "1000", "20000", "SH", ""),
         ("H9", "KKK000001", "100000", "50", "SH", ""), ("H9", "999999999", "1000", "100", "SH", ""),
         ("H10", "GGG000001", "1000", "100", "SH", ""), ("H10", "KKK000001", "1000", "50", "SH", ""),
         ("H10", "JJJ000001", "100", "10", "SH", ""),
         ("H11", "GGG000001", "1000", "100", "SH", ""), ("H11", "KKK000001", "1000", "50", "SH", ""),
         ("H11", "JJJ000001", "1000000", "10", "SH", "")]

def tsv(cols, rows):
    return "\t".join(cols) + "\n" + "\n".join("\t".join(r) for r in rows) + "\n"

def write_fixture(folder):
    z = Path(folder) / "01oct2022-31mar2023_form13f.zip"
    with zipfile.ZipFile(z, "w") as zf:
        zf.writestr("SUBMISSION.tsv", tsv(SUB, subs))
        zf.writestr("COVERPAGE.tsv", tsv(COV, covs))
        zf.writestr("INFOTABLE.tsv", tsv(INF, [(a, str(i), "X", "COM", c, v, s, t, p, "SOLE")
                                              for i, (a, c, v, s, t, p) in enumerate(infs)]))
    return z

if len(sys.argv) > 1 and sys.argv[1] == "--write-fixture":
    print(write_fixture(sys.argv[2])); sys.exit(0)

with tempfile.TemporaryDirectory() as d:
    z = write_fixture(d)
    filings, info = bp.load_zip(z, {})
    use = bp.resolve_amendments(filings)
    info = info.merge(filings[["accession", "filing_date"]], on="accession").merge(use, on="accession")
    info, unit_counts = bp.to_dollars(info)
    raw = info.groupby(["cik", "period", "cusip"], as_index=False)[["shares", "value_usd"]].sum()
    q3, q4 = raw[raw.period == "2022Q3"], raw[raw.period == "2022Q4"]
    c3, n3 = bp.check_implied_price(q3, None, q4)
    c4, n4 = bp.check_implied_price(q4, q3, None)
    pos = pd.concat([c3, c4], ignore_index=True)
    tau = bp.turnover_panel(pos).set_index("cik")
    tau_unchecked = bp.turnover_panel(raw).set_index("cik")
    # The production path: clean_pass() on files in a positions/ folder (what main() runs).
    srt = lambda f: f.sort_values(["cik", "period", "cusip"]).reset_index(drop=True)
    posdir = Path(d) / "positions"
    posdir.mkdir()
    q3.to_parquet(posdir / "2022Q3.parquet", index=False)
    q4.to_parquet(posdir / "2022Q4.parquet", index=False)
    cp_tot = bp.clean_pass(posdir, ["2022Q3", "2022Q4"])
    cp3, cp4 = (srt(pd.read_parquet(posdir / f"{q}.parquet")) for q in ("2022Q3", "2022Q4"))
    # Quarter gap: with 2022Q2 and 2022Q4 only, Q4 has no neighbour, so it must equal check_implied_price(q4).
    gapdir = Path(d) / "positions_gap"
    gapdir.mkdir()
    q3.assign(period="2022Q2").to_parquet(gapdir / "2022Q2.parquet", index=False)
    q4.to_parquet(gapdir / "2022Q4.parquet", index=False)
    bp.clean_pass(gapdir, ["2022Q2", "2022Q4"])
    gap4 = srt(pd.read_parquet(gapdir / "2022Q4.parquet"))
    alone4 = srt(bp.check_implied_price(q4, None, None)[0])

checks = {
    "notice filing ignored": "4" not in set(filings.cik),
    "put and PRN rows dropped": not ((pos.cik == "2") & pos.cusip.isin(["ZZZ000001"])).any() and
        pos[(pos.cik == "2") & (pos.period == "2022Q4") & (pos.cusip == "AAA000001")].shares.item() == 200,
    "restatement replaces original": pos[(pos.cik == "2") & (pos.period == "2022Q3")].shares.sum() == 200,
    "new-holdings amendment added": ((pos.cik == "2") & (pos.period == "2022Q4") & (pos.cusip == "DDD000001")).any(),
    "unit fix: Q3 value in dollars": abs(pos[(pos.cik == "1") & (pos.period == "2022Q3")].value_usd.sum() - 2000) < 1e-9,
    "late filer in thousands rescaled by price check": abs(pos[(pos.cik == "5")].value_usd.sum() - 1000) < 1e-9
        and unit_counts["accessions_rescaled_up"] == 1 and unit_counts["accessions_rescaled_down"] == 0,
    "filer 1 turnover 0.5": abs(tau.loc["1", "turnover"] - 0.5) < 1e-9,
    "filer 1 tau 126": abs(tau.loc["1", "tau"] - 126) < 1e-9,
    "filer 2 turnover 1/9": abs(tau.loc["2", "turnover"] - 1 / 9) < 1e-9,
    "filer 3 raw turnover 1/3": abs(tau.loc["3", "turnover"] - 1 / 3) < 1e-9,
    "filer 3 split-rebased turnover 0": abs(tau.loc["3", "turnover_split"]) < 1e-9,
    "filer 6 half-sale at unchanged price is a trade (raw 1/3)": abs(tau.loc["6", "turnover"] - 1 / 3) < 1e-9,
    "filer 6 half-sale is not a split (split-rebased 1/3)": abs(tau.loc["6", "turnover_split"] - 1 / 3) < 1e-9,
    "rule 6: Q3 untouched": n3["rows_in"] == n3["rows_out"] and n3["rows_flagged"] == 0,
    "rule 6: Q4 counts (1 value, 1 shares, 1 unknown, 1 placeholder, 2 two-holder)":
        (n4["rows_value_repaired"], n4["rows_shares_repaired"], n4["rows_dropped_side_unknown"],
         n4["rows_dropped_placeholder_cusip"], n4["rows_dropped_two_holder_spread"]) == (1, 1, 1, 1, 2),
    "rule 6: filer 7 value repaired to $1,000": abs(tau.loc["7", "aum_usd"] - 1000) < 1e-9 and abs(tau.loc["7", "turnover"]) < 1e-9,
    "rule 6: filer 8 shares repaired to 100, turnover 0": abs(tau.loc["8", "turnover"]) < 1e-9
        and pos[(pos.cik == "8") & (pos.period == "2022Q4")].shares.item() == 100
        and abs(tau_unchecked.loc["8", "turnover"] - 0.5 * 199000 / (0.5 * 201000)) < 1e-9,
    "rule 6: filer 9 KKK and placeholder dropped": not ((pos.cik == "9")).any(),
    "rule 6: two-holder JJJ dropped, filer 10 turnover 1/3": not (pos.cusip == "JJJ000001").any()
        and abs(tau.loc["10", "turnover"] - 1 / 3) < 1e-9,
    "clean_pass: files on disk equal check_implied_price with as-built neighbours":
        cp3.equals(srt(c3)) and cp4.equals(srt(c4)) and cp_tot["rows_out"] == n3["rows_out"] + n4["rows_out"],
    "clean_pass: quarter gap -> no neighbour (filers 7 and 8 dropped, not repaired)":
        gap4.equals(alone4) and not gap4.cik.isin(["7", "8"]).any() and len(gap4) < len(cp4),
    "rule 6: other filers unchanged": all(abs(tau.loc[c, "turnover"] - tau_unchecked.loc[c, "turnover"]) < 1e-12
                                           for c in ("1", "2", "3", "6")),
}
for k, v in checks.items():
    print(("PASS " if v else "FAIL ") + k)
sys.exit(0 if all(checks.values()) else 1)
