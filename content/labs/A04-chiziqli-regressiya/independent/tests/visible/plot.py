def test_grafik_chiziqlari(ns, params):
    ax = ns.get("ax")
    assert ax is not None, "`ax` matplotlib o'qi bo'lishi kerak"
    assert len(ax.lines) >= 2, "Grafikda train va test uchun kamida 2 ta chiziq bo'lishi kerak"
