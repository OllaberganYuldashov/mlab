"""API javoblari brauzer va proksi keshida qolmaydi (SRS 7; #320 xavfsizlik ko'rigi)."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from asgiref.sync import iscoroutinefunction, markcoroutinefunction
from django.http import HttpRequest, HttpResponse


class ApiNoStoreMiddleware:
    """`/api/*` javobiga default `Cache-Control: no-store`: kompyuter xonasida brauzer umumiy.

    View o'zi `Cache-Control` qo'ygan bo'lsa (ma'ruza rasmi, dataset fayli) — o'zgartirilmaydi.
    Sync va async (#475 kabi): ASGI'da faqat-sinxron middleware zanjirni bitta thread'ga tiqadi.
    """

    sync_capable = True
    async_capable = True

    def __init__(self, get_response: Callable[[HttpRequest], Any]) -> None:
        self.get_response = get_response
        self._is_async = iscoroutinefunction(get_response)
        if self._is_async:
            markcoroutinefunction(self)

    def __call__(self, request: HttpRequest) -> Any:
        if self._is_async:
            return self.__acall__(request)
        return self._mark(request, self.get_response(request))

    async def __acall__(self, request: HttpRequest) -> HttpResponse:
        return self._mark(request, await self.get_response(request))

    @staticmethod
    def _mark(request: HttpRequest, response: HttpResponse) -> HttpResponse:
        if request.path.startswith("/api/"):
            response.headers.setdefault("Cache-Control", "no-store")
        return response
