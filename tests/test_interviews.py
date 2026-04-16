from httpx import AsyncClient


async def _create_application(
    client: AsyncClient, headers: dict, sample_application_payload: dict
) -> int:
    company = await client.post("/companies", json={"name": "Acme"}, headers=headers)
    payload = {**sample_application_payload, "company_id": company.json()["id"]}
    app_resp = await client.post("/applications", json=payload, headers=headers)
    return app_resp.json()["id"]


async def test_create_interview(
    client: AsyncClient, auth_headers: dict, sample_application_payload: dict
) -> None:
    aid = await _create_application(client, auth_headers, sample_application_payload)
    resp = await client.post(
        f"/applications/{aid}/interviews",
        json={
            "round_number": 1,
            "scheduled_at": "2026-05-01T10:00:00Z",
            "format": "video",
            "interviewer_name": "Alice",
        },
        headers=auth_headers,
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["format"] == "video"
    assert body["outcome"] == "pending"


async def test_update_interview_outcome(
    client: AsyncClient, auth_headers: dict, sample_application_payload: dict
) -> None:
    aid = await _create_application(client, auth_headers, sample_application_payload)
    iv = await client.post(
        f"/applications/{aid}/interviews",
        json={"scheduled_at": "2026-05-01T10:00:00Z", "format": "phone"},
        headers=auth_headers,
    )
    iid = iv.json()["id"]
    resp = await client.patch(
        f"/interviews/{iid}", json={"outcome": "passed"}, headers=auth_headers
    )
    assert resp.status_code == 200
    assert resp.json()["outcome"] == "passed"


async def test_delete_interview(
    client: AsyncClient, auth_headers: dict, sample_application_payload: dict
) -> None:
    aid = await _create_application(client, auth_headers, sample_application_payload)
    iv = await client.post(
        f"/applications/{aid}/interviews",
        json={"scheduled_at": "2026-05-01T10:00:00Z", "format": "onsite"},
        headers=auth_headers,
    )
    iid = iv.json()["id"]
    resp = await client.delete(f"/interviews/{iid}", headers=auth_headers)
    assert resp.status_code == 204
    follow_up = await client.get(f"/interviews/{iid}", headers=auth_headers)
    assert follow_up.status_code == 404
