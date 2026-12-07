def test_classify_tuzilma(ns, params):
    assert "acc_multi" in ns and "acc_single" in ns, "`acc_multi` va `acc_single` aniqlanmagan"
    assert "conclusion" in ns, "`conclusion` xulosasi yozilmagan"
    assert isinstance(ns["acc_multi"], float) and 0.0 <= ns["acc_multi"] <= 1.0
    assert isinstance(ns["acc_single"], float) and 0.0 <= ns["acc_single"] <= 1.0
    assert isinstance(ns["conclusion"], str) and len(ns["conclusion"].strip()) >= 20
