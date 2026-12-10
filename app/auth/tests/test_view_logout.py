import time

from fastapi import status
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import api_messages
from app.auth.models import RefreshToken, User
from app.main import app
from app.tests.factories import UserFactory


async def test_logout_current_user_status_code(
    client: AsyncClient,
    default_user_headers: dict[str, str],
) -> None:
    response = await client.post(
        app.url_path_for("logout_current_user"),
        headers=default_user_headers,
    )

    assert response.status_code == status.HTTP_204_NO_CONTENT


async def test_logout_current_user_marks_all_refresh_tokens_used(
    client: AsyncClient,
    default_user_headers: dict[str, str],
    default_user: User,
    session: AsyncSession,
) -> None:
    refresh_tokens = ["blaxx", "blayy"]
    for refresh_token in refresh_tokens:
        session.add(
            RefreshToken(
                user_id=default_user.user_id,
                refresh_token=refresh_token,
                exp=int(time.time()) + 1000,
                used=False,
            )
        )
    await session.commit()

    await client.post(
        app.url_path_for("logout_current_user"),
        headers=default_user_headers,
    )

    tokens = (
        await session.scalars(
            select(RefreshToken).where(RefreshToken.user_id == default_user.user_id)
        )
    ).all()
    assert set(refresh_tokens) <= {token.refresh_token for token in tokens}
    assert all(token.used for token in tokens)


async def test_logout_current_user_does_not_touch_other_users_tokens(
    client: AsyncClient,
    default_user_headers: dict[str, str],
    session: AsyncSession,
) -> None:
    other_user = await UserFactory.create_async()
    session.add(
        RefreshToken(
            user_id=other_user.user_id,
            refresh_token="blaxx",
            exp=int(time.time()) + 1000,
            used=False,
        )
    )
    await session.commit()

    await client.post(
        app.url_path_for("logout_current_user"),
        headers=default_user_headers,
    )

    other_token = await session.scalar(
        select(RefreshToken).where(RefreshToken.refresh_token == "blaxx")
    )
    assert other_token is not None
    assert not other_token.used


async def test_logout_current_user_old_refresh_token_is_rejected(
    client: AsyncClient,
    default_user_headers: dict[str, str],
    default_user: User,
    session: AsyncSession,
) -> None:
    session.add(
        RefreshToken(
            user_id=default_user.user_id,
            refresh_token="blaxx",
            exp=int(time.time()) + 1000,
            used=False,
        )
    )
    await session.commit()

    await client.post(
        app.url_path_for("logout_current_user"),
        headers=default_user_headers,
    )

    response = await client.post(
        app.url_path_for("refresh_token"),
        json={
            "refresh_token": "blaxx",
        },
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert response.json() == {"detail": api_messages.REFRESH_TOKEN_ALREADY_USED}


async def test_logout_current_user_without_token_returns_401(
    client: AsyncClient,
) -> None:
    response = await client.post(app.url_path_for("logout_current_user"))

    assert response.status_code == status.HTTP_401_UNAUTHORIZED
    assert response.json() == {"detail": "Not authenticated"}
