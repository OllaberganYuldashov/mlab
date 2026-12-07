def test_best_degree_shakli(ns, params):
    assert ns.get("best_degree") in {1, 2, 3, 4, 5}, "`best_degree` 1..5 oralig'ida int bo'lishi kerak"
    assert isinstance(ns.get("best_test_r2"), (int, float)), "`best_test_r2` son bo'lishi kerak"
