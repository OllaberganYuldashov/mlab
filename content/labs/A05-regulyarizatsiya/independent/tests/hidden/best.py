def test_best_alpha_qiymatlar(ns, params):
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
    alphas = [0.01, 0.1, 1.0, 10.0, 100.0]
    r_scores = {a: float(Ridge(alpha=a).fit(X_tr_s, y_tr).score(X_te_s, y_te)) for a in alphas}
    l_scores = {a: float(Lasso(alpha=a, max_iter=5000).fit(X_tr_s, y_tr).score(X_te_s, y_te)) for a in alphas}
    assert ns["best_ridge_alpha"] == max(r_scores, key=lambda k: r_scores[k])
    assert ns["best_lasso_alpha"] == max(l_scores, key=lambda k: l_scores[k])
