"""Health check used by people, and later by the hosting platform."""

from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(tags=["health"])


class HealthResponse(BaseModel):
    """The body returned by the health check."""

    status: Literal["ok"] = "ok"


@router.get("/healthz")
async def healthz() -> HealthResponse:
    """Report that the web process is running.

    This does not check a database or model provider, because neither exists yet.
    """
    return HealthResponse()
