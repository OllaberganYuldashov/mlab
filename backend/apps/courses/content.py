"""`content/` papkasini o'qish, tekshirish va bazaga yuklash (CNT-01, ADR-0002).

Ikki bosqich: `load_course()` faqat fayllarni o'qiydi va tekshiradi (bazaga tegmaydi),
`apply()` bitta
tranzaksiyada yozadi. Xato — `ContentError("fayl:qator: xabar")`, baza o'zgarmaydi.
"""

from __future__ import annotations

import ast
import hashlib
import json
import math
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, cast

import yaml
from django.db import transaction
from django.db.models import Field, ProtectedError
from django.utils import timezone

from apps.courses.aiken import AikenError, AikenQuestion, parse_aiken
from apps.courses.models import (
    LICENSES,
    MAX_DATASET_BYTES,
    MAX_IMAGE_BYTES,
    MAX_LATE_HOURS,
    MAX_PASTE_LIMIT,
    MAX_QUIZ_ATTEMPTS,
    MAX_QUIZ_MINUTES,
    MAX_QUIZ_QUESTIONS,
    AiMode,
    Course,
    Dataset,
    GlossaryTerm,
    ImageType,
    Lecture,
    LectureImage,
    LectureStep,
    Question,
    Topic,
)

# AGR-05: bu papkalar ma'ruza importida o'qilmaydi va hech qachon API'ga chiqmaydi.
PRIVATE_DIRS = ("tests/hidden", "solutions")

_CODE_RE = re.compile(r"^[A-Z][0-9]{2}\Z")
_SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,49}\Z")
_GLOSSARY_SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}\Z")
_GLOSSARY_REF_RE = re.compile(r"\[\[([^\]\n]+)\]\]")
_INLINE_CODE_RE = re.compile(r"`[^`\n]+`")
_FENCE_RE = re.compile(r"^(```|~~~)")
_INFO_RE = re.compile(r"^(?:```|~~~)\s*(.*)$")
_IMAGE_MD_RE = re.compile(r"!\[([^\]]*)\]\(([^)]*)\)")
_IMAGE_PATH_RE = re.compile(r"^images/([A-Za-z0-9_-]+\.(png|jpg|jpeg|webp))\Z")
# Kengaytma -> (MIME, fayl boshidagi "magic bytes" tekshiruvi, nomi).
# SVG yo'q: u skript ichishi mumkin.
_IMAGE_KINDS: dict[str, tuple[str, Any, str]] = {
    "png": (ImageType.PNG, lambda b: b.startswith(b"\x89PNG\r\n\x1a\n"), "PNG"),
    "jpg": (ImageType.JPEG, lambda b: b.startswith(b"\xff\xd8\xff"), "JPEG"),
    "jpeg": (ImageType.JPEG, lambda b: b.startswith(b"\xff\xd8\xff"), "JPEG"),
    "webp": (ImageType.WEBP, lambda b: b[:4] == b"RIFF" and b[8:12] == b"WEBP", "WEBP"),
}
_QUIZ_LETTERS = "ABCDEF"


class ContentError(Exception):
    def __init__(self, path: str, line: int | None, message: str) -> None:
        self.path, self.line, self.message = path, line, message
        where = f"{path}:{line}" if line else path
        super().__init__(f"{where}: {message}")


@dataclass(frozen=True)
class StepData:
    order: int
    title: str
    body: str
    question: dict[str, Any] | None = None
    predict: dict[str, Any] | None = None  # LAB-14


@dataclass(frozen=True)
class ImageData:
    name: str
    content_type: str
    data: bytes

    @property
    def sha256(self) -> str:
        return hashlib.sha256(self.data).hexdigest()


@dataclass(frozen=True)
class TopicData:
    code: str
    title: str
    order: int
    lecture_title: str
    steps: tuple[StepData, ...]
    images: tuple[ImageData, ...] = ()
    questions: tuple[AikenQuestion, ...] = ()


@dataclass(frozen=True)
class DatasetData:
    name: str
    title: str
    description: str
    source_url: str
    license: str
    sha256: str
    rows: int
    columns: tuple[str, ...]
    data: bytes


@dataclass(frozen=True)
class GlossaryTermData:
    slug: str
    term: str
    definition: str
    example: str = ""
    topics: tuple[str, ...] = ()


@dataclass(frozen=True)
class CourseData:
    slug: str
    title: str
    version: str
    content_hash: str
    topics: tuple[TopicData, ...]
    defaults: dict[str, Any] = field(default_factory=dict)
    datasets: tuple[DatasetData, ...] = ()
    glossary: tuple[GlossaryTermData, ...] = ()


@dataclass
class ImportReport:
    created: dict[str, int] = field(default_factory=dict)
    updated: dict[str, int] = field(default_factory=dict)
    deleted: dict[str, int] = field(default_factory=dict)

    def bump(self, kind: str, model: str, n: int = 1) -> None:
        bucket = getattr(self, kind)
        bucket[model] = bucket.get(model, 0) + n

    @property
    def changed(self) -> bool:
        return (
            any(self.created.values()) or any(self.updated.values()) or any(self.deleted.values())
        )


# --- O'qish va tekshirish ---


class _Reader:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.digest = hashlib.sha256()

    def rel(self, path: Path) -> str:
        return path.relative_to(self.root).as_posix()

    def check(self, path: Path) -> None:
        """Fayl `content/` ichida va symlink'siz bo'lishi kerak (I2 security-review)."""
        rel = self.rel(path)
        if path.resolve() != path.absolute() or not path.resolve().is_relative_to(self.root):
            raise ContentError(
                rel, None, "symlink yoki content/ dan tashqaridagi fayl qabul qilinmaydi"
            )

    def read(self, path: Path) -> str:
        rel = self.rel(path)
        if not path.is_file():
            raise ContentError(rel, None, "fayl topilmadi")
        self.check(path)
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError as exc:
            raise ContentError(rel, None, "fayl UTF-8 emas") from exc
        self.digest.update(rel.encode() + b"\0" + text.encode() + b"\0")
        return text

    def read_bytes(self, path: Path) -> bytes:
        self.check(path)
        data = path.read_bytes()
        self.digest.update(self.rel(path).encode() + b"\0" + data + b"\0")
        return data

    def yaml(
        self,
        path: Path,
        schema: dict[str, type | tuple[type, ...]],
        optional: frozenset[str] = frozenset(),
    ) -> dict[str, Any]:
        rel, text = self.rel(path), self.read(path)
        try:
            node = yaml.compose(text, Loader=yaml.SafeLoader)
            data = yaml.safe_load(text)
        except yaml.MarkedYAMLError as exc:
            line = exc.problem_mark.line + 1 if exc.problem_mark else None
            raise ContentError(rel, line, f"YAML xatosi: {exc.problem}") from exc
        if not isinstance(node, yaml.MappingNode) or not isinstance(data, dict):
            raise ContentError(rel, 1, "YAML obyekt (kalit: qiymat) bo'lishi kerak")
        lines = {key.value: key.start_mark.line + 1 for key, _ in node.value}
        for key in data:
            if key not in schema:
                raise ContentError(rel, lines.get(str(key)), f"noma'lum kalit '{key}'")
        for key, expected in schema.items():
            if key not in data:
                if key in optional:
                    continue
                raise ContentError(rel, 1, f"'{key}' kaliti yo'q")
            value = data[key]
            allowed = expected if isinstance(expected, tuple) else (expected,)
            if (isinstance(value, bool) and bool not in allowed) or not isinstance(value, expected):
                raise ContentError(rel, lines[key], f"'{key}' qiymati noto'g'ri turda")
            if isinstance(value, str) and not value.strip():
                raise ContentError(rel, lines[key], f"'{key}' bo'sh")
        return {**data, "__lines__": lines}


MAX_PREDICT_CODE = 4_000  # belgi


def _parse_predict(rel: str, line: int, text: str) -> dict[str, Any]:
    """```predict bloki (LAB-14): quiz maydonlari + `run` (Python kodi); `explain` majburiy."""
    data = _check_yaml(rel, line, text, "predict", {"run"})
    run = data.pop("run", None)
    if not isinstance(run, str) or not 0 < len(run.strip()) <= MAX_PREDICT_CODE:
        raise ContentError(rel, line, f"predict: 'run' — kod (1..{MAX_PREDICT_CODE} belgi)")
    try:
        ast.parse(run)
    except (SyntaxError, ValueError) as exc:
        raise ContentError(rel, line, "predict: 'run' kodida Python sintaksis xatosi") from exc
    parsed = _check_fields(rel, line, data, "predict")
    if not parsed["explain"]:
        raise ContentError(rel, line, "predict: 'explain' matni kerak")
    return {**parsed, "run": run.strip("\n")}


def _parse_quiz(rel: str, line: int, text: str) -> dict[str, Any]:
    """```quiz bloki (CNT-02): question, options (2..6), answer (harf), explain (ixtiyoriy)."""
    return _check_fields(rel, line, _check_yaml(rel, line, text, "quiz", set()), "quiz")


def _check_yaml(rel: str, line: int, text: str, kind: str, extra: set[str]) -> dict[str, Any]:
    try:
        data = yaml.safe_load(text)
    except yaml.YAMLError as exc:
        raise ContentError(rel, line, f"{kind}: YAML xatosi ({exc.__class__.__name__})") from exc
    if not isinstance(data, dict):
        raise ContentError(rel, line, f"{kind}: YAML obyekt (kalit: qiymat) bo'lishi kerak")
    unknown = set(data) - {"question", "options", "answer", "explain"} - extra
    if unknown:
        raise ContentError(rel, line, f"{kind}: noma'lum kalit '{sorted(map(str, unknown))[0]}'")
    return data


def _check_fields(rel: str, line: int, data: dict[str, Any], kind: str) -> dict[str, Any]:
    question, options, answer = data.get("question"), data.get("options"), data.get("answer")
    explain = data.get("explain", "")
    if not isinstance(question, str) or not question.strip():
        raise ContentError(rel, line, f"{kind}: 'question' matni kerak")
    if not isinstance(options, list) or not 2 <= len(options) <= len(_QUIZ_LETTERS):
        raise ContentError(rel, line, f"{kind}: 'options' 2..{len(_QUIZ_LETTERS)} ta variant")
    if not all(isinstance(o, str) and o.strip() for o in options):
        raise ContentError(rel, line, f"{kind}: variant bo'sh yoki matn emas")
    letters = _QUIZ_LETTERS[: len(options)]
    if not isinstance(answer, str) or len(answer) != 1 or answer not in letters:
        raise ContentError(rel, line, f"{kind}: 'answer' bittasi: {', '.join(letters)}")
    if not isinstance(explain, str):
        raise ContentError(rel, line, f"{kind}: 'explain' matn bo'lishi kerak")
    return {
        "question": question.strip(),
        "options": [o.strip() for o in options],
        "answer": letters.index(answer),
        "explain": explain.strip(),
    }


VISUAL_WIDGETS = (
    "line-fit",
    "knn",
    "gradient-descent",
    "poly-fit",
    "decision-boundary",
    "kmeans-steps",
    "pca-project",
    "tree-depth",
    "neuron",
)

_VISUAL_ALLOWED: dict[str, set[str]] = {
    "line-fit": {"widget", "title", "points"},
    "knn": {"widget", "title", "seed", "k_max"},
    "gradient-descent": {"widget", "title", "start_x", "lr", "steps"},
    "poly-fit": {"widget", "title", "seed", "max_degree"},
    "decision-boundary": {"widget", "title", "seed"},
    "kmeans-steps": {"widget", "title", "seed", "k_max"},
    "pca-project": {"widget", "title", "seed"},
    "tree-depth": {"widget", "title", "seed", "max_depth"},
    "neuron": {"widget", "title"},
}


def _number(value: Any) -> bool:
    # NaN/inf JSON'ni buzadi (frontend o'qiy olmaydi).
    return isinstance(value, int | float) and not isinstance(value, bool) and math.isfinite(value)


def _parse_visual(rel: str, line: int, text: str) -> dict[str, Any]:
    """CNT-03 ```visual bloki: oldindan belgilangan vidjet va parametrlar (kod bajarilmaydi).

    Natija kanonik JSON — frontend YAML o'qimaydi.
    """
    try:
        data = yaml.safe_load(text)
    except yaml.YAMLError as exc:
        raise ContentError(rel, line, f"visual: YAML xatosi ({exc.__class__.__name__})") from exc
    if not isinstance(data, dict):
        raise ContentError(rel, line, "visual: YAML obyekt (kalit: qiymat) bo'lishi kerak")
    widget = data.get("widget")
    if widget not in VISUAL_WIDGETS:
        raise ContentError(rel, line, f"visual: widget bittasi: {', '.join(VISUAL_WIDGETS)}")
    allowed = _VISUAL_ALLOWED[widget]
    unknown = set(data) - allowed
    if unknown:
        raise ContentError(rel, line, f"visual: noma'lum kalit '{sorted(map(str, unknown))[0]}'")
    spec: dict[str, Any] = {"widget": widget}
    if "title" in data:
        if not isinstance(data["title"], str) or not data["title"].strip():
            raise ContentError(rel, line, "visual: title matn bo'lishi kerak")
        spec["title"] = data["title"].strip()
    if "points" in data:
        points = data["points"]
        if (
            not isinstance(points, list)
            or not 2 <= len(points) <= 50
            or not all(
                isinstance(p, list) and len(p) == 2 and all(_number(v) for v in p) for p in points
            )
        ):
            raise ContentError(rel, line, "visual: points — 2..50 ta [x, y] son juftligi")
        spec["points"] = points
    k_bounds = (2, 6) if widget == "kmeans-steps" else (3, 25)
    for key, low, high in (
        ("seed", 0, 1000),
        ("k_max", k_bounds[0], k_bounds[1]),
        ("max_depth", 1, 6),
        ("steps", 1, 50),
        ("max_degree", 2, 10),
    ):
        if key in data:
            value = data[key]
            if not isinstance(value, int) or isinstance(value, bool) or not low <= value <= high:
                raise ContentError(rel, line, f"visual: {key} — {low}..{high} butun son")
            spec[key] = value
    for key, low_f, high_f in (("start_x", -4.0, 4.0), ("lr", 0.01, 1.2)):
        if key in data:
            value = data[key]
            if not _number(value) or not low_f <= float(value) <= high_f:
                raise ContentError(rel, line, f"visual: {key} — {low_f}..{high_f} son")
            spec[key] = float(value)
    return spec


def _load_image(
    reader: _Reader, topic_dir: Path, rel: str, line: int, alt: str, target: str
) -> ImageData:
    match = _IMAGE_PATH_RE.match(target.strip())
    if not match:
        raise ContentError(rel, line, "rasm yo'li 'images/<nom>.png|jpg|webp' bo'lishi kerak")
    if not alt.strip():
        raise ContentError(rel, line, "rasm uchun alt matn kerak (NFR-13)")
    name, ext = match.group(1), match.group(2)
    path = topic_dir / "images" / name
    if path.is_symlink() or not path.is_file():
        raise ContentError(rel, line, f"rasm fayli topilmadi: images/{name}")
    if path.stat().st_size > MAX_IMAGE_BYTES:
        raise ContentError(rel, line, f"rasm {MAX_IMAGE_BYTES // 1024} KB dan katta")
    content_type, check, label = _IMAGE_KINDS[ext]
    data = reader.read_bytes(path)
    if not data or not check(data):
        raise ContentError(rel, line, f"rasm fayli {label} formatida emas")
    return ImageData(name=name, content_type=str(content_type), data=data)


def _parse_step(
    reader: _Reader, topic_dir: Path, rel: str, numbered: list[tuple[int, str]]
) -> tuple[str, dict[str, dict[str, Any]], list[ImageData], list[tuple[int, str]]]:
    """(matn, {"quiz" | "predict": blok}, rasmlar, glossariy havolalari)."""
    body: list[str] = []
    checks: dict[str, dict[str, Any]] = {}
    images: list[ImageData] = []
    glossary_refs: list[tuple[int, str]] = []
    fence: tuple[int, str, list[str]] | None = None  # (qator, info, quiz qatorlari)
    for number, line in numbered:
        if _FENCE_RE.match(line.lstrip()):
            if fence is None:
                info = _INFO_RE.match(line.lstrip())
                words = info.group(1).split() if info else []
                if "try" in words[1:] and words[0] != "python":
                    raise ContentError(rel, number, "'try' faqat python kod blokida")
                fence = (number, words[0] if words else "", [])
                if fence[1] in ("quiz", "predict", "visual"):
                    continue
            else:
                start, kind, quiz_lines = fence
                fence = None
                if kind in ("quiz", "predict"):
                    if checks:
                        raise ContentError(
                            rel, start, "qadamda faqat bitta tezkor savol yoki taxmin bloki bo'ladi"
                        )
                    parse = _parse_quiz if kind == "quiz" else _parse_predict
                    checks[kind] = parse(rel, start, "\n".join(quiz_lines))
                    continue
                if kind == "visual":
                    spec = _parse_visual(rel, start, "\n".join(quiz_lines))
                    body.extend(["```visual", json.dumps(spec, ensure_ascii=False), "```"])
                    continue
        elif fence is not None and fence[1] in ("quiz", "predict", "visual"):
            fence[2].append(line)
            continue
        elif fence is None:
            for match in _IMAGE_MD_RE.finditer(line):
                image = _load_image(reader, topic_dir, rel, number, match.group(1), match.group(2))
                if all(i.name != image.name for i in images):
                    images.append(image)
            masked = _INLINE_CODE_RE.sub("", line)
            for ref in _GLOSSARY_REF_RE.finditer(masked):
                glossary_refs.append((number, ref.group(1)))
        body.append(line)
    return "\n".join(body).strip(), checks, images, glossary_refs


def _parse_lecture(
    reader: _Reader, topic_dir: Path, rel: str, text: str
) -> tuple[str, tuple[StepData, ...], tuple[ImageData, ...], list[tuple[int, str]]]:
    lines = text.splitlines()
    title: str | None = None
    steps: list[tuple[int, str, list[tuple[int, str]]]] = []  # (qator, sarlavha, qatorlar)
    in_fence = False
    for number, line in enumerate(lines, start=1):
        if _FENCE_RE.match(line.lstrip()):
            in_fence = not in_fence
        if not in_fence and line.startswith("# ") and title is None and not steps:
            title = line[2:].strip()
            continue
        if not in_fence and line.startswith("## "):
            if title is None:
                raise ContentError(rel, number, "avval '# Ma'ruza sarlavhasi' bo'lishi kerak")
            steps.append((number, line[3:].strip(), []))
            continue
        if steps:
            steps[-1][2].append((number, line))
        elif line.strip() and title is None:
            raise ContentError(rel, number, "fayl '# Ma'ruza sarlavhasi' bilan boshlanishi kerak")
        elif line.strip():
            raise ContentError(rel, number, "birinchi '## Qadam' dan oldin matn bo'lmasligi kerak")
    if in_fence:
        raise ContentError(rel, len(lines), "kod bloki (```) yopilmagan")
    if not title:
        raise ContentError(rel, 1, "'# Ma'ruza sarlavhasi' yo'q")
    if not steps:
        raise ContentError(rel, None, "kamida bitta '## Qadam' bo'lishi kerak")
    result: list[StepData] = []
    images: dict[str, ImageData] = {}
    glossary_refs: list[tuple[int, str]] = []
    for order, (number, step_title, numbered) in enumerate(steps, start=1):
        if not step_title:
            raise ContentError(rel, number, "qadam sarlavhasi bo'sh")
        body, checks, step_images, step_refs = _parse_step(reader, topic_dir, rel, numbered)
        if not body and not checks:
            raise ContentError(rel, number, f"'{step_title}' qadamining matni bo'sh")
        result.append(
            StepData(
                order=order,
                title=step_title,
                body=body,
                question=checks.get("quiz"),
                predict=checks.get("predict"),
            )
        )
        for image in step_images:
            images.setdefault(image.name, image)
        glossary_refs.extend(step_refs)
    return title, tuple(result), tuple(images.values()), glossary_refs


def load_course(root: Path) -> CourseData:
    """`content/` ni o'qiydi va tekshiradi. Bazaga tegmaydi."""
    root = root.resolve()
    if not root.is_dir():
        raise ContentError(str(root), None, "papka topilmadi")
    reader = _Reader(root)
    course = reader.yaml(
        root / "course.yaml",
        {"slug": str, "title": str, "version": str, "defaults": dict},
        optional=frozenset({"defaults"}),
    )
    if not _SLUG_RE.match(course["slug"]):
        raise ContentError("course.yaml", course["__lines__"]["slug"], "slug: a-z, 0-9 va '-'")

    topics: list[TopicData] = []
    seen_codes: dict[str, str] = {}
    seen_orders: dict[int, str] = {}
    all_glossary_refs: list[tuple[str, int, str]] = []
    topics_dir = root / "topics"
    for topic_dir in (
        sorted(p for p in topics_dir.iterdir() if p.is_dir()) if topics_dir.is_dir() else []
    ):
        meta_path = topic_dir / "meta.yaml"
        meta = reader.yaml(meta_path, {"code": str, "title": str, "order": int})
        rel, lines = reader.rel(meta_path), meta["__lines__"]
        code, order = meta["code"], meta["order"]
        if not _CODE_RE.match(code):
            raise ContentError(rel, lines["code"], "kod formati: harf va 2 raqam (masalan, M01)")
        if not topic_dir.name.startswith(f"{code}-"):
            raise ContentError(rel, lines["code"], f"papka nomi '{code}-' bilan boshlanishi kerak")
        if order < 1:
            raise ContentError(rel, lines["order"], "order 1 dan boshlanadi")
        if code in seen_codes:
            raise ContentError(rel, lines["code"], f"kod takrorlangan ({seen_codes[code]})")
        if order in seen_orders:
            raise ContentError(rel, lines["order"], f"order takrorlangan ({seen_orders[order]})")
        seen_codes[code], seen_orders[order] = rel, rel
        lecture_path = topic_dir / "lecture.md"
        lecture_rel = reader.rel(lecture_path)
        lecture_title, steps, images, step_refs = _parse_lecture(
            reader, topic_dir, lecture_rel, reader.read(lecture_path)
        )
        for line_no, raw_ref in step_refs:
            all_glossary_refs.append((lecture_rel, line_no, raw_ref))
        questions: tuple[AikenQuestion, ...] = ()
        quiz_path = topic_dir / "quiz.aiken"
        if quiz_path.exists():
            quiz_rel = reader.rel(quiz_path)
            try:
                questions = parse_aiken(reader.read(quiz_path))
            except AikenError as exc:
                raise ContentError(quiz_rel, exc.line, exc.message) from exc
        topics.append(
            TopicData(code, meta["title"].strip(), order, lecture_title, steps, images, questions)
        )

    datasets = _load_datasets(reader, root)
    glossary = _load_glossary(reader, root, set(seen_codes))
    _validate_glossary_refs(all_glossary_refs, glossary)
    return CourseData(
        datasets=datasets,
        glossary=glossary,
        slug=course["slug"],
        title=course["title"].strip(),
        version=course["version"].strip(),
        content_hash=reader.digest.hexdigest(),
        topics=tuple(sorted(topics, key=lambda t: t.order)),
        defaults=_parse_defaults(course.get("defaults"), course["__lines__"].get("defaults")),
    )


_DATASET_NAME_RE = re.compile(r"^[a-z0-9_]{1,64}\Z")
_DATASET_FILE_RE = re.compile(r"^[a-z0-9_-]{1,64}\.csv\Z")
_DATASET_KEYS = {"name", "title", "description", "file", "sha256", "source_url", "license"}


def _load_datasets(reader: _Reader, root: Path) -> tuple[DatasetData, ...]:
    """DAT-01..03: `datasets/sources.yaml` — ixtiyoriy. Litsenziya, hajm va xesh tekshiriladi."""
    import csv
    import io

    path = root / "datasets" / "sources.yaml"
    if not path.exists():
        return ()
    rel = reader.rel(path)
    raw = reader.yaml(path, {"datasets": list})
    line = raw["__lines__"].get("datasets")
    result: list[DatasetData] = []
    seen: set[str] = set()
    for entry in raw["datasets"]:
        if not isinstance(entry, dict) or set(entry) != _DATASET_KEYS:
            raise ContentError(
                rel, line, f"har dataset kalitlari: {', '.join(sorted(_DATASET_KEYS))}"
            )
        if not all(isinstance(v, str) and v.strip() for v in entry.values()):
            raise ContentError(rel, line, "dataset maydonlari bo'sh bo'lmagan matn bo'lishi kerak")
        name = entry["name"]
        if not _DATASET_NAME_RE.match(name):
            raise ContentError(rel, line, f"name '{name}': a-z, 0-9, _ (64 gacha)")
        if name in seen:
            raise ContentError(rel, line, f"dataset nomi takrorlangan: {name}")
        seen.add(name)
        if entry["license"] not in LICENSES:
            raise ContentError(
                rel, line, f"{name}: litsenziya ochiq ro'yxatda emas ({', '.join(LICENSES)})"
            )
        if not entry["source_url"].startswith(("https://", "http://")):
            raise ContentError(rel, line, f"{name}: source_url http(s) havola bo'lishi kerak")
        if not _DATASET_FILE_RE.match(entry["file"]):
            raise ContentError(rel, line, f"{name}: fayl nomi '<nom>.csv' (datasets/ ichida)")
        file = root / "datasets" / entry["file"]
        if file.is_symlink() or not file.is_file():
            raise ContentError(rel, line, f"{name}: fayl topilmadi: datasets/{entry['file']}")
        if file.stat().st_size > MAX_DATASET_BYTES:
            raise ContentError(
                rel, line, f"{name}: {MAX_DATASET_BYTES // 1024 // 1024} MB dan katta"
            )
        data = reader.read_bytes(file)
        if hashlib.sha256(data).hexdigest() != entry["sha256"]:
            raise ContentError(rel, line, f"{name}: sha256 fayl bilan mos emas")
        try:
            rows = list(csv.reader(io.StringIO(data.decode("utf-8"))))
        except UnicodeDecodeError as exc:
            raise ContentError(rel, line, f"{name}: CSV UTF-8 emas") from exc
        if not rows or not rows[0]:
            raise ContentError(rel, line, f"{name}: CSV sarlavhasi yo'q")
        result.append(
            DatasetData(
                name=name,
                title=entry["title"].strip(),
                description=entry["description"].strip(),
                source_url=entry["source_url"],
                license=entry["license"],
                sha256=entry["sha256"],
                rows=len(rows) - 1,
                columns=tuple(rows[0]),
                data=data,
            )
        )
    return tuple(result)


# SET: kurs default sozlamalari — kalit: (tur, tekshiruv, xato matni).
_DEFAULTS: dict[str, tuple[type, Any, str]] = {
    "ai_enabled": (bool, lambda v: True, "true yoki false"),
    "ai_max_mode": (str, lambda v: v in AiMode.values, f"bittasi: {', '.join(AiMode.values)}"),
    "practice_after_close": (bool, lambda v: True, "true yoki false"),
    "late_hours": (int, lambda v: 0 <= v <= MAX_LATE_HOURS, f"0..{MAX_LATE_HOURS} soat"),
    "late_penalty_percent": (int, lambda v: 0 <= v <= 100, "0..100"),
    "chat_enabled": (bool, lambda v: True, "true yoki false"),
    # CNT-06: mavzu testi (faqat kurs darajasida)
    "quiz_questions": (int, lambda v: 1 <= v <= MAX_QUIZ_QUESTIONS, f"1..{MAX_QUIZ_QUESTIONS}"),
    "quiz_minutes": (int, lambda v: 1 <= v <= MAX_QUIZ_MINUTES, f"1..{MAX_QUIZ_MINUTES} daqiqa"),
    "quiz_attempts": (int, lambda v: 1 <= v <= MAX_QUIZ_ATTEMPTS, f"1..{MAX_QUIZ_ATTEMPTS}"),
    # INT-01: paste chegarasi (faqat kurs darajasida)
    "paste_limit": (int, lambda v: 0 <= v <= MAX_PASTE_LIMIT, f"0..{MAX_PASTE_LIMIT} belgi"),
    # ADP-01: moslashuvchan daraja chegaralari (ko'rsatkich 0..100)
    "level_medium_from": (int, lambda v: 0 <= v <= 100, "0..100"),
    "level_advanced_from": (int, lambda v: 0 <= v <= 100, "0..100"),
    # GRD-01: yakuniy natija vaznlari (faqat kurs darajasida; yig'indisi 100)
    **dict.fromkeys(
        (
            "weight_practical",
            "weight_independent",
            "weight_knowledge",
            "weight_team",
            "weight_activity",
        ),
        (int, lambda v: 0 <= v <= 100, "0..100"),
    ),
}
WEIGHT_KEYS = tuple(k for k in _DEFAULTS if k.startswith("weight_"))


def _model_default(name: str) -> Any:
    return cast("Field[Any, Any]", Course._meta.get_field(name)).get_default()


def _parse_defaults(raw: Any, line: int | None) -> dict[str, Any]:
    if raw is None:
        return {}
    if not isinstance(raw, dict):
        raise ContentError(
            "course.yaml", line, "'defaults' kalit: qiymat ko'rinishida bo'lishi kerak"
        )
    result: dict[str, Any] = {}
    for key, value in raw.items():
        if key not in _DEFAULTS:
            raise ContentError("course.yaml", line, f"defaults: noma'lum kalit '{key}'")
        expected, valid, hint = _DEFAULTS[key]
        # bool int'ning bolasi — `late_hours: true` ni rad etish uchun turini aniq solishtiramiz.
        if type(value) is not expected or not valid(value):
            raise ContentError("course.yaml", line, f"defaults.{key}: {hint}")
        result[key] = value
    weights = {k: result.get(k, _model_default(k)) for k in WEIGHT_KEYS}
    if sum(weights.values()) != 100:
        raise ContentError(
            "course.yaml", line, f"defaults: weight_* yig'indisi 100 bo'lishi kerak ({weights})"
        )
    medium = result.get("level_medium_from", 60)
    advanced = result.get("level_advanced_from", 85)
    if medium > advanced:
        raise ContentError(
            "course.yaml", line, "defaults: level_medium_from <= level_advanced_from bo'lishi kerak"
        )
    return result


# --- Bazaga yozish ---


def _sync(obj: Any, values: dict[str, Any]) -> bool:
    changed = [name for name, value in values.items() if getattr(obj, name) != value]
    for name in changed:
        setattr(obj, name, values[name])
    if changed:
        obj.save(update_fields=changed)
    return bool(changed)


@transaction.atomic
def apply(data: CourseData) -> ImportReport:
    """Idempotent: bir xil fayllarni qayta import qilish hech narsani o'zgartirmaydi."""
    report = ImportReport()
    course = Course.objects.select_for_update().filter(slug=data.slug).first()
    # Fayldan olib tashlangan default — model default'iga qaytadi (fayl — yagona manba).
    defaults = {name: data.defaults.get(name, _model_default(name)) for name in _DEFAULTS}
    if course is None:
        course = Course.objects.create(
            slug=data.slug,
            title=data.title,
            version=data.version,
            content_hash=data.content_hash,
            **defaults,
        )
        report.bump("created", "course")
    elif _sync(
        course,
        {
            "title": data.title,
            "version": data.version,
            "content_hash": data.content_hash,
            **defaults,
        },
    ):
        _sync(course, {"imported_at": timezone.now()})
        report.bump("updated", "course")

    _sync_datasets(course, data.datasets, report)
    _sync_glossary(course, data.glossary, report)
    existing = {t.code: t for t in Topic.objects.filter(course=course)}
    wanted = {t.code for t in data.topics}
    stale = [t.pk for code, t in existing.items() if code not in wanted]
    if stale:
        try:
            with transaction.atomic():
                Topic.objects.filter(pk__in=stale).delete()
        except ProtectedError as exc:
            # Guruhlarda kirish oynasi (keyin progress) bor mavzu jim o'chmaydi.
            codes = sorted(code for code, t in existing.items() if t.pk in stale)
            raise ContentError(
                "topics/",
                None,
                f"mavzu(lar) {', '.join(codes)} guruhlarda ishlatilmoqda — o'chirib bo'lmaydi",
            ) from exc
        report.bump("deleted", "topic", len(stale))

    for item in data.topics:
        topic = existing.get(item.code)
        if topic is None:
            topic = Topic.objects.create(
                course=course, code=item.code, title=item.title, order=item.order
            )
            report.bump("created", "topic")
        elif _sync(topic, {"title": item.title, "order": item.order}):
            report.bump("updated", "topic")

        lecture = Lecture.objects.filter(topic=topic).first()
        if lecture is None:
            lecture = Lecture.objects.create(topic=topic, title=item.lecture_title)
            report.bump("created", "lecture")
        elif _sync(lecture, {"title": item.lecture_title}):
            report.bump("updated", "lecture")

        steps = {s.order: s for s in LectureStep.objects.filter(lecture=lecture)}
        extra = [s.pk for order, s in steps.items() if order > len(item.steps)]
        if extra:
            LectureStep.objects.filter(pk__in=extra).delete()
            report.bump("deleted", "step", len(extra))
        for step in item.steps:
            current = steps.get(step.order)
            values = {
                "title": step.title,
                "body": step.body,
                "question": step.question,
                "predict": step.predict,
            }
            if current is None:
                LectureStep.objects.create(lecture=lecture, order=step.order, **values)
                report.bump("created", "step")
            elif _sync(current, values):
                report.bump("updated", "step")
        _sync_images(topic, item.images, report)
        _sync_questions(topic, item.questions, report)
    return report


def _sync_questions(
    topic: Topic, questions: tuple[AikenQuestion, ...], report: ImportReport
) -> None:
    """CNT-05: tabiiy kalit bo'yicha yaratadi/yangilaydi; fayldan yo'qolgani arxivga
    o'tadi (o'chirilmaydi)."""
    existing = {q.key: q for q in Question.objects.filter(topic=topic)}
    wanted = {q.key for q in questions}
    for key, current in existing.items():
        if key not in wanted and _sync(current, {"is_active": False}):
            report.bump("updated", "question")
    for position, item in enumerate(questions, start=1):
        values = {
            "text": item.text,
            "options": list(item.options),
            "answer": item.answer,
            "position": position,
            "is_active": True,
        }
        found = existing.get(item.key)
        if found is None:
            Question.objects.create(topic=topic, key=item.key, **values)
            report.bump("created", "question")
        elif _sync(found, values):
            report.bump("updated", "question")


def _sync_images(topic: Topic, images: tuple[ImageData, ...], report: ImportReport) -> None:
    existing = {i.name: i for i in LectureImage.objects.filter(topic=topic).defer("data")}
    wanted = {i.name: i for i in images}
    stale = [i.pk for name, i in existing.items() if name not in wanted]
    if stale:
        LectureImage.objects.filter(pk__in=stale).delete()
        report.bump("deleted", "image", len(stale))
    for name, image in wanted.items():
        values = {
            "content_type": image.content_type,
            "sha256": image.sha256,
            "size": len(image.data),
            "data": image.data,
        }
        current = existing.get(name)
        if current is None:
            LectureImage.objects.create(topic=topic, name=name, **values)
            report.bump("created", "image")
        elif current.sha256 != image.sha256 or current.content_type != image.content_type:
            for key, value in values.items():
                setattr(current, key, value)
            current.save(update_fields=list(values))
            report.bump("updated", "image")


def import_content(root: Path) -> ImportReport:
    return apply(load_course(root))


def _sync_datasets(course: Course, datasets: tuple[DatasetData, ...], report: ImportReport) -> None:
    existing = {d.name: d for d in Dataset.objects.filter(course=course).defer("data")}
    wanted = {d.name: d for d in datasets}
    stale = [d.pk for name, d in existing.items() if name not in wanted]
    if stale:
        try:
            with transaction.atomic():
                Dataset.objects.filter(pk__in=stale).delete()
        except ProtectedError as exc:
            # #554: talaba erkin lab ishi bor dataset jim o'chmaydi (CLAUDE.md 5.11).
            names = sorted(name for name, d in existing.items() if d.pk in stale)
            raise ContentError(
                "datasets/sources.yaml",
                None,
                f"dataset(lar) {', '.join(names)} da talabalar ishi bor — o'chirib bo'lmaydi",
            ) from exc
        report.bump("deleted", "dataset", len(stale))
    for name, item in wanted.items():
        values = {
            "title": item.title,
            "description": item.description,
            "source_url": item.source_url,
            "license": item.license,
            "sha256": item.sha256,
            "size": len(item.data),
            "rows": item.rows,
            "columns": list(item.columns),
        }
        current = existing.get(name)
        if current is None:
            Dataset.objects.create(course=course, name=name, data=item.data, **values)
            report.bump("created", "dataset")
            continue
        changed = current.sha256 != item.sha256
        if changed:
            values["data"] = item.data
        if _sync(current, values) or changed:
            report.bump("updated", "dataset")


_GLOSSARY_KEYS = {"slug", "term", "definition", "example", "topics"}
_GLOSSARY_REQUIRED = {"slug", "term", "definition"}


def _load_glossary(
    reader: _Reader, root: Path, topic_codes: set[str]
) -> tuple[GlossaryTermData, ...]:
    """CNT-02 (#357): `glossary.yaml` (ixtiyoriy) — atama, ta'rif, misol, bog'liq mavzular."""
    path = root / "glossary.yaml"
    if not path.exists():
        return ()
    rel = reader.rel(path)
    raw = reader.yaml(path, {"terms": list})
    line = raw["__lines__"].get("terms")
    seen_slugs: set[str] = set()
    seen_terms: set[str] = set()
    result: list[GlossaryTermData] = []
    for entry in raw["terms"]:
        if not isinstance(entry, dict):
            raise ContentError(
                rel, line, "glossary: har atama obyekt (kalit: qiymat) bo'lishi kerak"
            )
        unknown = set(entry) - _GLOSSARY_KEYS
        if unknown:
            bad_key = sorted(map(str, unknown))[0]
            raise ContentError(rel, line, f"glossary: noma'lum kalit '{bad_key}'")
        missing = _GLOSSARY_REQUIRED - set(entry)
        if missing:
            raise ContentError(rel, line, f"glossary: '{sorted(missing)[0]}' kaliti yo'q")
        slug, term, definition = entry["slug"], entry["term"], entry["definition"]
        if not isinstance(slug, str) or not _GLOSSARY_SLUG_RE.match(slug):
            raise ContentError(rel, line, f"glossary: slug '{slug!r}' (a-z, 0-9, '-', 64 gacha)")
        if not isinstance(term, str) or not term.strip() or len(term.strip()) > 120:
            raise ContentError(rel, line, f"glossary: {slug} — 'term' 1..120 belgi bo'lishi kerak")
        if not isinstance(definition, str) or not definition.strip():
            raise ContentError(rel, line, f"glossary: {slug} — 'definition' bo'sh")
        if slug in seen_slugs:
            raise ContentError(rel, line, f"glossary: slug takrorlangan: {slug}")
        seen_slugs.add(slug)
        norm_term = term.strip().casefold()
        if norm_term in seen_terms:
            raise ContentError(rel, line, f"glossary: atama takrorlangan: {term.strip()}")
        seen_terms.add(norm_term)
        example_raw = entry.get("example", "")
        if not isinstance(example_raw, str):
            raise ContentError(rel, line, f"glossary: {slug} — 'example' matn bo'lishi kerak")
        topics_raw = entry.get("topics", [])
        if not isinstance(topics_raw, list) or not all(isinstance(c, str) for c in topics_raw):
            raise ContentError(rel, line, f"glossary: {slug} — 'topics' mavzu kodlari ro'yxati")
        cleaned_topics: list[str] = []
        for code in topics_raw:
            code_clean = code.strip()
            if code_clean not in topic_codes:
                raise ContentError(rel, line, f"glossary: {slug} — noma'lum mavzu '{code_clean}'")
            if code_clean not in cleaned_topics:
                cleaned_topics.append(code_clean)
        result.append(
            GlossaryTermData(
                slug=slug,
                term=term.strip(),
                definition=definition.strip(),
                example=example_raw.strip(),
                topics=tuple(cleaned_topics),
            )
        )
    return tuple(result)


def _glossary_target(rel: str, line: int, raw: str) -> str:
    if "|" in raw:
        display, target = raw.split("|", 1)
        if not display.strip() or not target.strip() or "|" in target:
            raise ContentError(rel, line, "glossariy havolasi: '[[atama]]' yoki '[[matn|atama]]'")
        return target.strip()
    if not raw.strip():
        raise ContentError(rel, line, "glossariy havolasi bo'sh")
    return raw.strip()


def _validate_glossary_refs(
    refs: list[tuple[str, int, str]], glossary: tuple[GlossaryTermData, ...]
) -> None:
    if not refs:
        return
    lookup = {g.slug.casefold() for g in glossary} | {g.term.strip().casefold() for g in glossary}
    for rel, line_no, raw_ref in refs:
        target = _glossary_target(rel, line_no, raw_ref)
        if target.casefold() not in lookup:
            raise ContentError(rel, line_no, f"glossariyda '{target}' atamasi topilmadi")


def _sync_glossary(
    course: Course, glossary: tuple[GlossaryTermData, ...], report: ImportReport
) -> None:
    existing = {g.slug: g for g in GlossaryTerm.objects.filter(course=course)}
    wanted = {g.slug: g for g in glossary}
    stale = [g.pk for slug, g in existing.items() if slug not in wanted]
    if stale:
        GlossaryTerm.objects.filter(pk__in=stale).delete()
        report.bump("deleted", "glossary", len(stale))
    for slug, item in wanted.items():
        values: dict[str, Any] = {
            "term": item.term,
            "definition": item.definition,
            "example": item.example,
            "topics": list(item.topics),
        }
        current = existing.get(slug)
        if current is None:
            GlossaryTerm.objects.create(course=course, slug=slug, **values)
            report.bump("created", "glossary")
        elif _sync(current, values):
            report.bump("updated", "glossary")
