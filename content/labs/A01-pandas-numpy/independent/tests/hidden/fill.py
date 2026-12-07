def test_mediana(ns, params):
    import math
    col = params["column"]
    median = float(ns["broken"][col].median())
    assert math.isclose(ns["median_fill"], median, rel_tol=1e-9)


def test_toldirilgan_qiymatlar(ns, params):
    import numpy as np
    col = params["column"]
    broken = ns["broken"]
    ref = broken[col].fillna(broken[col].median())
    filled = ns["filled"]
    assert len(filled) == len(ref)
    assert not filled.isna().any()
    assert np.allclose(filled.to_numpy(dtype=float), ref.to_numpy(dtype=float), rtol=1e-9)
