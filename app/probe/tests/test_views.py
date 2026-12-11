from typing import Any

import pytest
from httpx import AsyncClient, codes
from sqlalchemy.exc import OperationalError
from sqlalchemy.ext.asyncio import AsyncSession

from app.main import app
from app.probe.views import DATABASE_UNAVAILABLE


async def test_live_probe(client: AsyncClient) -> None:
    response = await client.get(app.url_path_for("live_probe"))

    assert response.status_code == codes.OK
    assert response.text == '"ok"'


async def test_health_probe(client: AsyncClient) -> None:
    response = await client.get(app.url_path_for("health_probe"))

    assert response.status_code == codes.OK
    assert response.text == '"app and database ok"'


async def test_health_probe_runs_database_query(
    client: AsyncClient,
    session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    executed: list[str] = []
    original_execute = session.execute

    async def recording_execute(statement: Any, *args: Any, **kwargs: Any) -> Any:
        executed.append(str(statement))
        return await original_execute(statement, *args, **kwargs)

    monkeypatch.setattr(session, "execute", recording_execute)

    response = await client.get(app.url_path_for("health_probe"))

    assert response.status_code == codes.OK
    assert executed == ["SELECT 1"]


async def test_health_probe_database_failure_returns_503(
    client: AsyncClient,
    session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def failing_execute(*args: Any, **kwargs: Any) -> None:
        raise OperationalError("SELECT 1", {}, Exception("connection refused"))

    monkeypatch.setattr(session, "execute", failing_execute)

    response = await client.get(app.url_path_for("health_probe"))

    assert response.status_code == codes.SERVICE_UNAVAILABLE
    assert response.json() == {"detail": DATABASE_UNAVAILABLE}
