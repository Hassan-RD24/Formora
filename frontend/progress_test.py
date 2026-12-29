from progress import daily_sets


def test_daily_sets():
    rows = [{"done_on": "2026-12-29", "sets": 3}, {"done_on": "2026-12-28", "sets": 2},
            {"done_on": "2026-12-29", "sets": 4}]
    assert list(daily_sets(rows).items()) == [("2026-12-28", 2), ("2026-12-29", 7)]