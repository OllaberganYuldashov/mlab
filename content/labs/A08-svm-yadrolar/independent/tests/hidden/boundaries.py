def test_chegaralar_grafik_tarkibi(ns, params):
    from matplotlib.figure import Figure

    fig = ns["fig"]
    assert isinstance(fig, Figure)
    assert len(fig.axes) >= 3
    for ax in fig.axes[:3]:
        assert ax.get_title().strip(), "Har subplot uchun sarlavha (title) kiritilishi kerak"
        assert len(ax.collections) >= 2, (
            "Har subplotda qaror hududi (contourf) va nuqtalar (scatter) bo'lishi kerak"
        )
    c_text = ns["conclusion"]
    assert isinstance(c_text, str) and len(c_text.strip()) >= 20
