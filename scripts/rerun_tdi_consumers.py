"""
rerun_tdi_consumers.py: rerun the paper's TDI scripts on the agreed-label series.

The paper's TDI numbers come from empirical_tdi_results.csv, which was built before the
13F unit labels were fixed (issues #1, #5). scripts/paper_tdi_agreed.py writes the same
series on the agreed labels to results/empirical_tdi_results_agreed.csv. This runner
executes each downstream script UNCHANGED apart from its input and output paths (they
hard-code another machine's folder), and saves what it prints:

  outlier_sensitivity.py   -> results/tdi_agreed/outlier_sensitivity.txt
  causal_identification.py -> results/tdi_agreed/causal_identification.txt
                              (Granger, VAR, OLS with SPY and EPU controls, 2SLS)
  empirical_tl.py          -> results/tdi_agreed/empirical_tl.txt (+ csv, figure)

One more substitution, for privacy: causal_identification.py puts SEC_CONTACT_EMAIL in
its User-Agent when it downloads the EPU index from FRED. FRED is not the SEC and needs
no contact address, so the runner sends a generic User-Agent instead.

Needs network for SPY (Yahoo Finance, via yfinance) and EPU (FRED), as the originals do.
Run from the repo root:  python scripts/rerun_tdi_consumers.py [agreed|as_stored]
("as_stored" runs the stored CSV, to check that the runner reproduces the paper.)
"""
import contextlib
import io
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODE = sys.argv[1] if len(sys.argv) > 1 else "agreed"   # "as_stored" checks the runner reproduces the paper
AGREED = (ROOT / "results" / "empirical_tdi_results_agreed.csv" if MODE == "agreed"
          else ROOT / "empirical_tdi_results.csv")
OUTDIR = ROOT / "results" / f"tdi_{MODE}"
OLD = "/Users/sanjaysubramania/cme_validation/empirical_tdi_results.csv"


def run(script, subs):
    src = (ROOT / script).read_text()
    for a, b in subs:
        assert src.count(a) >= 1, f"{script}: '{a}' not found; the script changed, update the runner"
        src = src.replace(a, b)
    buf = io.StringIO()
    cwd = os.getcwd()
    os.chdir(ROOT)
    try:
        with contextlib.redirect_stdout(buf):
            exec(compile(src, f"{script} (agreed)", "exec"), {"__name__": "__main__", "__file__": str(ROOT / script)})
    finally:
        os.chdir(cwd)
    text = buf.getvalue().replace(str(ROOT) + "/", "").replace(str(ROOT), ".")   # no local folder names in outputs
    (OUTDIR / script.replace(".py", ".txt")).write_text(text)
    print(f"--- {script}\n{text}")


def main():
    if not AGREED.exists():
        sys.exit("run scripts/paper_tdi_agreed.py first")
    os.environ.pop("SEC_CONTACT_EMAIL", None)
    OUTDIR.mkdir(parents=True, exist_ok=True)
    run("outlier_sensitivity.py", [(OLD, str(AGREED))])
    run("causal_identification.py", [
        (OLD, str(AGREED)),
        ("headers={'User-Agent': 'research ' + os.environ.get('SEC_CONTACT_EMAIL', 'set-SEC_CONTACT_EMAIL')}",
         "headers={'User-Agent': 'Mozilla/5.0 (research script)'}"),
    ])
    run("empirical_tl.py", [
        ('tdi_path: str = "empirical_tdi_results.csv"', f'tdi_path: str = "{AGREED}"'),
        ('"figures/empirical_tl.png"', f'"results/tdi_{MODE}/empirical_tl.png"'),
        ('merged.to_csv("empirical_tl_results.csv")', f'merged.to_csv("results/tdi_{MODE}/empirical_tl_results.csv")'),
    ])


if __name__ == "__main__":
    main()
