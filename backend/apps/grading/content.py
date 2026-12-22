"""`content/labs/` — amaliy topshiriqlar importi (AGR-07, AGR-05; I3-02).

Tuzilma (`content/README.md`):
    labs/<A##>-<slug>/assignment.yaml          kod, nom, mavzu, shart ({parametr}),
                                               qadamlar va ballar (jami 100)
    labs/<A##>-<slug>/variants/<daraja>-<n>.yaml   params: {...}; har daraja kamida 5 variant;
                                               questions: tushunish savollari (INT-02, ixtiyoriy,
                                               bo'lsa kamida 2: text, options, answer)
    labs/<A##>-<slug>/tests/visible/<qadam>.py  brauzerda (ixtiyoriy)
    labs/<A##>-<slug>/tests/hidden/<qadam>.py   faqat sandbox'da (har qadamda majburiy)
    labs/<A##>-<slug>/solutions/                solution.py yoki <daraja>.py — CI tekshiruvi va
                                               ustoz javobini tekshirish uchun (AI-11: jadval
                                               `SolutionFile`, faqat serverda); wrong.py olinmaydi
    labs/<A##>-<slug>/tutor.yaml               ustoz eslatmalari (AI-10, ixtiyoriy): qadam kaliti ->
                                               goal, misconceptions, outline; faqat AI provayderiga

Yashirin testlar, yechimlar, ustoz eslatmalari va variantlar yopiq repoda (ADR-0014).
`MLAB_CONTENT_PUBLIC_ONLY` yoqilsa (faqat CI va lokal) ular yo'q bo'lishi mumkin: qadam yashirin
testsiz, variant va javob o'rnida to'ldiruvchi. Bor fayllar har ikki rejimda bir xil tekshiriladi.

Test funksiyalari: `def test_<nom>(ns, params)` — `ns` talaba kodi bajarilgandan keyingi
global nomlar.
"""

from __future__ import annotations

import ast
import logging
import re
import string
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from django.conf import settings
from django.db import transaction

from apps.courses.content import ContentError, ImportReport, _Reader
from apps.courses.models import AiMode, Course, Topic
from apps.grading.models import (
    Assignment,
    AssignmentStep,
    Level,
    SolutionFile,
    StudentAssignment,
    TestFile,
    TestKind,
    Variant,
    WorkKind,
)

logger = logging.getLogger(__name__)

MIN_VARIANTS = 5  # AGR-07: har daraja kamida 5 variant
_DIR_RE = re.compile(r"^(A[0-9]{2})-[a-z0-9-]{1,50}\Z")
_CODE_RE = re.compile(r"^A[0-9]{2}\Z")
_VARIANT_RE = re.compile(r"^([a-z]+)-([0-9]{1,3})\.yaml\Z")
_STEP_RE = re.compile(r"^[a-z][a-z0-9_]{0,31}\Z")


@dataclass(frozen=True)
class StepData:
    key: str
    title: str
    points: int
    visible: str | None
    hidden: str | None  # None — faqat public-only rejimda (ADR-0014)
    hints: tuple[str, ...] = ()  # LAB-13: bo'sh yoki aynan 3 ta
    example: dict[str, str] | None = None  # LAB-13: {"code", "explain"}
    tutor: dict[str, Any] | None = None  # AI-10: {"goal", "misconceptions", "outline"}


@dataclass(frozen=True)
class LabData:
    code: str
    title: str
    topic: str
    statement: str
    challenge: str
    independent: str
    steps: tuple[StepData, ...]
    variants: tuple[tuple[str, int, dict[str, Any]], ...]
    # (daraja, raqam) -> tushunish savollari; javoblar faqat serverda (INT-02)
    questions: dict[tuple[str, int], list[dict[str, Any]]]
    independent_steps: tuple[StepData, ...] = ()
    ai_mode: AiMode = AiMode.FULL
    # (ish turi, daraja yoki "") -> yechim shabloni; faqat serverda (AI-11)
    solutions: dict[tuple[WorkKind, str], str] = field(default_factory=dict)


def _compile(rel: str, source: str) -> None:
    try:
        compile(source, rel, "exec")
    except SyntaxError as exc:
        raise ContentError(rel, exc.lineno, f"Python sintaksis xatosi: {exc.msg}") from exc


def _require_test_functions(rel: str, source: str) -> None:
    """#440: runner faqat yuqori darajadagi `def test_*` ni ishga tushiradi (`sandbox/runner.py`
    `_test_names`). Bunday funksiya yo'q fayl hech narsa tekshirmaydi — import'da rad etiladi."""
    tree = ast.parse(source, rel)
    if not any(
        isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef) and node.name.startswith("test_")
        for node in tree.body
    ):
        raise ContentError(rel, None, "test faylida yuqori darajada `def test_*` funksiyasi yo'q")


MIN_QUESTIONS = 2  # INT-02: topshirgandan keyin 2 ta savol


def _questions(
    rel: str, line: int | None, raw: list[Any], *, public_only: bool = False
) -> list[dict[str, Any]]:
    """INT-02: [{text, options: [2..6 satr], answer: indeks}], kamida 2 ta.

    `public_only`: `answer` yo'q bo'lsa to'ldiruvchi — 0 (ADR-0014).
    """
    if len(raw) < MIN_QUESTIONS:
        raise ContentError(rel, line, f"questions: kamida {MIN_QUESTIONS} ta savol")
    out = []
    for i, item in enumerate(raw, start=1):
        if public_only and isinstance(item, dict):
            item = {"answer": 0, **item}
        if not isinstance(item, dict) or set(item) != {"text", "options", "answer"}:
            raise ContentError(rel, line, f"questions[{i}]: text, options, answer")
        text, options, answer = item["text"], item["options"], item["answer"]
        if not isinstance(text, str) or not text.strip():
            raise ContentError(rel, line, f"questions[{i}]: text bo'sh")
        if (
            not isinstance(options, list)
            or not 2 <= len(options) <= 6
            or not all(isinstance(o, str) and o.strip() for o in options)
            or len({o.strip() for o in options}) != len(options)
        ):
            raise ContentError(rel, line, f"questions[{i}]: options — 2..6 ta har xil satr")
        if type(answer) is not int or not 0 <= answer < len(options):
            raise ContentError(rel, line, f"questions[{i}]: answer — variant indeksi (0 dan)")
        out.append(
            {"text": text.strip(), "options": [o.strip() for o in options], "answer": answer}
        )
    return out


HINT_LEVELS = 3  # LAB-13: tushuncha → joy → psevdokod
MAX_HINT = 1_000  # belgi


def _check_help(rel: str, line: int | None, step: dict[str, Any]) -> None:
    """LAB-13 (#722): `hints` — aynan 3 ta matn; `example` — {code, explain}.

    Matn shart kabi shablon emas: `{...}` o'zgarishsiz ko'rsatiladi.
    """
    key = step["key"]
    if "hints" in step:
        hints = step["hints"]
        if (
            not isinstance(hints, list)
            or len(hints) != HINT_LEVELS
            or not all(isinstance(h, str) and 0 < len(h.strip()) <= MAX_HINT for h in hints)
        ):
            raise ContentError(
                rel, line, f"{key}: hints — aynan {HINT_LEVELS} ta matn (1..{MAX_HINT} belgi)"
            )
    if "example" in step:
        example = step["example"]
        if (
            not isinstance(example, dict)
            or set(example) != {"code", "explain"}
            or not all(isinstance(v, str) and v.strip() for v in example.values())
        ):
            raise ContentError(rel, line, f"{key}: example — code va explain (matn)")
        if "hints" not in step:
            raise ContentError(rel, line, f"{key}: example faqat hints bilan birga")
        _compile(rel, example["code"])


MAX_TUTOR_GOAL = 500  # belgi
MAX_TUTOR_OUTLINE = 2_000  # belgi
MAX_MISCONCEPTIONS = 5
MAX_MISCONCEPTION = 300  # belgi


def _load_tutor_notes(
    reader: _Reader, base_dir: Path, keys: list[str]
) -> dict[str, dict[str, Any]]:
    """AI-10 (#728): `tutor.yaml` — `steps: {<qadam>: {goal, misconceptions?, outline?}}`.

    Yopiq fayl: xato xabarida faqat qadam kaliti va maydon nomi bo'ladi, matn emas.
    """
    path = base_dir / "tutor.yaml"
    if not path.is_file():
        return {}
    meta = reader.yaml(path, {"steps": dict})
    rel, line = reader.rel(path), meta["__lines__"]["steps"]
    out: dict[str, dict[str, Any]] = {}
    for key, note in meta["steps"].items():
        if key not in keys:
            raise ContentError(rel, line, f"noma'lum qadam: {key!r}")
        if not isinstance(note, dict) or not {"goal"} <= set(note) <= {
            "goal",
            "misconceptions",
            "outline",
        }:
            raise ContentError(rel, line, f"{key}: goal (ixtiyoriy: misconceptions, outline)")
        misconceptions = note.get("misconceptions", [])
        if not isinstance(misconceptions, list) or len(misconceptions) > MAX_MISCONCEPTIONS:
            raise ContentError(
                rel, line, f"{key}: misconceptions — ko'pi bilan {MAX_MISCONCEPTIONS} ta matn"
            )
        texts = [("goal", note["goal"], MAX_TUTOR_GOAL)]
        texts += [("misconceptions", item, MAX_MISCONCEPTION) for item in misconceptions]
        if "outline" in note:
            texts.append(("outline", note["outline"], MAX_TUTOR_OUTLINE))
        for name, text, limit in texts:
            if not isinstance(text, str) or not 0 < len(text.strip()) <= limit:
                raise ContentError(rel, line, f"{key}: {name} — matn (1..{limit} belgi)")
        out[key] = {
            "goal": note["goal"].strip(),
            "misconceptions": [item.strip() for item in misconceptions],
            "outline": note.get("outline", "").strip(),
        }
    return out


def _parse_steps_meta(
    rel: str, line: int | None, steps_raw: list[Any]
) -> tuple[list[dict[str, Any]], list[str]]:
    keys: list[str] = []
    total = 0
    for step in steps_raw:
        required = {"key", "title", "points"}
        if not isinstance(step, dict) or not required <= set(step) <= required | {
            "hints",
            "example",
        }:
            raise ContentError(
                rel, line, "har qadam: key, title, points (ixtiyoriy: hints, example)"
            )
        key, points = step["key"], step["points"]
        if not isinstance(key, str) or not _STEP_RE.match(key):
            raise ContentError(rel, line, f"qadam kaliti noto'g'ri: {key!r}")
        if key in keys:
            raise ContentError(rel, line, f"qadam kaliti takrorlangan: {key}")
        if not isinstance(points, int) or isinstance(points, bool) or not 1 <= points <= 100:
            raise ContentError(rel, line, f"{key}: points 1..100 butun son")
        if not isinstance(step["title"], str) or not step["title"].strip():
            raise ContentError(rel, line, f"{key}: title bo'sh")
        _check_help(rel, line, step)
        keys.append(key)
        total += points
    if not keys or total != 100:
        raise ContentError(rel, line, f"qadamlar ballari jami 100 bo'lishi kerak (hozir {total})")
    return steps_raw, keys


def _load_step_tests(
    reader: _Reader,
    base_dir: Path,
    steps_raw: list[dict[str, Any]],
    keys: list[str],
    *,
    public_only: bool,
) -> tuple[StepData, ...]:
    rel_dir = reader.rel(base_dir)
    tests: dict[tuple[str, str], str] = {}
    for kind in (TestKind.VISIBLE, TestKind.HIDDEN):
        folder = base_dir / "tests" / kind
        for file in sorted(folder.glob("*")) if folder.is_dir() else []:
            frel = reader.rel(file)
            if file.suffix != ".py" or file.stem not in keys:
                raise ContentError(
                    frel, None, f"test fayli nomi qadam kaliti bo'lishi kerak ({', '.join(keys)})"
                )
            source = reader.read(file)
            _compile(frel, source)
            _require_test_functions(frel, source)
            tests[(file.stem, str(kind))] = source
    for key in keys:
        if (key, TestKind.HIDDEN) not in tests and not public_only:
            raise ContentError(
                rel_dir, None, f"'{key}' qadami uchun yashirin test yo'q: tests/hidden/{key}.py"
            )
    notes = _load_tutor_notes(reader, base_dir, keys)
    return tuple(
        StepData(
            key=s["key"],
            title=s["title"].strip(),
            points=s["points"],
            visible=tests.get((s["key"], str(TestKind.VISIBLE))),
            hidden=tests.get((s["key"], str(TestKind.HIDDEN))),
            hints=tuple(h.strip() for h in s.get("hints", ())),
            example={k: v.strip() for k, v in s["example"].items()} if "example" in s else None,
            tutor=notes.get(s["key"]),
        )
        for s in steps_raw
    )


def _load_independent(
    reader: _Reader, lab_dir: Path, fallback_statement: str, *, public_only: bool
) -> tuple[str, tuple[StepData, ...]]:
    ind_dir = lab_dir / "independent"
    if not ind_dir.is_dir():
        return fallback_statement, ()
    task_path = ind_dir / "task.yaml"
    meta = reader.yaml(
        task_path,
        {"statement": str, "steps": list},
        optional=frozenset({"statement"}),
    )
    rel, lines = reader.rel(task_path), meta["__lines__"]
    statement = meta.get("statement", "").strip() or fallback_statement
    if not statement:
        raise ContentError(rel, 1, "mustaqil topshiriq sharti ('statement') yo'q")
    steps_raw, keys = _parse_steps_meta(rel, lines["steps"], meta["steps"])
    return statement, _load_step_tests(reader, ind_dir, steps_raw, keys, public_only=public_only)


def _load_solutions(reader: _Reader, lab_dir: Path) -> dict[tuple[WorkKind, str], str]:
    """AI-11: yechim shablonlari. Fayl bo'lmasa — xato emas (`check_lab_solutions` tekshiradi)."""
    out: dict[tuple[WorkKind, str], str] = {}
    for kind, base in ((WorkKind.LAB, lab_dir), (WorkKind.INDEPENDENT, lab_dir / "independent")):
        for level in ("", *Level.values):
            path = base / "solutions" / f"{level or 'solution'}.py"
            if path.is_file():
                out[(kind, level)] = reader.read(path)
    return out


def _ai_mode(rel: str, line: int | None, raw: str | bool) -> AiMode:
    """AI-01 (#563): `ai_mode` — off|guide|explain|full.

    YAML 1.1 qo'shtirnoqsiz `off` ni `False` deb o'qiydi — uni `off` deb qabul qilamiz;
    `true`/`on` esa rejim emas.
    """
    value = AiMode.OFF.value if raw is False else raw
    if not isinstance(value, str) or value not in AiMode.values:
        raise ContentError(rel, line, f"'ai_mode' bittasi: {', '.join(AiMode.values)}")
    return AiMode(value)


def _load_one(reader: _Reader, lab_dir: Path, *, public_only: bool) -> LabData:
    rel_dir = reader.rel(lab_dir)
    match = _DIR_RE.match(lab_dir.name)
    path = lab_dir / "assignment.yaml"
    meta = reader.yaml(
        path,
        {
            "code": str,
            "title": str,
            "topic": str,
            "statement": str,
            "steps": list,
            "challenge": str,
            "independent": str,
            "ai_mode": (str, bool),
        },
        optional=frozenset({"challenge", "independent", "ai_mode"}),
    )
    rel, lines = reader.rel(path), meta["__lines__"]
    code = meta["code"]
    if not _CODE_RE.match(code) or not match or match.group(1) != code:
        raise ContentError(
            rel, lines["code"], "kod formati A## va papka nomi '<kod>-<slug>' bo'lishi kerak"
        )
    ai_mode = _ai_mode(rel, lines.get("ai_mode"), meta.get("ai_mode", AiMode.FULL.value))
    steps_raw, keys = _parse_steps_meta(rel, lines["steps"], meta["steps"])
    steps = _load_step_tests(reader, lab_dir, steps_raw, keys, public_only=public_only)
    ind_statement, ind_steps = _load_independent(
        reader, lab_dir, meta.get("independent", "").strip(), public_only=public_only
    )

    # Variantlar: shartlardagi har {parametr} har variantda bo'lishi kerak.
    placeholders = {name for _, name, _, _ in string.Formatter().parse(meta["statement"]) if name}
    if ind_steps:
        placeholders |= {name for _, name, _, _ in string.Formatter().parse(ind_statement) if name}
    variants: list[tuple[str, int, dict[str, Any]]] = []
    questions: dict[tuple[str, int], list[dict[str, Any]]] = {}
    folder = lab_dir / "variants"
    for file in sorted(folder.glob("*")) if folder.is_dir() else []:
        vrel = reader.rel(file)
        vm = _VARIANT_RE.match(file.name)
        if not vm or vm.group(1) not in Level.values:
            raise ContentError(
                vrel, None, f"variant fayli '<daraja>-<n>.yaml', daraja: {', '.join(Level.values)}"
            )
        data = reader.yaml(
            file, {"params": dict, "questions": list}, optional=frozenset({"questions"})
        )
        params = {k: v for k, v in data["params"].items()}
        missing = placeholders - set(params)
        if missing:
            raise ContentError(
                vrel,
                data["__lines__"]["params"],
                f"shartdagi parametr yo'q: {', '.join(sorted(missing))}",
            )
        variants.append((vm.group(1), int(vm.group(2)), params))
        if "questions" in data:
            questions[(vm.group(1), int(vm.group(2)))] = _questions(
                vrel,
                data["__lines__"]["questions"],
                data["questions"],
                public_only=public_only,
            )
    for level in Level.values:
        count = sum(1 for v in variants if v[0] == level)
        if public_only and count == 0:
            # To'ldiruvchi: shartda parametr o'rnida uning nomi ko'rinadi, savol yo'q.
            variants.append((level, 1, {name: name for name in sorted(placeholders)}))
            continue
        if count < MIN_VARIANTS:
            raise ContentError(
                rel_dir,
                None,
                f"'{level}' darajasida kamida {MIN_VARIANTS} variant kerak (hozir {count})",
            )
    return LabData(
        code=code,
        title=meta["title"].strip(),
        topic=meta["topic"].strip(),
        statement=meta["statement"],
        challenge=meta.get("challenge", "").strip(),
        independent=ind_statement,
        steps=steps,
        variants=tuple(sorted(variants)),
        questions=questions,
        independent_steps=ind_steps,
        ai_mode=ai_mode,
        solutions=_load_solutions(reader, lab_dir),
    )


def load_labs(root: Path, *, public_only: bool | None = None) -> tuple[LabData, ...]:
    """`content/labs/` ni o'qiydi va tekshiradi. Bazaga tegmaydi.

    `public_only` berilmasa — `settings.MLAB_CONTENT_PUBLIC_ONLY` (ADR-0014).
    """
    if public_only is None:
        public_only = settings.MLAB_CONTENT_PUBLIC_ONLY
    root = root.resolve()
    labs_dir = root / "labs"
    if not labs_dir.is_dir():
        return ()
    reader = _Reader(root)
    labs: list[LabData] = []
    by_topic: dict[str, str] = {}
    for lab_dir in sorted(p for p in labs_dir.iterdir() if p.is_dir()):
        lab = _load_one(reader, lab_dir, public_only=public_only)
        # #559: talabaga mavzu bo'yicha bitta topshiriq beriladi (`_topic_assignment`) — ikkinchisi
        # hech qachon ochilmaydi, monitor plitkasi va progress aralashadi.
        if (other := by_topic.setdefault(lab.topic, lab.code)) != lab.code:
            raise ContentError(
                reader.rel(lab_dir / "assignment.yaml"),
                None,
                f"bir mavzu — bir lab: {lab.topic} mavzusida {other} allaqachon bor",
            )
        labs.append(lab)
    return tuple(labs)


def _sync(obj: Any, values: dict[str, Any]) -> bool:
    changed = [k for k, v in values.items() if getattr(obj, k) != v]
    for k in changed:
        setattr(obj, k, values[k])
    if changed:
        obj.save(update_fields=changed)
    return bool(changed)


@transaction.atomic
def apply_labs(
    course: Course, labs: tuple[LabData, ...], report: ImportReport | None = None
) -> ImportReport:
    report = report or ImportReport()
    topics = set(Topic.objects.filter(course=course).values_list("code", flat=True))
    existing = {a.code: a for a in Assignment.objects.filter(course=course)}
    wanted = {lab.code for lab in labs}
    stale = [a.pk for code, a in existing.items() if code not in wanted]
    used = StudentAssignment.objects.filter(assignment_id__in=stale).values_list(
        "assignment__code", flat=True
    )
    if code := next(iter(used), None):
        raise ContentError(
            f"labs/{code}", None, "topshiriq talabalarga berilgan — o'chirib bo'lmaydi"
        )
    if stale:
        Assignment.objects.filter(pk__in=stale).delete()
        report.bump("deleted", "assignment", len(stale))
    for lab in labs:
        if topics and lab.topic not in topics:
            raise ContentError(f"labs/{lab.code}", None, f"mavzu topilmadi: {lab.topic}")
        values = {
            "title": lab.title,
            "topic_code": lab.topic,
            "statement": lab.statement,
            "challenge": lab.challenge,
            "independent": lab.independent,
            "ai_mode": lab.ai_mode,
        }
        assignment = existing.get(lab.code)
        if assignment is None:
            assignment = Assignment.objects.create(course=course, code=lab.code, **values)
            report.bump("created", "assignment")
        elif _sync(assignment, values):
            report.bump("updated", "assignment")
        _sync_steps(assignment, lab, report)
        _sync_variants(assignment, lab, report)
        _sync_solutions(assignment, lab, report)
    return report


def _sync_solutions(assignment: Assignment, lab: LabData, report: ImportReport) -> None:
    if not lab.solutions:
        # Public-only rejimda kutilgan holat; prod'da — AI-11 bu lab uchun ishlamaydi.
        logger.warning("content.solutions_missing", extra={"lab": lab.code})
    existing = {(s.kind, s.level): s for s in SolutionFile.objects.filter(assignment=assignment)}
    stale = [row.pk for key, row in existing.items() if key not in lab.solutions]
    if stale:
        SolutionFile.objects.filter(pk__in=stale).delete()
        report.bump("deleted", "solution", len(stale))
    for (kind, level), source in lab.solutions.items():
        current = existing.get((kind, level))
        if current is None:
            SolutionFile.objects.create(
                assignment=assignment, kind=kind, level=level, source=source
            )
            report.bump("created", "solution")
        elif _sync(current, {"source": source}):
            report.bump("updated", "solution")


def _sync_step_group(
    assignment: Assignment, work_kind: WorkKind, items: tuple[StepData, ...], report: ImportReport
) -> None:
    steps = {s.key: s for s in AssignmentStep.objects.filter(assignment=assignment, kind=work_kind)}
    wanted = {s.key for s in items}
    stale = [s.pk for k, s in steps.items() if k not in wanted]
    if stale:
        AssignmentStep.objects.filter(pk__in=stale).delete()
        report.bump("deleted", "step", len(stale))
    for order, item in enumerate(items, start=1):
        step = steps.get(item.key)
        values = {
            "order": order,
            "title": item.title,
            "points": item.points,
            "hints": list(item.hints),
            "example": item.example,
            "tutor": item.tutor,
        }
        if step is None:
            step = AssignmentStep.objects.create(
                assignment=assignment, kind=work_kind, key=item.key, **values
            )
            report.bump("created", "step")
        elif _sync(step, values):
            report.bump("updated", "step")
        for kind, source in ((TestKind.VISIBLE, item.visible), (TestKind.HIDDEN, item.hidden)):
            current = TestFile.objects.filter(step=step, kind=kind).first()
            if source is None:
                if current is not None:
                    current.delete()
                    report.bump("deleted", "test")
            elif current is None:
                TestFile.objects.create(step=step, kind=kind, source=source)
                report.bump("created", "test")
            elif _sync(current, {"source": source}):
                report.bump("updated", "test")


def _sync_steps(assignment: Assignment, lab: LabData, report: ImportReport) -> None:
    _sync_step_group(assignment, WorkKind.LAB, lab.steps, report)
    _sync_step_group(assignment, WorkKind.INDEPENDENT, lab.independent_steps, report)


def _sync_variants(assignment: Assignment, lab: LabData, report: ImportReport) -> None:
    existing = {(v.level, v.number): v for v in Variant.objects.filter(assignment=assignment)}
    wanted = {(level, number): params for level, number, params in lab.variants}
    stale = [v.pk for k, v in existing.items() if k not in wanted]
    used = Variant.objects.filter(pk__in=stale, student_assignments__isnull=False).first()
    if used is not None:
        raise ContentError(
            f"labs/{assignment.code}/variants/{used.level}-{used.number}.yaml",
            None,
            "variant talabaga berilgan — o'chirib bo'lmaydi",
        )
    if stale:
        Variant.objects.filter(pk__in=stale).delete()
        report.bump("deleted", "variant", len(stale))
    for (level, number), params in wanted.items():
        current = existing.get((level, number))
        values = {"params": params, "questions": lab.questions.get((level, number), [])}
        if current is None:
            Variant.objects.create(assignment=assignment, level=level, number=number, **values)
            report.bump("created", "variant")
        elif _sync(current, values):
            report.bump("updated", "variant")


def import_labs(root: Path, course: Course) -> ImportReport:
    return apply_labs(course, load_labs(root))
