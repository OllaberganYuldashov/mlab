def test_chegara_qiymatlar_aniq(ns, params):
    import math
    import mlab
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import accuracy_score
    from sklearn.model_selection import train_test_split
    from sklearn.preprocessing import StandardScaler

    df = mlab.load(params["dataset"])
    classes = sorted(df[params["target"]].unique())[:2]
    sub = df[df[params["target"]].isin(classes)].copy()
    y = (sub[params["target"]] == classes[1]).astype(int)
    feat_cols = list(sub.drop(columns=[params["target"]]).select_dtypes("number").columns[:2])
    X = sub[feat_cols]
    X_tr, X_te, y_tr, y_te = train_test_split(
        X, y, test_size=0.3, random_state=params["seed"], stratify=y
    )
    sc = StandardScaler().fit(X_tr)
    model = LogisticRegression(C=params["c"], max_iter=1000).fit(sc.transform(X_tr), y_tr)
    proba = model.predict_proba(sc.transform(X_te))[:, 1]
    pos = ns["pos_counts"]
    acc = ns["acc_by_threshold"]
    for t in (0.3, 0.5, 0.7):
        preds = (proba >= t).astype(int)
        assert pos[t] == int(preds.sum())
        assert math.isclose(acc[t], float(accuracy_score(y_te, preds)), rel_tol=1e-5, abs_tol=1e-5)
