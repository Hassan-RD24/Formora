from coach import safety_reply, swap_reply

PLAN = [(("الغدا", "Lunch"), [("chicken", 200), ("rice", 250)])]


def test_pain_and_emergency():
    for q in ["ركبتي بتوجعني ، أتمرن رجل عادي؟", "عندي ألم في كتفي", "my knee hurts"]:
        assert safety_reply(q, "ar")
    assert "123" in safety_reply("عندي وجع في صدري", "ar")
    for q in ["كام بروتين النهاردة؟", "ممكن بديل للفراخ في الغدا؟", "عايز آكل موز", "ينفع مكسرات؟"]:
        assert safety_reply(q, "ar") is None


def test_swap():
    answer = swap_reply("ممكن بديل للفراخ في الغدا ؟", PLAN, "", "ar")
    assert "تونة مصفاة من المية: 240 جم" in answer
    assert "تونة" not in swap_reply("بديل الفراخ", PLAN, "سمك", "ar")
    assert swap_reply("بدل الرز بإيه؟", PLAN, "", "ar")
    assert swap_reply("كام بروتين في الفراخ؟", PLAN, "", "ar") is None