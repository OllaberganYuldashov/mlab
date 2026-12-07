def test_yadro_qiymatlar_aniq(ns, params):
    import math
    import mlab
    from sklearn.model_selection import train_test_split
    from sklearn.preprocessing import StandardScaler
    from sklearn.svm import SVC

    df = mlab.load(params["dataset"])
    X = df.drop(columns=[params["target"]])
    y = df[params["target"]]
    X_tr, X_te, y_tr, y_te = train_test_split(
        X, y, test_size=0.3, random_state=params["seed"], stratify=y
    )
    sc = StandardScaler().fit(X_tr)
    X_tr_s, X_te_s = sc.transform(X_tr), sc.transform(X_te)

    for krn in ("linear", "rbf", "poly"):
        clf = SVC(kernel=krn, C=params["c"], degree=3, gamma="scale").fit(X_tr_s, y_tr)
        assert math.isclose(
            ns["acc_by_kernel"][krn], float(clf.score(X_te_s, y_te)), rel_tol=1e-5, abs_tol=1e-5
        )
        assert ns["support_by_kernel"][krn] == int(clf.n_support_.sum())
        elapsed = ns["time_by_kernel"][krn]
        assert isinstance(elapsed, (int, float)) and math.isfinite(elapsed) and 0.0 <= elapsed < 30.0
