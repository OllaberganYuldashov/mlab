def test_eng_yaxshi_va_farq_turi(ns, params):
    assert ns.get("best_k") in (1, 3, 5, 7, 9, 11, 15), "`best_k` ro'yxatdan bo'lishi kerak"
    assert ns.get("best_depth") in (1, 2, 3, 4, 5, 6, 8), "`best_depth` ro'yxatdan bo'lishi kerak"
    assert isinstance(ns.get("knn_gap"), (int, float)), "`knn_gap` son bo'lishi kerak"
    assert isinstance(ns.get("tree_gap"), (int, float)), "`tree_gap` son bo'lishi kerak"
