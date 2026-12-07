def test_grafik_va_xulosa_mavjud(ns, params):
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure

    assert isinstance(ns.get("fig"), Figure), "`fig` matplotlib Figure bo'lishi kerak"
    ax = ns.get("ax")
    assert isinstance(ax, Axes), "`ax` matplotlib Axes bo'lishi kerak"
    assert len(ax.collections) >= 1, "Qaror hududi va nuqtalar chizilishi kerak"
    c_text = ns.get("conclusion")
    assert isinstance(c_text, str) and len(c_text.strip()) >= 20, (
        "`conclusion` kamida 20 belgili xulosa matni bo'lishi kerak"
    )
