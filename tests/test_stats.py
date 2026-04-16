from httpx import AsyncClient


async def test_dashboard_aggregates_correctly(
    client: AsyncClient, auth_headers: dict, sample_application_payload: dict
) -> None:
    company = await client.post("/companies", json={"name": "Acme"}, headers=auth_headers)
    cid = company.json()["id"]
    payload = {**sample_application_payload, "company_id": cid}

    # Three applications: applied / interview / rejected.
    a1 = await client.post("/applications", json=payload, headers=auth_headers)
    a2 = await client.post("/applications", json=payload, headers=auth_headers)
    a3 = await client.post("/applications", json=payload, headers=auth_headers)
    await client.patch(
        f"/applications/{a2.json()['id']}", json={"status": "interview"}, headers=auth_headers
    )
    await client.patch(
        f"/applications/{a3.json()['id']}", json={"status": "rejected"}, headers=auth_headers
    )
    assert a1.status_code == 201

    resp = await client.get("/stats/dashboard", headers=auth_headers)
    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] == 3
    assert body["by_status"]["applied"] == 1
    assert body["by_status"]["interview"] == 1
    assert body["by_status"]["rejected"] == 1
    # 2 of 3 responded (interview + rejected).
    assert body["response_rate"] == round(2 / 3, 4)
    assert body["interview_rate"] == round(1 / 3, 4)
