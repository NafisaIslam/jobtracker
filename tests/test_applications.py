from httpx import AsyncClient


async def _create_company(client: AsyncClient, headers: dict) -> int:
    resp = await client.post("/companies", json={"name": "Acme"}, headers=headers)
    return resp.json()["id"]


async def test_create_application(
    client: AsyncClient, auth_headers: dict, sample_application_payload: dict
) -> None:
    company_id = await _create_company(client, auth_headers)
    payload = {**sample_application_payload, "company_id": company_id}
    resp = await client.post("/applications", json=payload, headers=auth_headers)
    assert resp.status_code == 201
    body = resp.json()
    assert body["role_title"] == payload["role_title"]
    assert body["status"] == "applied"


async def test_create_application_unknown_company_rejected(
    client: AsyncClient, auth_headers: dict, sample_application_payload: dict
) -> None:
    payload = {**sample_application_payload, "company_id": 9999}
    resp = await client.post("/applications", json=payload, headers=auth_headers)
    assert resp.status_code == 400


async def test_list_applications(
    client: AsyncClient, auth_headers: dict, sample_application_payload: dict
) -> None:
    company_id = await _create_company(client, auth_headers)
    payload = {**sample_application_payload, "company_id": company_id}
    await client.post("/applications", json=payload, headers=auth_headers)
    await client.post(
        "/applications", json={**payload, "role_title": "Other"}, headers=auth_headers
    )
    resp = await client.get("/applications", headers=auth_headers)
    assert resp.status_code == 200
    assert len(resp.json()) == 2


async def test_filter_applications_by_status(
    client: AsyncClient, auth_headers: dict, sample_application_payload: dict
) -> None:
    company_id = await _create_company(client, auth_headers)
    payload = {**sample_application_payload, "company_id": company_id}
    a = await client.post("/applications", json=payload, headers=auth_headers)
    await client.post("/applications", json=payload, headers=auth_headers)
    await client.patch(
        f"/applications/{a.json()['id']}", json={"status": "offer"}, headers=auth_headers
    )
    resp = await client.get("/applications?status=offer", headers=auth_headers)
    assert resp.status_code == 200
    assert len(resp.json()) == 1
    assert resp.json()[0]["status"] == "offer"


async def test_get_application(
    client: AsyncClient, auth_headers: dict, sample_application_payload: dict
) -> None:
    company_id = await _create_company(client, auth_headers)
    payload = {**sample_application_payload, "company_id": company_id}
    created = await client.post("/applications", json=payload, headers=auth_headers)
    aid = created.json()["id"]
    resp = await client.get(f"/applications/{aid}", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["id"] == aid


async def test_delete_application(
    client: AsyncClient, auth_headers: dict, sample_application_payload: dict
) -> None:
    company_id = await _create_company(client, auth_headers)
    payload = {**sample_application_payload, "company_id": company_id}
    created = await client.post("/applications", json=payload, headers=auth_headers)
    aid = created.json()["id"]
    resp = await client.delete(f"/applications/{aid}", headers=auth_headers)
    assert resp.status_code == 204


async def test_application_timeline(
    client: AsyncClient, auth_headers: dict, sample_application_payload: dict
) -> None:
    company_id = await _create_company(client, auth_headers)
    payload = {**sample_application_payload, "company_id": company_id}
    created = await client.post("/applications", json=payload, headers=auth_headers)
    aid = created.json()["id"]
    await client.post(
        f"/applications/{aid}/interviews",
        json={"scheduled_at": "2026-05-01T10:00:00Z", "format": "video"},
        headers=auth_headers,
    )
    await client.post(
        f"/applications/{aid}/reminders",
        json={"due_date": "2026-04-22T09:00:00Z", "message": "Send thank-you note"},
        headers=auth_headers,
    )
    resp = await client.get(f"/applications/{aid}/timeline", headers=auth_headers)
    assert resp.status_code == 200
    body = resp.json()
    assert len(body["interviews"]) == 1
    assert len(body["reminders"]) == 1
