def test_predict_qiymat_va_tekshiruv(ns, params):
    import math

    import mlab
    from sklearn.linear_model import LogisticRegression
    from sklearn.model_selection import train_test_split
    from sklearn.neighbors import KNeighborsClassifier
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    from sklearn.tree import DecisionTreeClassifier

    df = mlab.load(params["dataset"])
    X = df.drop(columns=[params["target"]])
    y = df[params["target"]]
    X_train, _, y_train, _ = train_test_split(
        X, y, test_size=params["test_size"], random_state=params["seed"], stratify=y
    )

    estimators = dict(
        logreg=LogisticRegression(max_iter=1000),
        knn=KNeighborsClassifier(n_neighbors=5),
        tree=DecisionTreeClassifier(max_depth=4, random_state=0),
    )
    ref = make_pipeline(StandardScaler(), estimators[params["kind"]]).fit(X_train, y_train)
    predict_one = ns["predict_one"]

    for i in (params["sample"], 0, len(X) - 1):
        proba = ref.predict_proba(X.iloc[[i]])[0]
        label, conf = predict_one(X.iloc[i].to_dict())
        assert label == str(ref.classes_[proba.argmax()])
        assert math.isclose(float(conf), float(proba.max()), rel_tol=1e-9)

    sample_label, sample_conf = ns["sample_pred"]
    sample_proba = ref.predict_proba(X.iloc[[params["sample"]]])[0]
    assert sample_label == str(ref.classes_[sample_proba.argmax()])
    assert math.isclose(float(sample_conf), float(sample_proba.max()), rel_tol=1e-9)

    # Yetishmayotgan ustun -> ValueError
    valid_row = X.iloc[0].to_dict()
    first_col = X.columns[0]
    missing_row = {k: v for k, v in valid_row.items() if k != first_col}
    for bad in (
        missing_row,
        {**valid_row, first_col: "not-a-number"},
        {**valid_row, first_col: None},
        {**valid_row, first_col: True},
        {**valid_row, first_col: float("nan")},
        "not-a-dict",
    ):
        raised = False
        try:
            predict_one(bad)
        except ValueError:
            raised = True
        assert raised, f"Noto'g'ri kiritishda ValueError chiqmadi: {bad!r}"
