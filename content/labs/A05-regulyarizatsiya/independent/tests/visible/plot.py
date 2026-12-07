def test_grafik_va_xulosa_shakli(ns, params):
    ax = ns.get("ax")
    assert ax is not None, "`ax` matplotlib o'qi bo'lishi kerak"
    assert len(ax.lines) >= 2, "Grafikda Ridge va Lasso chiziqlari bo'lishi kerak"
    assert isinstance(ns.get("conclusion"), str) and len(ns["conclusion"].strip()) >= 15, "`conclusion` kamida 15 belgi bo'lishi kerak"
