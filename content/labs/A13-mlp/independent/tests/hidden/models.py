def test_models_qiymatlar(ns, params):
    import math

    from sklearn.datasets import make_moons
    from sklearn.model_selection import train_test_split
    from sklearn.neural_network import MLPClassifier
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    train_scores = ns["train_scores"]
    test_scores = ns["test_scores"]
    assert set(train_scores.keys()) == {1, 3, 10, 50}
    assert set(test_scores.keys()) == {1, 3, 10, 50}

    X, y = make_moons(n_samples=300, noise=0.25, random_state=params["seed"])
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=params["test_size"], random_state=params["seed"], stratify=y
    )

    for h in (1, 3, 10, 50):
        ref = make_pipeline(
            StandardScaler(),
            MLPClassifier(
                hidden_layer_sizes=(h,),
                alpha=params["alpha"],
                max_iter=500,
                random_state=params["seed"],
            ),
        ).fit(X_train, y_train)
        assert math.isclose(float(train_scores[h]), float(ref.score(X_train, y_train)), abs_tol=1e-6)
        assert math.isclose(float(test_scores[h]), float(ref.score(X_test, y_test)), abs_tol=1e-6)
