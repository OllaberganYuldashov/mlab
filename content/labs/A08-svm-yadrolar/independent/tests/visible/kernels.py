def test_yadro_lugatlar_shakli(ns, params):
    expected = {"linear", "rbf", "poly"}
    for name in ("acc_by_kernel", "support_by_kernel", "time_by_kernel"):
        d = ns.get(name)
        assert isinstance(d, dict) and set(d.keys()) == expected, (
            f"`{name}` kalitlari ['linear', 'rbf', 'poly'] bo'lishi kerak"
        )
    for krn in expected:
        assert 0.0 <= ns["acc_by_kernel"][krn] <= 1.0
        assert isinstance(ns["support_by_kernel"][krn], int) and ns["support_by_kernel"][krn] > 0
        assert isinstance(ns["time_by_kernel"][krn], (int, float)) and ns["time_by_kernel"][krn] >= 0.0
