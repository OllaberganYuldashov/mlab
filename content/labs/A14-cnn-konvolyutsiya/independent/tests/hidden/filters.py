def test_filters_qiymatlar(ns, params):
    import mlab
    import numpy as np
    from scipy.signal import correlate2d

    df = mlab.load("digits")
    images = df.drop(columns=["digit"]).to_numpy().reshape(-1, 8, 8)
    img = images[params["image"]]
    kernels = [
        np.array(params["kernel"]),
        np.array([[-1, -2, -1], [0, 0, 0], [1, 2, 1]]),
        np.array([[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]]),
    ]
    ref_fmaps = np.stack([np.maximum(correlate2d(img, k, mode="valid"), 0) for k in kernels])
    ref_pooled = np.stack([fm.reshape(3, 2, 3, 2).max(axis=(1, 3)) for fm in ref_fmaps])

    assert np.allclose(np.asarray(ns["fmaps"]), ref_fmaps, atol=1e-7)
    assert np.allclose(np.asarray(ns["pooled_maps"]), ref_pooled, atol=1e-7)
