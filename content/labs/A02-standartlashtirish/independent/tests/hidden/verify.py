def test_masshtab_va_onehot(ns, params):
    import mlab
    import numpy as np
    df = mlab.load(params["dataset"])
    n_num = len(df.select_dtypes("number").columns)
    X = ns["X_transformed"]
    num_part = X[:, :n_num]
    cat_part = X[:, n_num:]
    assert np.allclose(num_part.mean(axis=0), 0.0, atol=1e-6)
    assert np.allclose(num_part.std(axis=0), 1.0, atol=1e-6)
    assert ns["max_abs_mean"] < 1e-6
    assert np.allclose(cat_part.sum(axis=1), 1.0)
    assert ns["row_cat_sums_ok"] is True
