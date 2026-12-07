def test_app_tuzilma(ns, params):
    import ast

    assert "app_code" in ns and isinstance(ns["app_code"], str), "`app_code` matni yo'q"
    code = ns["app_code"]
    assert code.startswith("# app.py"), "`app_code` `# app.py` bilan boshlanishi kerak"
    ast.parse(code)
    for token in ("st.number_input", "st.button", "st.metric", "predict_one"):
        assert token in code, f"`app_code` ichida `{token}` yo'q"
