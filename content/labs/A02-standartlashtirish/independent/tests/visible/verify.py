def test_tekshiruv_tiplari(ns, params):
    assert isinstance(ns.get("max_abs_mean"), (int, float)), "`max_abs_mean` son bo'lishi kerak"
    assert isinstance(ns.get("row_cat_sums_ok"), bool), "`row_cat_sums_ok` bool bo'lishi kerak"
