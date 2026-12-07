def test_chegaralar_grafik_mavjud(ns, params):
    from matplotlib.figure import Figure

    fig = ns.get("fig")
    assert isinstance(fig, Figure), "`fig` matplotlib Figure bo'lishi kerak"
    assert len(fig.axes) >= 3, "Uchta yadro uchun 3 ta subplot bo'lishi kerak"
    c_text = ns.get("conclusion")
    assert isinstance(c_text, str) and len(c_text.strip()) >= 20, (
        "`conclusion` kamida 20 belgili xulosa matni bo'lishi kerak"
    )
