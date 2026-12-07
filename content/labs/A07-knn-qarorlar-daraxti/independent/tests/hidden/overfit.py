def test_eng_yaxshi_va_farq_aniq(ns, params):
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

    k_vals = (1, 3, 5, 7, 9, 11, 15)
    d_vals = (1, 2, 3, 4, 5, 6, 8)
    kt = {}
    kte = {}
    for kv in k_vals:
        m = KNeighborsClassifier(n_neighbors=kv).fit(X_tr_s, y_tr)
        kt[kv] = float(m.score(X_tr_s, y_tr))
        kte[kv] = float(m.score(X_te_s, y_te))
    tt = {}
    tte = {}
    for depth in d_vals:
        t = DecisionTreeClassifier(max_depth=depth, random_state=params["seed"]).fit(X_tr, y_tr)
        tt[depth] = float(t.score(X_tr, y_tr))
        tte[depth] = float(t.score(X_te, y_te))

    assert ns["best_k"] == max(k_vals, key=lambda kv: kte[kv])
    assert ns["best_depth"] == max(d_vals, key=lambda d: tte[d])
    assert math.isclose(
        ns["knn_gap"], kt[params["k"]] - kte[params["k"]], rel_tol=1e-5, abs_tol=1e-5
    )
    assert math.isclose(
        ns["tree_gap"],
        tt[params["max_depth"]] - tte[params["max_depth"]],
        rel_tol=1e-5,
        abs_tol=1e-5,
    )
