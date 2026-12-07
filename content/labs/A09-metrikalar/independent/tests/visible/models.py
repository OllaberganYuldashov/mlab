def test_metrikalar_diapazoni(ns, params):
    for name in ("plain_acc", "plain_f1", "plain_auc", "bal_acc", "bal_f1", "bal_auc"):
        val = ns.get(name)
        assert isinstance(val, (int, float)) and 0.0 <= val <= 1.0, (
            f"`{name}` 0..1 oralig'idagi son bo'lishi kerak"
        )
