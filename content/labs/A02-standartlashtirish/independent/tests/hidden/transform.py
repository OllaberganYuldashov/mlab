def test_transform_qiymatlar(ns, params):
    import mlab
    import numpy as np
    from sklearn.compose import ColumnTransformer
    from sklearn.preprocessing import OneHotEncoder, StandardScaler
    df = mlab.load(params["dataset"])
    num_cols = list(df.select_dtypes("number").columns)
    cat_cols = [params["category"]]
    ref = ColumnTransformer(
        [("num", StandardScaler(), num_cols), ("cat", OneHotEncoder(sparse_output=False), cat_cols)]
    ).fit_transform(df)
    X = ns["X_transformed"]
    assert X.shape == ref.shape
    assert np.allclose(X, ref, rtol=1e-6, atol=1e-6)
