def test_nobalans_va_dummy_shakli(ns, params):
    import math

    rate = ns.get("imb_pos_rate")
    assert isinstance(rate, (int, float)) and 0.05 <= rate <= 0.15, (
        "`imb_pos_rate` taxminan 0.10 (0.05..0.15) bo'lishi kerak"
    )
    d_acc = ns.get("dummy_acc")
    assert isinstance(d_acc, (int, float)) and d_acc >= 0.85, (
        "Nobalans datasetda `dummy_acc` 0.85 dan yuqori bo'lishi kerak"
    )
    d_auc = ns.get("dummy_auc")
    assert isinstance(d_auc, (int, float)) and math.isclose(d_auc, 0.5, abs_tol=1e-6), (
        "Dummy model uchun `dummy_auc` 0.5 bo'lishi kerak"
    )
