def test_features_tuzilma(ns, params):
    import numpy as np

    assert "F_multi" in ns and "F_single" in ns, "`F_multi` va `F_single` aniqlanmagan"
    fm = np.asarray(ns["F_multi"])
    fs = np.asarray(ns["F_single"])
    assert fm.shape == (1797, 27), "`F_multi` shakli (1797, 27) bo'lishi kerak"
    assert fs.shape == (1797, 9), "`F_single` shakli (1797, 9) bo'lishi kerak"
    assert (fm >= 0).all() and (fs >= 0).all()
