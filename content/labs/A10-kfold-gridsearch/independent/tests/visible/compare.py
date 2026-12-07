def test_taqqoslash_va_xulosa_shakli(ns, params):
    diff = ns.get("score_diff")
    assert isinstance(diff, (int, float)) and diff >= -1e-9, (
        "`score_diff` (grid - rand) 0 dan kichik bo'lmasligi kerak"
    )
    sp = ns.get("speedup")
    assert isinstance(sp, (int, float)) and sp > 0.0, "`speedup` musbat son bo'lishi kerak"
    c_text = ns.get("conclusion")
    assert isinstance(c_text, str) and len(c_text.strip()) >= 20, (
        "`conclusion` kamida 20 belgili xulosa matni bo'lishi kerak"
    )
