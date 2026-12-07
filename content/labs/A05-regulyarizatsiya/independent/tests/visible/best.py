def test_best_alpha_tiplari(ns, params):
    allowed = {0.01, 0.1, 1.0, 10.0, 100.0}
    assert ns.get("best_ridge_alpha") in allowed, "`best_ridge_alpha` alphas ro'yxatidan bo'lishi kerak"
    assert ns.get("best_lasso_alpha") in allowed, "`best_lasso_alpha` alphas ro'yxatidan bo'lishi kerak"
