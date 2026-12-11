"""
rerun_tdi_consumers.py: rerun the paper's TDI scripts on the agreed-label series.

The paper's TDI numbers come from empirical_tdi_results.csv, which was built before the
13F unit labels were fixed (issues #1, #5). scripts/paper_tdi_agreed.py writes the same
series on the agreed labels to results/empirical_tdi_results_agreed.csv. This runner
executes each downstream script UNCHANGED apart from its input and output paths (their
defaults are the stored CSV and the repo's figures/), and saves what it prints:

  outlier_sensitivity.py   -> results/tdi_agreed/outlier_sensitivity.txt
  causal_identification.py -> results/tdi_agreed/causal_identification.txt
                              (Granger, VAR, OLS with SPY and EPU controls, 2SLS)
  empirical_tl.py          -> results/tdi_agreed/empirical_tl.txt (+ csv, figure)
  empirical_tl.py --from-csv results/tdi_agreed/empirical_tl_results.csv
                           -> results/tdi_agreed/empirical_tl_decomposition.txt
                              (TL-VIX decomposition quoted in the paper; reads only the
                               stored csv, so it can be regenerated without a download:
                               python scripts/rerun_tdi_consumers.py agreed --decomposition-only)

For privacy, causal_identification.py itself now sends a generic User-Agent to FRED
(it used to send SEC_CONTACT_EMAIL); the runner also unsets SEC_CONTACT_EMAIL.

Needs network for SPY (Yahoo Finance, via yfinance) and EPU (FRED), as the originals do.
Run from the repo root:  python scripts/rerun_tdi_consumers.py [agreed|as_stored] [--decomposition-only]
("as_stored" runs the stored CSV, to check that the runner reproduces the paper.)
"""
import contextlib
import io
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
MODE = _ARGS[0] if _ARGS else "agreed"   # "as_stored" checks the runner reproduces the paper
AGREED = (ROOT / "results" / "empirical_tdi_results_agreed.csv" if MODE == "agreed"
          else ROOT / "empirical_tdi_results.csv")
OUTDIR = ROOT / "results" / f"tdi_{MODE}"


def run(script, subs, argv=(), out_name=None):
    src = (ROOT / script).read_text()
    for a, b in subs:
        assert src.count(a) >= 1, f"{script}: '{a}' not found; the script changed, update the runner"
        src = src.replace(a, b)
    buf = io.StringIO()
    cwd = os.getcwd()
    old_argv = sys.argv
    os.chdir(ROOT)
    sys.argv = [script] + list(argv)
    try:
        with contextlib.redirect_stdout(buf):
            exec(compile(src, f"{script} (agreed)", "exec"), {"__name__": "__main__", "__file__": str(ROOT / script)})
    finally:
        sys.argv = old_argv
        os.chdir(cwd)
    text = buf.getvalue().replace(str(ROOT) + "/", "").replace(str(ROOT), ".")   # no local folder names in outputs
    (OUTDIR / (out_name or script.replace(".py", ".txt"))).write_text(text)
    print(f"--- {script}\n{text}")


def main():
    if not AGREED.exists():
        sys.exit("run scripts/paper_tdi_agreed.py first")
    os.environ.pop("SEC_CONTACT_EMAIL", None)
    OUTDIR.mkdir(parents=True, exist_ok=True)
    tl_csv = f"results/tdi_{MODE}/empirical_tl_results.csv"
    if "--decomposition-only" not in sys.argv:
        run_all(tl_csv)
    run("empirical_tl.py", [], argv=["--from-csv", tl_csv], out_name="empirical_tl_decomposition.txt")


def run_all(tl_csv):
    run("outlier_sensitivity.py", [
        ('CSV_PATH = Path(__file__).resolve().parent / "empirical_tdi_results.csv"',
         f'CSV_PATH = Path("{AGREED}")'),
    ])
    run("causal_identification.py", [
        ("TDI_CSV = Path(__file__).resolve().parent / 'empirical_tdi_results.csv'",
         f"TDI_CSV = Path('{AGREED}')"),
    ])
    run("empirical_tl.py", [
        ('tdi_path: str = "empirical_tdi_results.csv"', f'tdi_path: str = "{AGREED}"'),
        ('"figures/empirical_tl.png"', f'"results/tdi_{MODE}/empirical_tl.png"'),
        ('CSV_OUT = "empirical_tl_results.csv"', f'CSV_OUT = "{tl_csv}"'),
    ])


if __name__ == "__main__":
    main()
