# Within-stock absorption (scoping)

Can we test whether long-horizon 13F holders buy what short-horizon holders sell in stress
quarters? Scoping only: counts, normal-quarter spreads and the instrument's first stage.
No outcome of the test is read. Write-up: `docs/absorption/SCOPING.md`.

| Script | What it does | Output |
|---|---|---|
| `scope.py` | Episode samples, class shares, normal-quarter spreads, flow-induced-selling first stage, power; refuses any 13F change ending in a quarantined quarter | `results/absorption_scoping.json` |
| `test_scope.py` | Quarantine guard, quarter helpers, split factor, OLS (synthetic) | stdout |

Run from the repo root, with `panel_13f/` (rebuild_13f) and `nport_panel_data/` (nport_panel):
`python absorption/test_scope.py`, then `python absorption/scope.py` (about 1 minute, deterministic).

Result (2026-12-08): samples are large (4,500 to 5,800 stocks per stress quarter) and the
OLS version is precise (slope MDE about 0.03), but the instrument is weak (median first-stage
F 6 to 12, sign flips), so the audit's upgrade test is not feasible as built.
