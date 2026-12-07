def test_benchmark_tuzilma(ns, params):
    import pandas as pd

    assert "results" in ns, "`results` DataFrame yaratilmagan"
    res = ns["results"]
    assert isinstance(res, pd.DataFrame), "`results` pandas DataFrame bo'lishi kerak"
    assert list(res.columns) == ["n_components", "fit_time", "accuracy"]
    assert list(res["n_components"]) == [5, 10, 20, 40, 64]
    assert (res["fit_time"] > 0).all(), "`fit_time` musbat bo'lishi kerak"
    assert ((res["accuracy"] >= 0.0) & (res["accuracy"] <= 1.0)).all()
