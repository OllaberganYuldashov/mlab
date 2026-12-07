def test_shakl_tiplari(ns, params):
    for name in ("n_rows", "n_cols", "one_hot_cols"):
        assert isinstance(ns.get(name), int), f"`{name}` butun son (int) bo'lishi kerak"
    assert isinstance(ns.get("feature_names"), list), "`feature_names` ro'yxat bo'lishi kerak"
