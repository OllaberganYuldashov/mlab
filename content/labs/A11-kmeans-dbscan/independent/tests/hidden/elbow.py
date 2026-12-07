def test_elbow_qiymatlar(ns, params):
    import math

    import mlab
    from sklearn.cluster import KMeans
    from sklearn.preprocessing import StandardScaler

    inertias = ns["inertias"]
    assert isinstance(inertias, dict) and set(inertias.keys()) == set(range(1, 9))

    df = mlab.load(params["dataset"])
    X = StandardScaler().fit_transform(df.drop(columns=[params["target"]]))
    for kk in range(1, 9):
        ref = float(KMeans(n_clusters=kk, n_init=10, random_state=params["seed"]).fit(X).inertia_)
        assert math.isclose(float(inertias[kk]), ref, rel_tol=1e-5)
