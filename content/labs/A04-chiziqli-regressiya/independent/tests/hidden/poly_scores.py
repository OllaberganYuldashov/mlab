def test_poly_r2_qiymatlar(ns, params):
    import math
    import mlab
    from sklearn.linear_model import LinearRegression
    from sklearn.model_selection import train_test_split
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import PolynomialFeatures, StandardScaler
    df = mlab.load(params["dataset"])
    X, y = df[params["features"]], df[params["target"]]
    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=params["test_size"], random_state=params["seed"])
    for d in range(1, 6):
        pipe = make_pipeline(StandardScaler(), PolynomialFeatures(degree=d), LinearRegression()).fit(X_tr, y_tr)
        assert math.isclose(ns["train_r2"][d], pipe.score(X_tr, y_tr), rel_tol=1e-5, abs_tol=1e-5)
        assert math.isclose(ns["test_r2"][d], pipe.score(X_te, y_te), rel_tol=1e-5, abs_tol=1e-5)
