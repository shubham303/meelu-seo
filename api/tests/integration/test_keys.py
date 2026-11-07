from tests.conftest import signup


async def test_keys_crud(client, email):
    await signup(client, email)

    r = await client.post("/api/v1/keys", json={})
    assert r.status_code == 201
    created = r.json()["data"]
    assert created["name"] == "API key"
    assert set(created) == {"id", "name", "preview", "lastUsedAt", "createdAt", "updatedAt", "key"}

    r = await client.get("/api/v1/keys")
    keys = r.json()["data"]
    assert [k["id"] for k in keys] == [created["id"]]

    r = await client.delete(f"/api/v1/keys/{created['id']}")
    assert r.status_code == 200
    assert r.json() == {"data": {"id": created["id"], "deleted": True}}

    r = await client.delete(f"/api/v1/keys/{created['id']}")
    assert r.status_code == 404
    assert r.json() == {"error": {"message": "Not found"}}

    r = await client.get("/api/v1/keys")
    assert r.json()["data"] == []
