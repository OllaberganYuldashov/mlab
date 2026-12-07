def test_knn_va_daraxt_qiymatlari(ns, params):
    import math
    import mlab
    from sklearn.model_selection import train_test_split
    from sklearn.neighbors import KNeighborsClassifier
    from sklearn.preprocessing import StandardScaler
    from sklearn.tree import DecisionTreeClassifier

    df = mlab.load(params["dataset"])
    X = df.drop(columns=[params["target"]])
    y = df[params["target"]]
    X_tr, X_te, y_tr, y_te = train_test_split(
        X, y, test_size=0.3, random_state=params["seed"], stratify=y
    )
    sc = StandardScaler().fit(X_tr)
    X_tr_s, X_te_s = sc.transform(X_tr), sc.transform(X_te)

    for kv in (1, 3, 5, 7, 9, 11, 15):
        m = KNeighborsClassifier(n_neighbors=kv).fit(X_tr_s, y_tr)
        assert math.isclose(ns["knn_train"][kv], m.score(X_tr_s, y_tr), rel_tol=1e-5, abs_tol=1e-5)
        assert math.isclose(ns["knn_test"][kv], m.score(X_te_s, y_te), rel_tol=1e-5, abs_tol=1e-5)

    for depth in (1, 2, 3, 4, 5, 6, 8):
        t = DecisionTreeClassifier(max_depth=depth, random_state=params["seed"]).fit(X_tr, y_tr)
        assert math.isclose(ns["tree_train"][depth], t.score(X_tr, y_tr), rel_tol=1e-5, abs_tol=1e-5)
        assert math.isclose(ns["tree_test"][depth], t.score(X_te, y_te), rel_tol=1e-5, abs_tol=1e-5)
