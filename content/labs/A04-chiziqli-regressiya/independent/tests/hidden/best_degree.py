def test_best_degree_qiymat(ns, params):
    import math
    import mlab
    from sklearn.linear_model import LinearRegression
    from sklearn.model_selection import train_test_split
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import PolynomialFeatures, StandardScaler
    df = mlab.load(params["dataset"])
    X, y = df[params["features"]], df[params["target"]]
    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=params["test_size"], random_state=params["seed"])
    scores = {}
    for d in range(1, 6):
        pipe = make_pipeline(StandardScaler(), PolynomialFeatures(degree=d), LinearRegression()).fit(X_tr, y_tr)
        scores[d] = float(pipe.score(X_te, y_te))
    ref_best = max(scores, key=lambda k: scores[k])
    assert ns["best_degree"] == ref_best
    assert math.isclose(ns["best_test_r2"], scores[ref_best], rel_tol=1e-5, abs_tol=1e-5)
