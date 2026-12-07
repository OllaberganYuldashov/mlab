def test_corr_shakli(ns, params):
    import pandas as pd
    assert isinstance(ns.get("corr_matrix"), pd.DataFrame), "`corr_matrix` DataFrame bo'lishi kerak"
    top3 = ns.get("top3_features")
    assert isinstance(top3, list) and len(top3) == 3, "`top3_features` 3 ta ustun nomidan iborat ro'yxat bo'lishi kerak"
