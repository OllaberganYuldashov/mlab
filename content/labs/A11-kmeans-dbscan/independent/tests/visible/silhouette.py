def test_silhouette_tuzilma(ns, params):
    assert "silhouettes" in ns, "`silhouettes` lug'ati yaratilmagan"
    assert "best_k_sil" in ns, "`best_k_sil` aniqlanmagan"
    sils = ns["silhouettes"]
    assert isinstance(sils, dict), "`silhouettes` dict bo'lishi kerak"
    assert set(sils.keys()) == set(range(2, 9)), "Kalitlar 2..8 bo'lishi kerak"
    assert all(isinstance(v, int | float) and -1.0 <= v <= 1.0 for v in sils.values())
    assert isinstance(ns["best_k_sil"], int) and 2 <= ns["best_k_sil"] <= 8
