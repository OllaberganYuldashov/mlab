def test_plots_tuzilma(ns, params):
    assert "fig" in ns and "axes" in ns, "`fig` va `axes` yaratilmagan"
    axes = ns["axes"]
    assert len(axes) == 2, "2 ta subplot (axes) bo'lishi kerak"
    for ax in axes:
        assert len(ax.lines) >= 1, "Har bir grafikda chiziq chizilishi kerak"
        assert ax.get_xlabel().strip(), "x o'qi nomi bo'sh"
        assert ax.get_ylabel().strip(), "y o'qi nomi bo'sh"
        assert ax.get_title().strip(), "Grafik sarlavhasi bo'sh"
