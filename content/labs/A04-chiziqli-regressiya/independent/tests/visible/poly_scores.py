def test_r2_lugatlar_shakli(ns, params):
    for name in ("train_r2", "test_r2"):
        d = ns.get(name)
        assert isinstance(d, dict), f"`{name}` lug'at (dict) bo'lishi kerak"
        assert set(d.keys()) == {1, 2, 3, 4, 5}, f"`{name}` kalitlari 1..5 bo'lishi kerak"
