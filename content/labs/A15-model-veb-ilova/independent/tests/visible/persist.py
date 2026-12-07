def test_persist_tuzilma(ns, params):
    assert "blob" in ns and isinstance(ns["blob"], bytes | bytearray) and len(ns["blob"]) > 0
    assert "restored" in ns, "`restored` yuklanmagan"
    assert ns.get("same") is True, "`same` True bo'lishi kerak"
    assert "restored_acc" in ns and isinstance(ns["restored_acc"], float)
    assert 0.0 <= ns["restored_acc"] <= 1.0
