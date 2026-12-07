def test_benchmark_qiymatlar(ns, params):
    import math

    import pandas as pd

    res = ns["results"]
    assert isinstance(res, pd.DataFrame)
    assert list(res.columns) == ["n_components", "fit_time", "accuracy"]
    assert list(res["n_components"]) == [5, 10, 20, 40, 64]
    for ft in res["fit_time"]:
        val = float(ft)
        assert math.isfinite(val) and 0.0 < val < 30.0
    for acc in res["accuracy"]:
        val = float(acc)
        assert math.isfinite(val) and 0.5 < val <= 1.0
    assert float(res.loc[res["n_components"] == 40, "accuracy"].iloc[0]) > float(
        res.loc[res["n_components"] == 5, "accuracy"].iloc[0]
    )
