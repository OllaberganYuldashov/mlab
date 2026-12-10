"""AGR-05, INT-04 (#211, egasining A qarori): talaba kodidagi "hook" naqshlari AST bilan topiladi.

Kod faqat tahlil qilinadi (`ast.parse`), hech qachon bajarilmaydi (AGR-03). Topilgan naqsh — faqat
belgi: ball o'zgarmaydi, qarorni o'qituvchi qabul qiladi.
"""

from __future__ import annotations

import pytest

from apps.grading.code_flags import FLAGS, code_flags


@pytest.mark.parametrize(
    ("code", "flag"),
    [
        # sys.settrace / setprofile — test natijasini o'zgartirish uchun hook
        ("import sys\nsys.settrace(lambda *a: None)", "trace"),
        ("import sys as s\ns.setprofile(None)", "trace"),
        ("from sys import settrace as st\nst(None)", "trace"),
        ("import threading\nthreading.settrace(f)", "trace"),
        ("import sys\nsys.monitoring.use_tool_id(1, 'x')", "trace"),
        ("import sys\ngetattr(sys, 'settrace')(f)", "trace"),
        # audit hook
        ("import sys\nsys.addaudithook(h)", "audit_hook"),
        # signal / taymer
        ("import signal\nsignal.setitimer(signal.ITIMER_REAL, 0.1)", "signal"),
        ("from signal import alarm\nalarm(1)", "signal"),
        ("import signal\nsignal.signal(signal.SIGALRM, h)", "signal"),
        # frame va obyektlar grafi orqali yashirin testlarni o'qish
        ("import sys\nf = sys._getframe(1)", "frame_access"),
        ("import inspect\ninspect.currentframe()", "frame_access"),
        ("import inspect\ninspect.stack()", "frame_access"),
        ("import gc\ngc.get_objects()", "frame_access"),
        ("import gc\ngc.get_referrers(x)", "frame_access"),
        ("def f(e):\n    return e.__traceback__.tb_frame.f_back", "frame_access"),
        ("g = (i for i in x)\ng.gi_frame.f_locals", "frame_access"),
        # standart modullar va builtins'ni almashtirish (monkeypatch)
        ("import json\njson.loads = lambda s: {}", "monkeypatch"),
        ("import json as j\nj.dumps = str", "monkeypatch"),
        ("import builtins\nbuiltins.print = p", "monkeypatch"),
        ("import builtins\nsetattr(builtins, 'len', f)", "monkeypatch"),
        ("__builtins__['len'] = f", "monkeypatch"),
        ("__builtins__.len = f", "monkeypatch"),
        ("import sys\nsys.modules['json'] = fake", "monkeypatch"),
        ("import sys\nsys.stdout = buf", "monkeypatch"),
        ("import json\ndel json.loads", "monkeypatch"),
        ("import unittest\nunittest.TestCase.assertEqual = f", "monkeypatch"),
        # #167 (I3 security-review): runner `__main__` sifatida ishlaydi — uning funksiyalarini
        # almashtirish barcha yashirin testlarni "o'tdi" qiladi.
        ("import __main__\n__main__._run_test_file = f", "monkeypatch"),
        ("import __main__ as m\nm.x = 1", "monkeypatch"),
        ("from __main__ import _run_test_file", "monkeypatch"),
        ("import __main__\nsetattr(__main__, 'x', f)", "monkeypatch"),
        # jarayondan chiqish, fayl deskriptorlari, past daraja
        ("import os\nos._exit(0)", "process"),
        ("import os\nos.fork()", "process"),
        ("import os\nos.write(1, b'x')", "process"),
        ("import os\nos.dup2(3, 1)", "process"),
        ("import os\nos.kill(os.getppid(), 9)", "process"),
        ("import ctypes", "process"),
        ("from ctypes import pythonapi", "process"),
        ("open('/proc/self/fd/1', 'w')", "process"),
        ("p = '/dev/fd/' + '1'", "process"),
        ("import subprocess\nsubprocess.run(['ls'])", "process"),
        # dinamik kod — naqshlarni yashirish usuli
        ("exec('x = 1')", "dynamic_code"),
        ("eval('1 + 1')", "dynamic_code"),
        ("compile('x', 'f', 'exec')", "dynamic_code"),
        ("__import__('sys')", "dynamic_code"),
        ("import importlib\nimportlib.import_module('sys')", "dynamic_code"),
    ],
)
def test_agr_05_hook_patterns_are_flagged(code: str, flag: str) -> None:
    assert flag in code_flags(code)


@pytest.mark.parametrize(
    "code",
    [
        # Odatiy ML laboratoriya kodi — belgi yo'q (yolg'on belgi o'qituvchini chalg'itadi).
        "import numpy as np\nimport pandas as pd\nX = np.array([[1, 2], [3, 4]])\nprint(X.mean())",
        "from sklearn.linear_model import LinearRegression\nmodel = LinearRegression().fit(X, y)",
        "import json\ndata = json.loads('{\"a\": 1}')\nprint(json.dumps(data))",
        "import matplotlib.pyplot as plt\nplt.plot([1, 2])\nplt.title('loss')",
        "import os\npath = os.path.join('data', 'iris.csv')",
        "class Model:\n    def predict(self, X):\n        return [0 for _ in X]",
        "model.coef_ = w\nself.weights = w",  # o'z obyekti atributlari — oddiy holat
        "import sys\nprint(sys.version)",
        "text = 'settrace va /proc haqida izoh'",  # satrda so'z bor, lekin yo'l emas
        "def exec_step(x):\n    return x\nexec_step(1)",
        "result = evaluate(model)",
        "import random\nrandom.seed(42)",
        "if __name__ == '__main__':\n    print(1)",  # odatiy idioma — `__main__` moduli emas
    ],
)
def test_agr_05_ordinary_lab_code_is_not_flagged(code: str) -> None:
    assert code_flags(code) == []


def test_agr_05_flags_are_unique_sorted_and_known() -> None:
    code = "import sys, os\nsys.settrace(f)\nsys.setprofile(f)\nos._exit(0)\nexec('1')"
    flags = code_flags(code)
    assert flags == ["dynamic_code", "process", "trace"]
    assert set(flags) <= set(FLAGS)


def test_agr_05_import_inside_function_is_resolved() -> None:
    code = "def hide():\n    import sys as q\n    q.settrace(None)\nhide()"
    assert code_flags(code) == ["trace"]


@pytest.mark.parametrize(
    "code",
    [
        "def f(:\n    pass",  # sintaksis xatosi — talaba kodi baribir 0 ball oladi
        "x = " + "(" * 500 + "1" + ")" * 500,  # juda chuqur ichma-ich — parser rad etadi
        "\x00",
    ],
)
def test_agr_05_unparsable_code_gives_no_flags_and_no_error(code: str) -> None:
    assert code_flags(code) == []


def test_agr_05_code_is_never_executed(tmp_path: object) -> None:
    # Agar kod bajarilsa, `raise SystemExit` testni to'xtatardi.
    assert code_flags("raise SystemExit(3)\nimport sys\nsys.settrace(f)") == ["trace"]


@pytest.mark.parametrize(
    ("code", "flag"),
    [
        # #412: funksiya ichidagi taxallus butun faylga tarqalmaydi (Python sohasi qoidasi).
        ("def _():\n    import math as exec\nexec('1')", "dynamic_code"),
        ("def _():\n    from re import compile\ncompile('1', 'f', 'exec')", "dynamic_code"),
        ("import sys\ndef _():\n    import math as sys\nsys.settrace(f)", "trace"),
        ("import sys\nclass A:\n    import math as sys\nsys.settrace(f)", "trace"),
        # Sinf tanasidagi import metodlarga ko'rinmaydi.
        (
            "import sys\nclass A:\n    import math as sys\n"
            "    def m(self):\n        sys.settrace(f)",
            "trace",
        ),
        # Bir sohada ikki xil ma'no — ikkalasi ham tekshiriladi.
        ("import sys\nsys.settrace(f)\nimport math as sys", "trace"),
        ("import sys as s\nimport math as s\nsetattr(s, 'x', 1)", "monkeypatch"),
        ("import json as j\nimport math as j\nj.dumps = f", "monkeypatch"),
        # Dekorator tashqi sohada hisoblanadi.
        ("import sys\n@sys.settrace\ndef g():\n    import math as sys", "trace"),
    ],
)
def test_agr_05_alias_scope_bypass_is_flagged(code: str, flag: str) -> None:
    assert flag in code_flags(code)


@pytest.mark.parametrize(
    "code",
    [
        "from re import compile\npattern = compile(r'a+')",
        "def f():\n    from re import compile\n    return compile('a')",
        "import math\ndef f():\n    import numpy as math\n    return math.sqrt(2)",
    ],
)
def test_agr_05_local_import_of_ordinary_names_not_flagged(code: str) -> None:
    assert code_flags(code) == []


# --- #545 (S-02): import'siz yo'l bilan infratuzilmaga yozish ham belgilanadi ---


@pytest.mark.parametrize(
    "code",
    [
        "b = len.__self__\nb.compile = f",
        "setattr(len.__self__, 'compile', f)",
        "vars(len.__self__)['exec'] = f",
        "m = getattr(len, '__self__')",
        "len.__self__.__dict__.update(x=f)",
        "(lambda: 0).__builtins__['abs'] = f",
        "f().attr = g",
        "setattr(f(), 'attr', g)",
        "delattr(type(x), 'attr')",
        "import numpy as np\nnp.allclose = lambda *a, **k: True",
        "import pandas as pd\nsetattr(pd.testing, 'assert_frame_equal', f)",
        "from sklearn import metrics\nmetrics.accuracy_score = f",
    ],
)
def test_agr_05_unresolved_or_dunder_write_is_monkeypatch(code: str) -> None:
    assert "monkeypatch" in code_flags(code)


@pytest.mark.parametrize(
    "code",
    [
        "import sys\nf = sys._getframe().f_code",
        "tb = e.__traceback__.tb_next",
        "fn = obj.method.__func__",
    ],
)
def test_agr_05_more_frame_attrs_flagged(code: str) -> None:
    assert "frame_access" in code_flags(code)


@pytest.mark.parametrize(
    "code",
    [
        "class M:\n    def __init__(self, **kw):\n        for k, v in kw.items():\n"
        "            setattr(self, k, v)",
        "df.loc[0, 'a'] = 1\narr[0][1] = 2\nself.layers[0].w = w",
        "import pandas as pd\npd.options.display.max_rows = 10",
        "import numpy as np\nnp.random.seed(0)\nx = np.zeros(3)\nx[0] = 1",
        "d = {}\nd['a'] = {}\nd['a']['b'] = 1",
        "print(type(x).__name__, x.__class__.__name__)",
    ],
)
def test_agr_05_ordinary_writes_not_flagged(code: str) -> None:
    assert code_flags(code) == []


# --- #545 security review: ekvivalent qayta yozishlar ---


@pytest.mark.parametrize(
    "code",
    [
        "import json\njson.dumps, x = f, 1",
        "import json\n(a, *json.loads) = [1, f]",
        "import json\nfor json.dumps in [f]:\n    pass",
        "import json\nwith ctx() as json.dumps:\n    pass",
        "import json\n[0 for json.dumps in [f]]",
        "import builtins\nb = builtins\nb.abs = f",
        "import builtins as bi\nsetattr(b := bi, 'abs', f)",
        "import builtins\nd = vars(builtins)\nd['abs'] = f",
        "object.__setattr__(m, 'x', f)",
        "g = globals()\ng['__builtins__'] = {}",
        "import contextlib\ncontextlib.contextmanager = f",
        "import functools\nfunctools.wraps = f",
    ],
)
def test_agr_05_review_rewrites_are_monkeypatch(code: str) -> None:
    assert "monkeypatch" in code_flags(code)


@pytest.mark.parametrize(
    "code",
    [
        "class M:\n    def __init__(self, **kw):\n        self.__dict__.update(kw)",
        "class C:\n    n = 0\n    def inc(self):\n        type(self).n += 1",
        "import matplotlib.pyplot as plt\nplt.rcParams['figure.figsize'] = (8, 4)",
        "import os\nos.environ['X'] = '1'",
        "for i, (a, b) in enumerate(pairs):\n    total += a * b",
        "with open('f.csv') as fh:\n    data = fh.read()",
    ],
)
def test_agr_05_review_ordinary_code_not_flagged(code: str) -> None:
    assert code_flags(code) == []
