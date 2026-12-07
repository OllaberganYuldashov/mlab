def test_classify_qiymatlar(ns, params):
    import math

    import mlab
    import numpy as np
    from scipy.signal import correlate2d
    from sklearn.linear_model import LogisticRegression
    from sklearn.model_selection import train_test_split
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    df = mlab.load("digits")
    images = df.drop(columns=["digit"]).to_numpy().reshape(-1, 8, 8)
    y = df["digit"]
    kernels = [
        np.array(params["kernel"]),
        np.array([[-1, -2, -1], [0, 0, 0], [1, 2, 1]]),
        np.array([[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]]),
    ]

    def extract(img, ks):
        return np.concatenate(
            [
                np.maximum(correlate2d(img, k, mode="valid"), 0)
                .reshape(3, 2, 3, 2)
                .max(axis=(1, 3))
                .ravel()
                for k in ks
            ]
        )

    f_multi = np.array([extract(img, kernels) for img in images])
    f_single = f_multi[:, :9]

    fm_tr, fm_te, y_tr, y_te = train_test_split(
        f_multi, y, test_size=params["test_size"], random_state=params["seed"], stratify=y
    )
    fs_tr, fs_te, _, _ = train_test_split(
        f_single, y, test_size=params["test_size"], random_state=params["seed"], stratify=y
    )

    ref_multi = float(
        make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000)).fit(fm_tr, y_tr).score(fm_te, y_te)
    )
    ref_single = float(
        make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000)).fit(fs_tr, y_tr).score(fs_te, y_te)
    )

    assert math.isclose(float(ns["acc_multi"]), ref_multi, abs_tol=1e-6)
    assert math.isclose(float(ns["acc_single"]), ref_single, abs_tol=1e-6)
    assert float(ns["acc_multi"]) >= float(ns["acc_single"])
    text = ns["conclusion"]
    assert isinstance(text, str) and len(text.strip()) >= 20 and len(text.strip().split()) >= 4
