def test_shakl_va_nomlar(ns, params):
    import mlab
    df = mlab.load(params["dataset"])
    n_num = len(df.select_dtypes("number").columns)
    n_cat = int(df[params["category"]].nunique())
    assert ns["n_rows"] == len(df)
    assert ns["n_cols"] == n_num + n_cat
    assert ns["one_hot_cols"] == n_cat
    names = ns["feature_names"]
    assert len(names) == n_num + n_cat
    assert all(isinstance(s, str) and s for s in names)
