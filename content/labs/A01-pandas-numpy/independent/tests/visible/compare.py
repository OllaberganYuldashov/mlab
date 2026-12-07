def test_mean_tiplari(ns, params):
    for name in ("mean_before", "mean_after", "mean_diff"):
        assert isinstance(ns.get(name), (int, float)), f"`{name}` son bo'lishi kerak"
