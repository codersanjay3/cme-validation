"""
add_2024q4_to_holdings_db.py: bead cme-4ul, step 2. Adds the 2024Q4 filer-quarters that
empirical_tdi.py skipped (its END_YEAR/END_QUARTER filter drops 2024Q4 only) to
edgar_cache/holdings_db.json, from the files scripts/fetch_13f_2024q4.py cached.

Each filing is parsed with empirical_tdi.parse_holdings_xml, extracted unchanged, so the new
entries have the same form ({cusip, value_k}, raw reported value) as every other entry. Only
filers already in holdings_db.json get an entry, keyed as there (CIK without leading zeros,
"2024Q4"). Existing entries are never changed: the script refuses if a 2024Q4 key exists.
No downloads.

  python -I scripts/add_2024q4_to_holdings_db.py
Output: edgar_cache/holdings_db.json (gitignored), results/holdings_db_2024q4.json (counts)
"""
import __future__, ast, json, re
import xml.etree.ElementTree as ET
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "edgar_cache" / "holdings_db.json"
Q = "2024Q4"

tree = ast.parse((ROOT / "empirical_tdi.py").read_text())
keep = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "parse_holdings_xml"]
ns = {"ET": ET, "re": re}
exec(compile(ast.Module(body=keep, type_ignores=[]), "empirical_tdi_extract", "exec",
             flags=__future__.annotations.compiler_flag), ns)
parse_holdings_xml = ns["parse_holdings_xml"]

db = json.load(open(DB))
assert not any(Q in v for v in db.values()), f"{Q} already in holdings_db.json"
fetched = pd.read_csv(ROOT / "results" / "fetch_13f_2024q4.csv", dtype=str)

added, empty, not_in_db = {}, [], []
for r in fetched.itertuples():
    cik = r.cik.lstrip("0")
    if cik not in db:
        not_in_db.append(r.cik)
        continue
    text = (ROOT / "edgar_cache" / "filings" / r.cik / f"{r.accession}_{r.xml}").read_text(encoding="utf-8", errors="replace")
    h = parse_holdings_xml(text)
    if h:
        db[cik][Q] = h
        added[cik] = len(h)
    else:
        empty.append(r.cik)

json.dump(db, open(DB, "w"))
out = {"script": "scripts/add_2024q4_to_holdings_db.py", "quarter": Q,
       "filings_fetched": len(fetched), "filers_added": len(added),
       "positions_added": sum(added.values()),
       "filers_with_no_parsed_positions": empty, "filers_not_in_holdings_db": not_in_db,
       "filers_in_holdings_db": len(db)}
json.dump(out, open(ROOT / "results" / "holdings_db_2024q4.json", "w"), indent=1)
print(json.dumps(out, indent=1))
