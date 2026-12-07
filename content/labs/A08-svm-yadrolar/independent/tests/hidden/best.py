def test_eng_yaxshi_yadrolar_aniq(ns, params):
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

    order = ("linear", "rbf", "poly")
    accs = {}
    supports = {}
    for krn in order:
        clf = SVC(kernel=krn, C=params["c"], degree=3, gamma="scale").fit(X_tr_s, y_tr)
        accs[krn] = float(clf.score(X_te_s, y_te))
        supports[krn] = int(clf.n_support_.sum())

    assert ns["best_kernel"] == max(order, key=lambda k: accs[k])
    assert ns["fewest_support_kernel"] == min(order, key=lambda k: supports[k])
