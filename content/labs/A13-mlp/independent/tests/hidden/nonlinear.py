def test_nonlinear_qiymatlar(ns, params):
    from sklearn.datasets import make_moons
    from sklearn.model_selection import train_test_split
    from sklearn.neural_network import MLPClassifier
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    X, y = make_moons(n_samples=300, noise=0.25, random_state=params["seed"])
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=params["test_size"], random_state=params["seed"], stratify=y
    )

    ref_test = {}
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
        ref_test[h] = float(ref.score(X_test, y_test))

    expected_best = max(ref_test.items(), key=lambda item: (item[1], -item[0]))[0]
    assert int(ns["best_hidden"]) == expected_best
    assert max(float(ns["test_scores"][10]), float(ns["test_scores"][50])) > float(ns["test_scores"][1])
