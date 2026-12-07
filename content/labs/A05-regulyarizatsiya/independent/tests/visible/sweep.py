def test_lugatlar_shakli(ns, params):
    expected = {0.01, 0.1, 1.0, 10.0, 100.0}
    for name in ("ridge_scores", "lasso_scores", "lasso_zeros"):
        d = ns.get(name)
        assert isinstance(d, dict), f"`{name}` lug'at bo'lishi kerak"
        assert set(d.keys()) == expected, f"`{name}` kalitlari {sorted(expected)} bo'lishi kerak"
