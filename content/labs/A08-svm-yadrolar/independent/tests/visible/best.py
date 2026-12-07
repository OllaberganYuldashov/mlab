def test_eng_yaxshi_yadrolar_turi(ns, params):
    assert ns.get("best_kernel") in ("linear", "rbf", "poly"), (
        "`best_kernel` linear, rbf yoki poly bo'lishi kerak"
    )
    assert ns.get("fewest_support_kernel") in ("linear", "rbf", "poly"), (
        "`fewest_support_kernel` linear, rbf yoki poly bo'lishi kerak"
    )
