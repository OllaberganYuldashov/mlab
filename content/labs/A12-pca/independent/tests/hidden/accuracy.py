def test_accuracy_qiymatlar(ns, params):
    import math

    import mlab
    from sklearn.decomposition import PCA
    from sklearn.linear_model import LogisticRegression
    from sklearn.model_selection import train_test_split
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    res = ns["results"]
    df = mlab.load("digits")
    X = df.drop(columns=["digit"])
    y = df["digit"]
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=params["test_size"], random_state=params["seed"], stratify=y
    )

    ref_accs = []
    for nc in (5, 10, 20, 40, 64):
        if nc < 64:
            pipe = make_pipeline(
                StandardScaler(), PCA(n_components=nc, svd_solver="full"), LogisticRegression(max_iter=1000)
            )
        else:
            pipe = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000))
        pipe.fit(X_train, y_train)
        ref_accs.append(float(pipe.score(X_test, y_test)))

    got_accs = [float(v) for v in res["accuracy"]]
    assert len(got_accs) == 5
    for got, ref in zip(got_accs, ref_accs, strict=True):
        assert math.isclose(got, ref, abs_tol=1e-6)
    assert math.isclose(float(ns["acc_full"]), ref_accs[-1], abs_tol=1e-6)
