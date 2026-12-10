import logging
import typing

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database_session import new_async_session

logger = logging.getLogger(__name__)

router = APIRouter()

DATABASE_UNAVAILABLE = "Database unavailable"


@router.get("/live", response_model=str)
async def live_probe() -> typing.Literal["ok"]:
    return "ok"


@router.get(
    "/health",
    response_model=str,
    responses={
        503: {
            "description": "Database query failed",
            "content": {
                "application/json": {"example": {"detail": DATABASE_UNAVAILABLE}}
            },
        }
    },
)
async def health_probe(
    session: AsyncSession = Depends(new_async_session),
) -> typing.Literal["app and database ok"]:
    try:
        await session.execute(text("SELECT 1"))
    except SQLAlchemyError, OSError:
        logger.exception("health probe database query failed")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=DATABASE_UNAVAILABLE,
        )
    return "app and database ok"
