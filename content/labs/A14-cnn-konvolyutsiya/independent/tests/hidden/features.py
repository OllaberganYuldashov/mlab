def test_features_qiymatlar(ns, params):
    import mlab
    import numpy as np
    from scipy.signal import correlate2d

    df = mlab.load("digits")
    images = df.drop(columns=["digit"]).to_numpy().reshape(-1, 8, 8)
    kernels = [
        np.array(params["kernel"]),
        np.array([[-1, -2, -1], [0, 0, 0], [1, 2, 1]]),
        np.array([[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]]),
    ]

    fm = np.asarray(ns["F_multi"])
    fs = np.asarray(ns["F_single"])
    assert fm.shape == (len(images), 27)
    assert fs.shape == (len(images), 9)

    for idx in (0, params["image"], len(images) - 1):
        img = images[idx]
        parts = [
            np.maximum(correlate2d(img, k, mode="valid"), 0).reshape(3, 2, 3, 2).max(axis=(1, 3)).ravel()
            for k in kernels
        ]
        assert np.allclose(fm[idx], np.concatenate(parts), atol=1e-7)
        assert np.allclose(fs[idx], parts[0], atol=1e-7)
