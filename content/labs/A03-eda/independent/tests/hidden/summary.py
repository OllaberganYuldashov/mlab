def test_group_stats_qiymatlar(ns, params):
    import mlab
    import numpy as np
    df = mlab.load(params["dataset"])
    ref = df.groupby(params["category"])[params["column"]].agg(["mean", "median", "std"])
    got = ns["group_stats"].reindex(ref.index)[["mean", "median", "std"]]
    assert np.allclose(got.to_numpy(dtype=float), ref.to_numpy(dtype=float), rtol=1e-9)
    assert ns["top_group"] == str(ref["mean"].idxmax())
