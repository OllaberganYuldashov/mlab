def test_random_qiymatlar_aniq(ns, params):
    import math
    import mlab
    from sklearn.model_selection import KFold, RandomizedSearchCV
    from sklearn.neighbors import KNeighborsClassifier
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    df = mlab.load(params["dataset"])
    X = df.drop(columns=[params["target"]])
    y = df[params["target"]]
    cv = KFold(n_splits=params["folds"], shuffle=True, random_state=params["seed"])
    space = dict(
        kneighborsclassifier__n_neighbors=[1, 3, 5, 7, 9, 11],
        kneighborsclassifier__weights=["uniform", "distance"],
        kneighborsclassifier__p=[1, 2],
    )
    rand = RandomizedSearchCV(
        make_pipeline(StandardScaler(), KNeighborsClassifier()),
        param_distributions=space,
        n_iter=10,
        cv=cv,
        random_state=params["seed"],
    ).fit(X, y)

    assert math.isclose(ns["rand_best_score"], float(rand.best_score_), rel_tol=1e-5, abs_tol=1e-5)
    assert ns["rand_best_params"] == dict(rand.best_params_)
    assert ns["rand_n_candidates"] == 10
    rt = ns["rand_time"]
    assert isinstance(rt, (int, float)) and math.isfinite(rt) and 0.0 <= rt < 30.0
