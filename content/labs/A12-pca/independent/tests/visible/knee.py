def test_knee_tuzilma(ns, params):
    assert "knee_n" in ns, "`knee_n` aniqlanmagan"
    assert isinstance(ns["knee_n"], int)
    assert ns["knee_n"] in [5, 10, 20, 40, 64]
