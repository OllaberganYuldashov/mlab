def test_axes_va_xulosalar_shakli(ns, params):
    axes = ns.get("axes")
    assert axes is not None and len(axes) == 2, "`axes` 2 ta grafik o'qidan iborat bo'lishi kerak"
    conclusions = ns.get("conclusions")
    assert isinstance(conclusions, list) and len(conclusions) >= 3, "`conclusions` da kamida 3 ta xulosa bo'lishi kerak"
