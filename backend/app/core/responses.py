from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from fastapi import Request
from fastapi.responses import JSONResponse


class AppError(Exception):
    def __init__(
        self,
        code: str,
        message: str,
        status_code: int = 400,
        details: Optional[List[Dict[str, Any]]] = None,
    ) -> None:
        self.code = code
        self.message = message
        self.status_code = status_code
        self.details = details or []
        super().__init__(message)


def _meta(request: Optional[Request] = None) -> Dict[str, Any]:
    return {
        "request_id": getattr(request.state, "request_id", None) if request else None,
        "timestamp_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
    }


def success_response(data: Any, request: Optional[Request] = None, status_code: int = 200) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"success": True, "data": data, "meta": _meta(request)},
    )


def paginated_response(
    items: List[Any],
    page: int,
    page_size: int,
    total_items: int,
    request: Optional[Request] = None,
) -> JSONResponse:
    total_pages = max(1, (total_items + page_size - 1) // page_size)
    return JSONResponse(
        status_code=200,
        content={
            "success": True,
            "data": items,
            "pagination": {
                "page": page,
                "page_size": page_size,
                "total_items": total_items,
                "total_pages": total_pages,
                "has_next": page < total_pages,
            },
            "meta": _meta(request),
        },
    )


def error_response(exc: AppError, request: Optional[Request] = None) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "error": {
                "code": exc.code,
                "message": exc.message,
                "details": exc.details,
            },
            "meta": _meta(request),
        },
    )
