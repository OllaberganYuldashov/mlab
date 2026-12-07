def test_log_grafik_va_xulosa(ns, params):
    ax = ns["ax"]
    assert ax.get_xscale() == "log"
    assert len(ax.lines) >= 2
    assert len(ax.lines[0].get_xdata()) == 5
    assert len(ax.lines[1].get_xdata()) == 5
    assert ax.get_xlabel().strip() and ax.get_ylabel().strip()
    assert ax.get_legend() is not None
    assert isinstance(ns["conclusion"], str) and len(ns["conclusion"].strip()) >= 15
