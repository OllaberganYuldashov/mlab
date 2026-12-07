def test_nobalans_va_dummy_aniq(ns, params):
    import math
    import mlab
    import pandas as pd
    from sklearn.dummy import DummyClassifier
    from sklearn.metrics import roc_auc_score
    from sklearn.model_selection import train_test_split
    from sklearn.preprocessing import StandardScaler

    df = mlab.load(params["dataset"])
    neg_df = df[df[params["target"]] != params["positive"]]
    pos_df = df[df[params["target"]] == params["positive"]]
    n_pos = max(10, round(len(neg_df) / 9))
    pos_sub = pos_df.sample(n=n_pos, random_state=params["seed"])
    imb_df = pd.concat([neg_df, pos_sub], ignore_index=True)
    X = imb_df.drop(columns=[params["target"]])
    y = (imb_df[params["target"]] == params["positive"]).astype(int)
    X_tr, X_te, y_tr, y_te = train_test_split(
        X, y, test_size=0.3, random_state=params["seed"], stratify=y
    )
    sc = StandardScaler().fit(X_tr)
    dummy = DummyClassifier(strategy="most_frequent").fit(sc.transform(X_tr), y_tr)
    exp_acc = float(dummy.score(sc.transform(X_te), y_te))
    exp_auc = float(roc_auc_score(y_te, dummy.predict_proba(sc.transform(X_te))[:, 1]))

    assert math.isclose(ns["imb_pos_rate"], float(y.mean()), rel_tol=1e-5, abs_tol=1e-5)
    assert math.isclose(ns["dummy_acc"], exp_acc, rel_tol=1e-5, abs_tol=1e-5)
    assert math.isclose(ns["dummy_auc"], exp_auc, rel_tol=1e-5, abs_tol=1e-5)
