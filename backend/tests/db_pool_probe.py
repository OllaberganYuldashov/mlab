"""#543 regressiya zondi: ASGI ostida N parallel so'rov, keyin shu jarayonning DB ulanishlari.

Alohida jarayonda ishga tushiriladi (`python -m tests.db_pool_probe <N>`): ulanishlar
`application_name` bo'yicha `pg_stat_activity` dan sanaladi. Natija — JSON: javob kodlari va
ulanishlar soni.
"""

from __future__ import annotations

import asyncio
import json
import sys
import uuid
from typing import Any

import django
from django.conf import settings

APP_NAME = f"mlab-pool-probe-{uuid.uuid4().hex[:8]}"


def _scope(host: str) -> dict[str, Any]:
    return {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": "GET",
        "scheme": "http",
        "path": "/readyz",
        "raw_path": b"/readyz",
        "query_string": b"",
        "root_path": "",
        "headers": [(b"host", host.encode())],
        "client": ("127.0.0.1", 1),
        "server": ("testserver", 80),
    }


def main(requests: int) -> dict[str, Any]:
    django.setup()
    # Ulanishlar hali ochilmagan: nom shu jarayonnikini ajratish uchun.
    settings.DATABASES["default"].setdefault("OPTIONS", {})["application_name"] = APP_NAME

    import psycopg
    from asgiref.testing import ApplicationCommunicator
    from django.core.asgi import get_asgi_application
    from django.db import connection

    app = get_asgi_application()
    host = next((h for h in settings.ALLOWED_HOSTS if h != "*"), "localhost")

    async def one() -> int:
        communicator: Any = ApplicationCommunicator(app, _scope(host))  # type: ignore[no-untyped-call]
        await communicator.send_input({"type": "http.request", "body": b"", "more_body": False})
        start = await communicator.receive_output(30)
        await communicator.receive_output(30)
        await communicator.wait(30)  # `response.close()` (request_finished) ham bajarilsin
        return int(start["status"])

    async def run_all() -> list[int]:
        return list(await asyncio.gather(*(one() for _ in range(requests))))

    statuses = asyncio.run(run_all())
    params = connection.get_connection_params()
    params.pop("pool", None)
    params.pop("application_name", None)
    with psycopg.connect(**params) as probe:
        row = probe.execute(
            "SELECT count(*) FROM pg_stat_activity WHERE application_name = %s", (APP_NAME,)
        ).fetchone()
    return {"statuses": sorted(set(statuses)), "connections": int(row[0]) if row else -1}


if __name__ == "__main__":
    print(json.dumps(main(int(sys.argv[1]))))
