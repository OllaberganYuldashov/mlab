"""AGR-07 (#381): A06-A10 mustaqil topshiriqlari va testlari to'liq tarkibda."""

from __future__ import annotations

from pathlib import Path

import pytest

from apps.grading.content import LabData, load_labs

CONTENT = Path(__file__).resolve().parents[3] / "content"
TARGET_CODES = tuple(f"A{n:02d}" for n in range(6, 11))
ALLOWED_DATASETS = frozenset({"iris", "wine", "breast_cancer", "digits"})


@pytest.fixture(scope="module")
def labs_by_code() -> dict[str, LabData]:
    return {lab.code: lab for lab in load_labs(CONTENT)}


@pytest.mark.parametrize("code", TARGET_CODES)
def test_agr_07_independent_a06_a10_structure_and_solutions(
    labs_by_code: dict[str, LabData], code: str
) -> None:
    lab = labs_by_code[code]
    assert lab.independent.strip(), f"{code}: mustaqil topshiriq sharti bo'sh"
    assert len(lab.independent_steps) == 3, f"{code}: 3 ta mustaqil qadam kutilgan"
    assert sum(step.points for step in lab.independent_steps) == 100, (
        f"{code}: mustaqil qadamlar ballari jami 100 bo'lishi kerak"
    )
    for step in lab.independent_steps:
        assert step.visible is not None, f"{code}/{step.key}: ko'rinadigan test yo'q"
        assert step.visible.strip(), f"{code}/{step.key}: ko'rinadigan test bo'sh"
        assert step.hidden.strip(), f"{code}/{step.key}: yashirin test bo'sh"

    lab_dir = next((CONTENT / "labs").glob(f"{code}-*"))
    sol_dir = lab_dir / "independent" / "solutions"
    assert (sol_dir / "solution.py").is_file(), f"{code}: independent/solutions/solution.py yo'q"
    assert (sol_dir / "wrong.py").is_file(), f"{code}: independent/solutions/wrong.py yo'q"

    for level, number, params in lab.variants:
        dataset = params.get("dataset")
        assert dataset in ALLOWED_DATASETS, f"{code} {level}-{number}: noma'lum dataset {dataset!r}"
