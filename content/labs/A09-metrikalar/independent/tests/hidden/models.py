def test_modellar_metrikalari_aniq(ns, params):
    import math
    import mlab
    import pandas as pd
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import f1_score, roc_auc_score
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
    X_tr_s, X_te_s = sc.transform(X_tr), sc.transform(X_te)

    plain = LogisticRegression(max_iter=1000).fit(X_tr_s, y_tr)
    bal = LogisticRegression(class_weight="balanced", max_iter=1000).fit(X_tr_s, y_tr)

    expected = {
        "plain_acc": float(plain.score(X_te_s, y_te)),
        "plain_f1": float(f1_score(y_te, plain.predict(X_te_s), zero_division=0)),
        "plain_auc": float(roc_auc_score(y_te, plain.predict_proba(X_te_s)[:, 1])),
        "bal_acc": float(bal.score(X_te_s, y_te)),
        "bal_f1": float(f1_score(y_te, bal.predict(X_te_s), zero_division=0)),
        "bal_auc": float(roc_auc_score(y_te, bal.predict_proba(X_te_s)[:, 1])),
    }
    for key, exp in expected.items():
        assert math.isclose(ns[key], exp, rel_tol=1e-5, abs_tol=1e-5)
