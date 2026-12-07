def test_filters_tuzilma(ns, params):
    import numpy as np

    assert "fmaps" in ns and "pooled_maps" in ns, "`fmaps` va `pooled_maps` aniqlanmagan"
    fmaps = np.asarray(ns["fmaps"])
    pooled = np.asarray(ns["pooled_maps"])
    assert fmaps.shape == (3, 6, 6), "`fmaps` shakli (3, 6, 6) bo'lishi kerak"
    assert pooled.shape == (3, 3, 3), "`pooled_maps` shakli (3, 3, 3) bo'lishi kerak"
    assert (fmaps >= 0).all(), "ReLU dan keyin manfiy qiymat bo'lmasligi kerak"
    assert (pooled >= 0).all()
