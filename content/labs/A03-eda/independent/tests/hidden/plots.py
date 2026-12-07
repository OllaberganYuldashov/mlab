def test_grafiklar_va_xulosalar(ns, params):
    import mlab
    df = mlab.load(params["dataset"])
    ax0, ax1 = ns["axes"][0], ns["axes"][1]
    assert len(ax0.patches) == params["bins"]
    assert ax0.get_xlabel().strip() and ax0.get_ylabel().strip()
    assert len(ax1.collections) >= 1
    assert len(ax1.collections[0].get_offsets()) == len(df)
    assert ax1.get_xlabel().strip() and ax1.get_ylabel().strip()
    conclusions = ns["conclusions"]
    assert len(conclusions) >= 3
    assert all(isinstance(c, str) and len(c.strip()) >= 10 for c in conclusions)
