from meals import apply_swaps

PLAN = [("lunch", [("chicken", 200), ("rice", 250)])]


def test_apply_swaps():
    assert apply_swaps(PLAN, {"chicken": "tuna"})[0][1][0] == ("tuna", 240)
    assert apply_swaps(PLAN, {"chicken": "tuna"}, "سمك") == PLAN