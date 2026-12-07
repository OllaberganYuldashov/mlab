def test_boundaries_qiymatlar(ns, params):
    from matplotlib.collections import PathCollection
    from matplotlib.contour import QuadContourSet

    axes = ns["axes"]
    assert getattr(axes, "shape", None) == (2, 2)
    for ax, h in zip(axes.flat, (1, 3, 10, 50), strict=True):
        has_contour = any(isinstance(c, QuadContourSet) for c in ax.collections)
        has_scatter = any(
            isinstance(c, PathCollection) and len(c.get_offsets()) > 0 for c in ax.collections
        )
        assert has_contour, f"h={h} grafigida contourf topilmadi"
        assert has_scatter, f"h={h} grafigida scatter nuqtalari topilmadi"
        assert str(h) in ax.get_title(), f"Sarlavhada {h} ko'rsatilmagan"
