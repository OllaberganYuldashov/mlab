def test_grafik_elementlari_va_xulosa(ns, params):
    from matplotlib.figure import Figure

    fig = ns["fig"]
    assert isinstance(fig, Figure)
    assert len(fig.axes) >= 2
    for ax in fig.axes[:2]:
        assert len(ax.lines) >= 2, "Train va test chiziqlari bo'lishi kerak"
        assert ax.get_xlabel().strip(), "xlabel kiritilmagan"
        assert ax.get_ylabel().strip(), "ylabel kiritilmagan"
        assert ax.get_legend() is not None, "legend qo'shilmagan"
    c_text = ns["conclusion"]
    assert isinstance(c_text, str) and len(c_text.strip()) >= 20
