def test_eng_yaxshi_chegara_turi(ns, params):
    bt = ns.get("best_threshold")
    assert bt in (0.3, 0.5, 0.7), "`best_threshold` 0.3, 0.5 yoki 0.7 bo'lishi kerak"
