from httpx import AsyncClient


async def test_create_company(
    client: AsyncClient, auth_headers: dict, sample_company_payload: dict
) -> None:
    resp = await client.post("/companies", json=sample_company_payload, headers=auth_headers)
    assert resp.status_code == 201
    body = resp.json()
    assert body["name"] == "Acme GmbH"
    assert body["id"]


async def test_list_companies(
    client: AsyncClient, auth_headers: dict, sample_company_payload: dict
) -> None:
    await client.post("/companies", json=sample_company_payload, headers=auth_headers)
    await client.post(
        "/companies", json={**sample_company_payload, "name": "Beta AG"}, headers=auth_headers
    )
    resp = await client.get("/companies", headers=auth_headers)
    assert resp.status_code == 200
    assert len(resp.json()) == 2


async def test_search_companies(
    client: AsyncClient, auth_headers: dict, sample_company_payload: dict
) -> None:
    await client.post("/companies", json=sample_company_payload, headers=auth_headers)
    await client.post(
        "/companies", json={**sample_company_payload, "name": "Beta AG"}, headers=auth_headers
    )
    resp = await client.get("/companies?search=acme", headers=auth_headers)
    assert resp.status_code == 200
    assert len(resp.json()) == 1
    assert resp.json()[0]["name"] == "Acme GmbH"


async def test_get_company(
    client: AsyncClient, auth_headers: dict, sample_company_payload: dict
) -> None:
    created = await client.post("/companies", json=sample_company_payload, headers=auth_headers)
    cid = created.json()["id"]
    resp = await client.get(f"/companies/{cid}", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["id"] == cid


async def test_update_company(
    client: AsyncClient, auth_headers: dict, sample_company_payload: dict
) -> None:
    created = await client.post("/companies", json=sample_company_payload, headers=auth_headers)
    cid = created.json()["id"]
    resp = await client.patch(
        f"/companies/{cid}", json={"location": "Munich"}, headers=auth_headers
    )
    assert resp.status_code == 200
    assert resp.json()["location"] == "Munich"


async def test_delete_company(
    client: AsyncClient, auth_headers: dict, sample_company_payload: dict
) -> None:
    created = await client.post("/companies", json=sample_company_payload, headers=auth_headers)
    cid = created.json()["id"]
    resp = await client.delete(f"/companies/{cid}", headers=auth_headers)
    assert resp.status_code == 204
    follow_up = await client.get(f"/companies/{cid}", headers=auth_headers)
    assert follow_up.status_code == 404


async def test_cannot_access_other_users_company(
    client: AsyncClient, auth_headers: dict, sample_company_payload: dict
) -> None:
    created = await client.post("/companies", json=sample_company_payload, headers=auth_headers)
    cid = created.json()["id"]
    # Register and log in as a different user.
    await client.post(
        "/auth/register", json={"email": "other@example.com", "password": "password123"}
    )
    login = await client.post(
        "/auth/login", json={"email": "other@example.com", "password": "password123"}
    )
    other_headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    resp = await client.get(f"/companies/{cid}", headers=other_headers)
    assert resp.status_code == 404  # 404 (not 403) — don't leak existence
