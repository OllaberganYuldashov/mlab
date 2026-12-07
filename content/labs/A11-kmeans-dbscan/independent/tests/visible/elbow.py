def test_elbow_tuzilma(ns, params):
    assert "inertias" in ns, "`inertias` lug'ati yaratilmagan"
    inertias = ns["inertias"]
    assert isinstance(inertias, dict), "`inertias` dict bo'lishi kerak"
    assert set(inertias.keys()) == set(range(1, 9)), "Kalitlar 1..8 bo'lishi kerak"
    assert all(isinstance(v, int | float) and v >= 0 for v in inertias.values())
    assert inertias[1] > inertias[8], "k oshgani sari inertia kamayishi kerak"
