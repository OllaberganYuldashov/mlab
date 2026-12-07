def test_plots_qiymatlar(ns, params):
    import mlab
    import numpy as np
    from sklearn.cluster import KMeans
    from sklearn.metrics import silhouette_score
    from sklearn.preprocessing import StandardScaler

    axes = ns["axes"]
    assert len(axes) == 2

    df = mlab.load(params["dataset"])
    X = StandardScaler().fit_transform(df.drop(columns=[params["target"]]))
    ref_inertias = []
    ref_sils = []
    for kk in range(1, 9):
        km = KMeans(n_clusters=kk, n_init=10, random_state=params["seed"]).fit(X)
        ref_inertias.append(float(km.inertia_))
        if kk >= 2:
            ref_sils.append(float(silhouette_score(X, km.labels_)))

    elbow_line = axes[0].lines[0]
    assert np.allclose(elbow_line.get_xdata(), list(range(1, 9)))
    assert np.allclose(elbow_line.get_ydata(), ref_inertias, rtol=1e-5)

    sil_line = axes[1].lines[0]
    assert np.allclose(sil_line.get_xdata(), list(range(2, 9)))
    assert np.allclose(sil_line.get_ydata(), ref_sils, rtol=1e-5)

    for ax in axes:
        assert ax.get_xlabel().strip() and ax.get_ylabel().strip() and ax.get_title().strip()
