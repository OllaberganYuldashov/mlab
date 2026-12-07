def test_grafik_tarkibi_va_xulosa(ns, params):
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure

    fig = ns["fig"]
    ax = ns["ax"]
    assert isinstance(fig, Figure) and isinstance(ax, Axes)
    assert ax.figure is fig
    assert len(ax.collections) >= 2, "Qaror hududi (contourf) va nuqtalar (scatter) bo'lishi kerak"
    assert ax.get_xlabel().strip(), "xlabel kiritilmagan"
    assert ax.get_ylabel().strip(), "ylabel kiritilmagan"
    assert ax.get_title().strip(), "title kiritilmagan"
    c_text = ns["conclusion"]
    assert isinstance(c_text, str) and len(c_text.strip()) >= 20
