def test_broken_va_n_missing(ns, params):
    import pandas as pd
    assert isinstance(ns.get("broken"), pd.DataFrame), "`broken` DataFrame bo'lishi kerak"
    assert isinstance(ns.get("n_missing"), int), "`n_missing` butun son (int) bo'lishi kerak"
