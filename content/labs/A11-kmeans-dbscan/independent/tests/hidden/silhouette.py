def test_silhouette_qiymatlar(ns, params):
    import math

    import mlab
    from sklearn.cluster import KMeans
    from sklearn.metrics import silhouette_score
    from sklearn.preprocessing import StandardScaler

    sils = ns["silhouettes"]
    assert isinstance(sils, dict) and set(sils.keys()) == set(range(2, 9))

    df = mlab.load(params["dataset"])
    X = StandardScaler().fit_transform(df.drop(columns=[params["target"]]))
    scores = []
    for kk in range(2, 9):
        labels = KMeans(n_clusters=kk, n_init=10, random_state=params["seed"]).fit(X).labels_
        ref = float(silhouette_score(X, labels))
        assert math.isclose(float(sils[kk]), ref, rel_tol=1e-5)
        scores.append((ref, kk))
    expected_best = max(scores, key=lambda s: (s[0], -s[1]))[1]
    assert int(ns["best_k_sil"]) == expected_best
