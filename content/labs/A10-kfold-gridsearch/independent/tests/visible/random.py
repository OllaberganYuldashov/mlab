def test_random_natija_shakli(ns, params):
    keys = {
        "kneighborsclassifier__n_neighbors",
        "kneighborsclassifier__weights",
        "kneighborsclassifier__p",
    }
    score = ns.get("rand_best_score")
    assert isinstance(score, (int, float)) and 0.0 < score <= 1.0, (
        "`rand_best_score` (0, 1] oralig'ida bo'lishi kerak"
    )
    bp = ns.get("rand_best_params")
    assert isinstance(bp, dict) and set(bp.keys()) == keys, (
        "`rand_best_params` da 3 ta giperparametr kaliti bo'lishi kerak"
    )
    assert ns.get("rand_n_candidates") == 10, "`rand_n_candidates` 10 bo'lishi kerak"
    rt = ns.get("rand_time")
    assert isinstance(rt, (int, float)) and rt >= 0.0, "`rand_time` manfiy bo'lmasligi kerak"
