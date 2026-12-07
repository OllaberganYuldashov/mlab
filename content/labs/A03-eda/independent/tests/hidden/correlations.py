def test_corr_va_top3(ns, params):
    import mlab
    import numpy as np
    df = mlab.load(params["dataset"])
    num = df.select_dtypes("number")
    ref = num.corr()
    got = ns["corr_matrix"].reindex(index=ref.index, columns=ref.columns)
    assert np.allclose(got.to_numpy(dtype=float), ref.to_numpy(dtype=float), rtol=1e-9)
    expected_top3 = ref[params["column"]].drop(params["column"]).abs().sort_values(ascending=False).index[:3].tolist()
    assert ns["top3_features"] == expected_top3
