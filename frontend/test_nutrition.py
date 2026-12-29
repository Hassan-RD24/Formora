from nutrition import calculate


def test_male_lose():
    r = calculate("male", 30, 180, 80, "moderate", "lose")
    assert (r["bmr"], r["calories"], r["protein"]) == (1780, 2345, 128)


def test_minimum_calories():
    r = calculate("female", 60, 150, 45, "sedentary", "lose")
    assert r["calories"] == 1200