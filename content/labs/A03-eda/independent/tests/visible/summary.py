def test_group_stats_shakli(ns, params):
    import pandas as pd
    stats = ns.get("group_stats")
    assert isinstance(stats, pd.DataFrame), "`group_stats` DataFrame bo'lishi kerak"
    for col in ("mean", "median", "std"):
        assert col in stats.columns, f"`group_stats` da `{col}` ustuni bo'lishi kerak"
    assert isinstance(ns.get("top_group"), str) and ns["top_group"], "`top_group` satr bo'lishi kerak"
