def test_ct_va_matritsa(ns, params):
    import numpy as np
    from sklearn.compose import ColumnTransformer
    assert isinstance(ns.get("ct"), ColumnTransformer), "`ct` ColumnTransformer bo'lishi kerak"
    X = ns.get("X_transformed")
    assert isinstance(X, np.ndarray) and X.ndim == 2, "`X_transformed` 2D numpy array bo'lishi kerak"
