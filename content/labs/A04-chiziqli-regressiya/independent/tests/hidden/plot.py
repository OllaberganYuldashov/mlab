def test_grafik_toliq(ns, params):
    ax = ns["ax"]
    assert len(ax.lines) >= 2
    assert len(ax.lines[0].get_xdata()) == 5
    assert len(ax.lines[1].get_xdata()) == 5
    assert ax.get_xlabel().strip() and ax.get_ylabel().strip()
    assert ax.get_legend() is not None
