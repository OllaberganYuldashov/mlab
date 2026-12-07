def test_grafik_va_xulosa_mavjud(ns, params):
    from matplotlib.figure import Figure

    fig = ns.get("fig")
    assert isinstance(fig, Figure), "`fig` matplotlib Figure bo'lishi kerak"
    assert len(fig.axes) >= 2, "Kamida 2 ta subplot (k-NN va daraxt) bo'lishi kerak"
    for ax in fig.axes[:2]:
        assert len(ax.lines) >= 2, "Har o'qda train va test chiziqlari bo'lishi kerak"
    c_text = ns.get("conclusion")
    assert isinstance(c_text, str) and len(c_text.strip()) >= 20, (
        "`conclusion` kamida 20 belgili xulosa matni bo'lishi kerak"
    )
