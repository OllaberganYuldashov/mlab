def test_ortachalar(ns, params):
    import math
    import mlab
    df = mlab.load(params["dataset"])
    col = params["column"]
    before = float(df[col].mean())
    after = float(ns["filled"].mean())
    assert math.isclose(ns["mean_before"], before, rel_tol=1e-9)
    assert math.isclose(ns["mean_after"], after, rel_tol=1e-9)
    assert math.isclose(ns["mean_diff"], after - before, rel_tol=1e-9, abs_tol=1e-12)
