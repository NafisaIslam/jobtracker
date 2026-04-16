from httpx import AsyncClient


async def _create_application(
    client: AsyncClient, headers: dict, sample_application_payload: dict
) -> int:
    company = await client.post("/companies", json={"name": "Acme"}, headers=headers)
    payload = {**sample_application_payload, "company_id": company.json()["id"]}
    app_resp = await client.post("/applications", json=payload, headers=headers)
    return app_resp.json()["id"]


async def test_create_reminder(
    client: AsyncClient, auth_headers: dict, sample_application_payload: dict
) -> None:
    aid = await _create_application(client, auth_headers, sample_application_payload)
    resp = await client.post(
        f"/applications/{aid}/reminders",
        json={"due_date": "2026-04-22T09:00:00Z", "message": "Follow up"},
        headers=auth_headers,
    )
    assert resp.status_code == 201
    assert resp.json()["completed"] is False


async def test_complete_reminder(
    client: AsyncClient, auth_headers: dict, sample_application_payload: dict
) -> None:
    aid = await _create_application(client, auth_headers, sample_application_payload)
    rem = await client.post(
        f"/applications/{aid}/reminders",
        json={"due_date": "2026-04-22T09:00:00Z", "message": "Follow up"},
        headers=auth_headers,
    )
    rid = rem.json()["id"]
    resp = await client.patch(f"/reminders/{rid}/complete", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["completed"] is True


async def test_list_pending_excludes_completed(
    client: AsyncClient, auth_headers: dict, sample_application_payload: dict
) -> None:
    aid = await _create_application(client, auth_headers, sample_application_payload)
    a = await client.post(
        f"/applications/{aid}/reminders",
        json={"due_date": "2026-04-22T09:00:00Z", "message": "A"},
        headers=auth_headers,
    )
    await client.post(
        f"/applications/{aid}/reminders",
        json={"due_date": "2026-04-23T09:00:00Z", "message": "B"},
        headers=auth_headers,
    )
    await client.patch(f"/reminders/{a.json()['id']}/complete", headers=auth_headers)
    resp = await client.get("/reminders", headers=auth_headers)
    assert resp.status_code == 200
    assert len(resp.json()) == 1
    assert resp.json()[0]["message"] == "B"
