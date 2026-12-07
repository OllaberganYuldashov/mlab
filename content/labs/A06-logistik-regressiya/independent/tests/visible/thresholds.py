def test_chegara_lugatlar_shakli(ns, params):
    expected = {0.3, 0.5, 0.7}
    pos = ns.get("pos_counts")
    acc = ns.get("acc_by_threshold")
    assert isinstance(pos, dict) and set(pos.keys()) == expected, (
        "`pos_counts` kalitlari [0.3, 0.5, 0.7] bo'lishi kerak"
    )
    assert isinstance(acc, dict) and set(acc.keys()) == expected, (
        "`acc_by_threshold` kalitlari [0.3, 0.5, 0.7] bo'lishi kerak"
    )
    assert pos[0.3] >= pos[0.5] >= pos[0.7], (
        "Chegara oshganda musbat bashoratlar soni kamayishi (yoki teng qolishi) kerak"
    )
    for t in expected:
        assert isinstance(pos[t], int) and not isinstance(pos[t], bool)
        assert isinstance(acc[t], (int, float)) and 0.0 <= acc[t] <= 1.0
