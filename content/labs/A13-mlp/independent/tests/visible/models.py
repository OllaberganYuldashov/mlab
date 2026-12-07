def test_models_tuzilma(ns, params):
    for name in ("train_scores", "test_scores"):
        assert name in ns, f"`{name}` lug'ati yaratilmagan"
        d = ns[name]
        assert isinstance(d, dict), f"`{name}` dict bo'lishi kerak"
        assert set(d.keys()) == {1, 3, 10, 50}, f"`{name}` kalitlari 1, 3, 10, 50 bo'lishi kerak"
        assert all(isinstance(v, int | float) and 0.0 <= v <= 1.0 for v in d.values())
