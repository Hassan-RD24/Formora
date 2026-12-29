from workout import build_workout


def test_days():
    for days in (2, 3, 4):
        assert len(build_workout(days, "beginner", "none")) == days


def test_equipment_and_level():
    name, sets, _ = build_workout(3, "intermediate", "gym")[0][1][0]
    assert name[1] == "Leg press" and sets == 3