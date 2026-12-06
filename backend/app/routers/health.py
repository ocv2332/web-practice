from typing import Literal

from fastapi import APIRouter

router = APIRouter(tags=["Health"])


@router.get("/health")
async def health_check() -> dict[str, Literal["ok"]]:
    return {"status": "ok"}
