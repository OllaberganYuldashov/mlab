def test_grid_natija_shakli(ns, params):
    keys = {
        "kneighborsclassifier__n_neighbors",
        "kneighborsclassifier__weights",
        "kneighborsclassifier__p",
    }
    score = ns.get("grid_best_score")
    assert isinstance(score, (int, float)) and 0.0 < score <= 1.0, (
        "`grid_best_score` (0, 1] oralig'ida bo'lishi kerak"
    )
    bp = ns.get("grid_best_params")
    assert isinstance(bp, dict) and set(bp.keys()) == keys, (
        "`grid_best_params` da 3 ta giperparametr kaliti bo'lishi kerak"
    )
    assert ns.get("grid_n_candidates") == 24, "`grid_n_candidates` 24 bo'lishi kerak"
    gt = ns.get("grid_time")
    assert isinstance(gt, (int, float)) and gt >= 0.0, "`grid_time` manfiy bo'lmasligi kerak"
