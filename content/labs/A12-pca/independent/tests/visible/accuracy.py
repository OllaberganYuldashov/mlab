def test_accuracy_tuzilma(ns, params):
    assert "acc_full" in ns, "`acc_full` aniqlanmagan"
    assert isinstance(ns["acc_full"], float)
    assert 0.5 < ns["acc_full"] <= 1.0
