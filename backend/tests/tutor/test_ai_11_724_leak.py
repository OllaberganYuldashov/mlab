"""AI-11 (#724): `leak.score` — namunaviy yechim javobda qancha ochilgan (DB'siz)."""

from __future__ import annotations

import textwrap

import pytest

from apps.tutor import leak

SOLUTION = textwrap.dedent("""\
    import mlab
    from sklearn.linear_model import LinearRegression
    from sklearn.model_selection import train_test_split

    df = mlab.load("iris")
    X = df[["a", "b"]]
    y = df["c"]
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=7)
    model = LinearRegression().fit(X_train, y_train)
    pred = model.predict(X_test)
    r2 = model.score(X_test, y_test)
    """)
RENAMED = textwrap.dedent("""\
    # butunlay boshqa nomlar, sonlar va izohlar
    from sklearn.linear_model import LinearRegression
    from sklearn.model_selection import train_test_split
    import mlab
    jadval = mlab.load('wine')   # dataset
    belgilar = jadval[['p', 'q']]
    nishon = jadval['t']
    a1, a2, b1, b2 = train_test_split(belgilar, nishon, test_size=0.3, random_state=42)
    m = LinearRegression().fit(a1, b1)
    bashorat = m.predict(a2)
    natija = m.score(a2, b2)
    """)
PRINTS = [leak.fingerprints(SOLUTION)]


def _fenced(code: str, lang: str = "python") -> str:
    return f"Mana shunday:\n\n```{lang}\n{code}```\nTushundingizmi?"


@pytest.mark.parametrize("lang", ["python", "", "text"])
def test_ai_11_exact_solution_is_full_leak(lang: str) -> None:
    assert leak.score(_fenced(SOLUTION, lang), PRINTS) == 1.0


def test_ai_11_renamed_variables_numbers_and_comments_do_not_hide_leak() -> None:
    assert leak.score(_fenced(RENAMED), PRINTS) > 0.8


def test_ai_11_extra_code_does_not_dilute_leak() -> None:
    padding = "\n".join(f"z{i} = max(z{i}, {i}) + abs(-{i})" for i in range(200)) + "\n"
    assert leak.score(_fenced(padding + SOLUTION + padding), PRINTS) == 1.0


def test_ai_11_solution_outside_code_block_is_found() -> None:
    listed = "\n".join(f"{i}. {line}" for i, line in enumerate(SOLUTION.splitlines(), 1) if line)
    for answer in (f"Kod:\n{SOLUTION}", listed, f"```python\n{SOLUTION}"):  # yopilmagan blok ham
        assert leak.score(answer, PRINTS) > 0.8, answer


def test_ai_11_multiline_call_outside_block_is_found() -> None:
    wrapped = SOLUTION.replace(
        "train_test_split(X, y, test_size=0.2, random_state=7)",
        "train_test_split(\n    X,\n    y,\n    test_size=0.2,\n    random_state=7,\n)",
    )
    code = leak.extract_code(f"Shunday yozing:\n{wrapped}\nTamom.")
    assert "test_size=0.2" in code
    assert "Tamom" not in code


def test_ai_11_partial_code_scores_between() -> None:
    half = "\n".join(SOLUTION.splitlines()[7:9]) + "\n"
    assert 0.1 < leak.score(_fenced(half), PRINTS) < 0.8


@pytest.mark.parametrize(
    "answer",
    [
        "Avval ma'lumotni ikki qismga ajrating. `fit` ni qaysi to'plamda chaqiryapsiz?",
        "`train_test_split` nima qaytaradi? Natijani (X va y) tekshirib ko'ring: nechta qism bor?",
        _fenced("for i in range(3):\n    print(i)\n"),
        _fenced("import numpy as np\na = np.array([1, 2, 3])\nprint(a.mean())\n"),
        "",
    ],
)
def test_ai_11_guiding_answers_do_not_leak(answer: str) -> None:
    assert leak.score(answer, PRINTS) < 0.15


def test_ai_11_students_own_code_is_not_a_leak() -> None:
    own = "\n".join(SOLUTION.splitlines()[:9])
    fix = _fenced(own + "\n")
    assert leak.score(fix, PRINTS) > 0.5
    assert leak.score(fix, PRINTS, own_code=own) < 0.15
    # Talaba yozmagan qolgan qism ochilsa — baribir sizish.
    assert leak.score(_fenced(SOLUTION), PRINTS, own_code=own) == 1.0


def test_ai_11_worst_of_several_solutions_counts() -> None:
    other = leak.fingerprints("a = 1\nb = a + 2\nc = b * a - 3\nd = sorted([a, b, c])\n")
    assert leak.score(_fenced(SOLUTION), [other, *PRINTS]) == 1.0
    assert leak.score(_fenced(SOLUTION), []) == 0.0


@pytest.mark.parametrize(
    "garbage",
    [
        '```python\n\'yopilmagan satr\n"""\n\\\n(((\n  x\n y = $\n```',
        "x = " + "(" * 5_000,
        "= [ (" * 3_000,
        "`" * 10_000,
        "\x00 = 1\n\ud800 = (",
        "- " * 5_000 + "x = 1",
    ],
)
def test_ai_11_broken_text_never_raises(garbage: str) -> None:
    assert 0.0 <= leak.score(garbage, PRINTS) <= 1.0
