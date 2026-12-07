def test_aynan_10_foiz(ns, params):
    import mlab
    df = mlab.load(params["dataset"])
    col = params["column"]
    broken = ns["broken"]
    assert broken.shape == df.shape
    assert int(broken[col].isna().sum()) == int(len(df) * 0.1)
    assert ns["n_missing"] == int(len(df) * 0.1)


def test_qolganlar_ozgarmagan(ns, params):
    import mlab
    df = mlab.load(params["dataset"])
    col = params["column"]
    broken = ns["broken"]
    keep = broken[col].notna()
    assert (broken.loc[keep, col].to_numpy() == df.loc[keep, col].to_numpy()).all()
    others = [c for c in df.columns if c != col]
    assert broken[others].equals(df[others])
