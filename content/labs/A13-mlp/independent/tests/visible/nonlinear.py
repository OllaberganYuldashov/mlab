def test_nonlinear_tuzilma(ns, params):
    assert "best_hidden" in ns, "`best_hidden` aniqlanmagan"
    assert isinstance(ns["best_hidden"], int)
    assert ns["best_hidden"] in (1, 3, 10, 50)
