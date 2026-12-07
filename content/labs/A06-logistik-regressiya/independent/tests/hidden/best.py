def test_eng_yaxshi_chegara_aniq(ns, params):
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
    scores = {
        t: float(accuracy_score(y_te, (proba >= t).astype(int))) for t in (0.3, 0.5, 0.7)
    }
    expected = max((0.3, 0.5, 0.7), key=lambda t: scores[t])
    assert ns["best_threshold"] == expected
