def test_boundaries_tuzilma(ns, params):
    assert "fig" in ns and "axes" in ns, "`fig` va `axes` yaratilmagan"
    axes = ns["axes"]
    assert getattr(axes, "shape", None) == (2, 2), "`axes` shakli (2, 2) bo'lishi kerak"
    for ax in axes.flat:
        assert len(ax.collections) >= 2, "Har bir grafikda contourf va scatter bo'lishi kerak"
        assert ax.get_title().strip(), "Grafik sarlavhasi bo'sh"
