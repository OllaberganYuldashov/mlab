def test_grid_qiymatlar_aniq(ns, params):
    import math
    import mlab
    from sklearn.model_selection import GridSearchCV, KFold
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

    assert math.isclose(ns["grid_best_score"], float(grid.best_score_), rel_tol=1e-5, abs_tol=1e-5)
    assert ns["grid_best_params"] == dict(grid.best_params_)
    assert ns["grid_n_candidates"] == 24
    gt = ns["grid_time"]
    assert isinstance(gt, (int, float)) and math.isfinite(gt) and 0.0 <= gt < 30.0
