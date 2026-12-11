"""#555 (NFR-01, ADM-02, INT-04; ARX-12): IntegrityNote va AuditLog indekslari."""

from __future__ import annotations

import pytest
from django.db import connection
from django.db.migrations.executor import MigrationExecutor

pytestmark = pytest.mark.django_db

INDEXES = {
    "labs_integritynote": {
        "labs_intnote_student_idx": ["student_id"],
        "labs_intnote_author_idx": ["author_id"],
    },
    "audit_auditlog": {"audit_action_created_idx": ["action", "created_at"]},
}


def _indexes(table: str) -> dict[str, list[str]]:
    with connection.cursor() as cursor:
        constraints = connection.introspection.get_constraints(cursor, table)
    return {name: info["columns"] for name, info in constraints.items() if info["index"]}


def test_nfr_01_555_indexes_exist_in_database() -> None:
    for table, expected in INDEXES.items():
        found = _indexes(table)
        for name, columns in expected.items():
            assert found.get(name) == columns, (table, name)


@pytest.mark.django_db(transaction=True)
def test_nfr_01_555_index_migrations_are_reversible() -> None:
    steps = [
        (("labs", "0005_dataset_work_protect"), ("labs", "0006_integrity_note_indexes_555")),
        (("audit", "0012_submission_regraded_action"), ("audit", "0013_action_index_555")),
    ]
    executor = MigrationExecutor(connection)
    for before, _ in steps:
        executor.migrate([before])
        executor.loader.build_graph()
    assert "labs_intnote_student_idx" not in _indexes("labs_integritynote")
    assert "audit_action_created_idx" not in _indexes("audit_auditlog")
    for _, after in steps:
        executor.migrate([after])
        executor.loader.build_graph()
    test_nfr_01_555_indexes_exist_in_database()
