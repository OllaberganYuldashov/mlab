def test_knee_qiymatlar(ns, params):
    import mlab
    from sklearn.decomposition import PCA
    from sklearn.linear_model import LogisticRegression
    from sklearn.model_selection import train_test_split
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    df = mlab.load("digits")
    X = df.drop(columns=["digit"])
    y = df["digit"]
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=params["test_size"], random_state=params["seed"], stratify=y
    )

    ref = {}
    for nc in (5, 10, 20, 40, 64):
        if nc < 64:
            pipe = make_pipeline(
                StandardScaler(), PCA(n_components=nc, svd_solver="full"), LogisticRegression(max_iter=1000)
            )
        else:
            pipe = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000))
        pipe.fit(X_train, y_train)
        ref[nc] = float(pipe.score(X_test, y_test))

    expected = next(nc for nc in (5, 10, 20, 40, 64) if ref[nc] >= 0.95 * ref[64])
    assert int(ns["knee_n"]) == expected
    assert int(ns["knee_n"]) < 64
