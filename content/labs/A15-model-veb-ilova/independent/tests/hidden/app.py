def test_app_ast_tekshiruv(ns, params):
    import ast

    code = ns["app_code"]
    assert isinstance(code, str) and code.startswith("# app.py")
    tree = ast.parse(code)

    st_aliases = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name == "streamlit":
                    st_aliases.add(alias.asname or alias.name)
        elif isinstance(node, ast.ImportFrom) and node.module == "streamlit":
            st_aliases.add("streamlit")
    assert st_aliases, "`streamlit` import qilinmagan"

    st_calls = set()
    func_calls = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name):
                if node.func.value.id in st_aliases:
                    st_calls.add(node.func.attr)
                func_calls.add(node.func.attr)
            elif isinstance(node.func, ast.Name):
                func_calls.add(node.func.id)

    for required in ("number_input", "button", "metric"):
        assert required in st_calls, f"`st.{required}(...)` chaqiruvi AST da topilmadi"
    assert "predict_one" in func_calls, "`predict_one(...)` chaqiruvi AST da topilmadi"
