from meals import build_plan, totals

TARGET = {"calories": 2431, "protein": 160, "carbs": 296, "fat_g": 68}


def test_close_to_target():
    items = [x for _, meal in build_plan(TARGET) for x in meal]
    kcal, protein, _, _ = totals(items)
    assert abs(kcal - 2431) < 250
    assert abs(protein - 160) < 20


def test_allergy_excluded():
    for variant in range(6):
        foods = {f for _, meal in build_plan(TARGET, "بيض ولبن", variant) for f, _ in meal}
        assert not foods & {"egg", "cheese", "yogurt"}