def test_roc_grafik_tarkibi_va_xulosa(ns, params):
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure

    fig = ns["fig"]
    ax = ns["ax"]
    assert isinstance(fig, Figure) and isinstance(ax, Axes)
    assert ax.figure is fig
    assert len(ax.lines) >= 2, "Kamida 2 ta ROC chizig'i bo'lishi kerak"
    assert ax.get_xlabel().strip(), "xlabel kiritilmagan"
    assert ax.get_ylabel().strip(), "ylabel kiritilmagan"
    assert ax.get_legend() is not None, "legend qo'shilmagan"
    c_text = ns["conclusion"]
    assert isinstance(c_text, str) and len(c_text.strip()) >= 25
