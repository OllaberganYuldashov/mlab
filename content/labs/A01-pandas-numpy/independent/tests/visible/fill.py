def test_filled_bor(ns, params):
    import pandas as pd
    assert isinstance(ns.get("filled"), pd.Series), "`filled` pandas Series bo'lishi kerak"
    assert not ns["filled"].isna().any(), "`filled` da NaN qolmasligi kerak"
