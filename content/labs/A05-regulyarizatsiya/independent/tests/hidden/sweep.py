def test_ridge_va_lasso_qiymatlar(ns, params):
    import math
    import mlab
    from sklearn.linear_model import Lasso, Ridge
    from sklearn.model_selection import train_test_split
    from sklearn.preprocessing import StandardScaler
    df = mlab.load(params["dataset"])
    X = df.drop(columns=[params["target"]]).select_dtypes("number")
    y = df[params["target"]]
    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.3, random_state=params["seed"])
    sc = StandardScaler().fit(X_tr)
    X_tr_s, X_te_s = sc.transform(X_tr), sc.transform(X_te)
    for a in (0.01, 0.1, 1.0, 10.0, 100.0):
        r = Ridge(alpha=a).fit(X_tr_s, y_tr)
        l = Lasso(alpha=a, max_iter=5000).fit(X_tr_s, y_tr)
        assert math.isclose(ns["ridge_scores"][a], r.score(X_te_s, y_te), rel_tol=1e-4, abs_tol=1e-4)
        assert math.isclose(ns["lasso_scores"][a], l.score(X_te_s, y_te), rel_tol=1e-4, abs_tol=1e-4)
        assert ns["lasso_zeros"][a] == int((l.coef_ == 0).sum())
