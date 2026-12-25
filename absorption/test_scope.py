"""
test_scope.py: checks for absorption/scope.py on small synthetic inputs, plus the
quarantine guard. Reads no real data.

Run from the repo root: python absorption/test_scope.py
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import scope  # noqa: E402


def test_quarters():
    assert scope.qs(scope.qi("2020Q1") - 1) == "2019Q4"
    assert scope.qs(scope.qi("2022Q4") + 1) == "2023Q1"
    assert [str(m) for m in scope.q_months("2022Q2")] == ["2022-04", "2022-05", "2022-06"]
    print("quarter helpers ok")


def test_guard():
    for b in sorted(scope.QUARANTINE):
        try:
            scope.changes(scope.qs(scope.qi(b) - 1), b, None)
            raise AssertionError(f"{b} not refused")
        except SystemExit:
            pass
    for b in scope.EPISODES:
        assert b in scope.QUARANTINE and scope.qs(scope.qi(b) + 1) in scope.QUARANTINE
    print("guard refuses all", len(scope.QUARANTINE), "quarantined quarters, episodes and their next quarter included")


def test_split_factor():
    # stock A: 2-for-1 split (shares x2, price /2); stock B: half sold, price flat (not a split)
    pa = pd.DataFrame({"cik": ["1", "2", "1", "2"], "cusip": ["A", "A", "B", "B"],
                       "shares": [100.0, 50.0, 100.0, 80.0], "value_usd": [1000.0, 500.0, 1000.0, 800.0]})
    pb = pd.DataFrame({"cik": ["1", "2", "1", "2"], "cusip": ["A", "A", "B", "B"],
                       "shares": [200.0, 100.0, 50.0, 40.0], "value_usd": [1000.0, 500.0, 500.0, 400.0]})
    k = scope.stock_split_factor(pa, pb)
    assert k["A"] == 2.0 and k["B"] == 1.0, k
    print("split factor: confirmed split rebased, half-sale left alone")


def test_ols():
    rng = np.random.default_rng(3)
    x = rng.normal(size=4000)
    y = 0.5 * x + rng.normal(size=4000)
    b, t, r2 = scope.ols(y, x)
    assert abs(b - 0.5) < 0.05 and t > 20 and 0.15 < r2 < 0.25
    print("ols ok:", round(b, 3), round(t, 1), round(r2, 3))


if __name__ == "__main__":
    test_quarters()
    test_guard()
    test_split_factor()
    test_ols()
    print("all tests passed")
