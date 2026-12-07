def test_predict_tuzilma(ns, params):
    assert "model" in ns, "`model` yaratilmagan"
    assert "predict_one" in ns and callable(ns["predict_one"]), "`predict_one` funksiyasi yo'q"
    assert "sample_pred" in ns, "`sample_pred` hisoblanmagan"
    label, conf = ns["sample_pred"]
    assert isinstance(label, str) and label
    assert isinstance(conf, float) and 0.0 <= conf <= 1.0
