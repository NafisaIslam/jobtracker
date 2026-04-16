from httpx import AsyncClient


async def test_register_creates_user(client: AsyncClient) -> None:
    resp = await client.post(
        "/auth/register",
        json={"email": "new@example.com", "password": "password123", "full_name": "New"},
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["email"] == "new@example.com"
    assert "id" in body


async def test_register_duplicate_email_rejected(client: AsyncClient) -> None:
    payload = {"email": "dup@example.com", "password": "password123"}
    first = await client.post("/auth/register", json=payload)
    assert first.status_code == 201
    second = await client.post("/auth/register", json=payload)
    assert second.status_code == 409


async def test_register_short_password_rejected(client: AsyncClient) -> None:
    resp = await client.post(
        "/auth/register", json={"email": "short@example.com", "password": "abc"}
    )
    assert resp.status_code == 422


async def test_login_returns_tokens(client: AsyncClient) -> None:
    await client.post(
        "/auth/register", json={"email": "li@example.com", "password": "password123"}
    )
    resp = await client.post(
        "/auth/login", json={"email": "li@example.com", "password": "password123"}
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["access_token"]
    assert body["refresh_token"]
    assert body["token_type"] == "bearer"


async def test_login_wrong_password_rejected(client: AsyncClient) -> None:
    await client.post(
        "/auth/register", json={"email": "wp@example.com", "password": "password123"}
    )
    resp = await client.post(
        "/auth/login", json={"email": "wp@example.com", "password": "wrong-password"}
    )
    assert resp.status_code == 401


async def test_refresh_issues_new_tokens(client: AsyncClient) -> None:
    await client.post(
        "/auth/register", json={"email": "rt@example.com", "password": "password123"}
    )
    login = await client.post(
        "/auth/login", json={"email": "rt@example.com", "password": "password123"}
    )
    refresh_token = login.json()["refresh_token"]
    resp = await client.post("/auth/refresh", json={"refresh_token": refresh_token})
    assert resp.status_code == 200
    assert resp.json()["access_token"]


async def test_me_without_token_rejected(client: AsyncClient) -> None:
    resp = await client.get("/auth/me")
    assert resp.status_code == 401


async def test_me_with_token_returns_user(client: AsyncClient, auth_headers: dict) -> None:
    resp = await client.get("/auth/me", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["email"] == "user@example.com"
