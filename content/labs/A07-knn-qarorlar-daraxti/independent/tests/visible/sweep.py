def test_lugatlar_shakli(ns, params):
    k_expected = {1, 3, 5, 7, 9, 11, 15}
    d_expected = {1, 2, 3, 4, 5, 6, 8}
    for name in ("knn_train", "knn_test"):
        d = ns.get(name)
        assert isinstance(d, dict) and set(d.keys()) == k_expected, (
            f"`{name}` kalitlari {sorted(k_expected)} bo'lishi kerak"
        )
        assert all(isinstance(v, (int, float)) and 0.0 <= v <= 1.0 for v in d.values())
    for name in ("tree_train", "tree_test"):
        d = ns.get(name)
        assert isinstance(d, dict) and set(d.keys()) == d_expected, (
            f"`{name}` kalitlari {sorted(d_expected)} bo'lishi kerak"
        )
        assert all(isinstance(v, (int, float)) and 0.0 <= v <= 1.0 for v in d.values())
