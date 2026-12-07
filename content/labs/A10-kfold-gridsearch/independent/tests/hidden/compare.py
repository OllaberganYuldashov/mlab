def test_taqqoslash_aniq(ns, params):
    import math
    import mlab
    from sklearn.model_selection import GridSearchCV, KFold, RandomizedSearchCV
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
    grid = GridSearchCV(
        make_pipeline(StandardScaler(), KNeighborsClassifier()),
        param_grid=space,
        cv=cv,
    ).fit(X, y)
    rand = RandomizedSearchCV(
        make_pipeline(StandardScaler(), KNeighborsClassifier()),
        param_distributions=space,
        n_iter=10,
        cv=cv,
        random_state=params["seed"],
    ).fit(X, y)

    expected_diff = float(grid.best_score_) - float(rand.best_score_)
    assert math.isclose(ns["score_diff"], expected_diff, rel_tol=1e-5, abs_tol=1e-5)
    sp = ns["speedup"]
    assert isinstance(sp, (int, float)) and math.isfinite(sp) and sp > 0.0
    c_text = ns["conclusion"]
    assert isinstance(c_text, str) and len(c_text.strip()) >= 20
