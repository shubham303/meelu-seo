import uuid

from src.settings import settings
from tests.conftest import signup

PDF = b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n"


def new_email(tag: str) -> str:
    return f"{tag}-{uuid.uuid4().hex[:10]}@example.com"


async def client_id_of(client, email: str) -> str:
    r = await client.get("/api/v1/admin/clients", params={"q": email})
    rows = r.json()["data"]
    assert [row["email"] for row in rows] == [email]
    return rows[0]["userId"]


async def test_client_portal_flow(client, monkeypatch):
    admin = new_email("admin")
    customer = new_email("customer")
    monkeypatch.setattr(settings, "meelu_admin_emails", admin)

    await signup(client, customer, name="Dana Client", plan="free")
    r = await client.get("/api/v1/portal/me")
    assert r.json()["data"] == {"email": customer, "name": "Dana Client", "website": None}
    r = await client.get("/api/v1/portal/reports")
    assert r.json()["data"] == []
    r = await client.get("/api/v1/admin/clients")
    assert r.status_code == 403

    r = await client.post(
        "/api/v1/portal/files",
        files={"file": ("../price list.xlsx", b"rows", "application/vnd.ms-excel")},
        data={"note": "  2027 prices  "},
    )
    assert r.status_code == 201, r.text
    upload = r.json()["data"]
    assert upload["fileName"] == "price list.xlsx"
    assert upload["note"] == "2027 prices"
    assert upload["status"] == "received"
    assert upload["byteSize"] == 4
    assert "data" not in upload

    r = await client.post("/api/v1/portal/files", files={"file": ("empty.txt", b"", "text/plain")})
    assert r.status_code == 422

    r = await client.get(f"/api/v1/portal/files/{upload['id']}/file")
    assert r.status_code == 200
    assert r.content == b"rows"
    assert r.headers["content-disposition"].startswith("attachment;")

    await signup(client, admin, plan="free")
    customer_id = await client_id_of(client, customer)
    r = await client.get("/api/v1/admin/clients", params={"q": customer})
    row = r.json()["data"][0]
    assert (row["reports"], row["files"], row["newFiles"]) == (0, 1, 1)
    r = await client.get("/api/v1/admin/clients", params={"q": admin})
    assert r.json()["data"] == []

    r = await client.patch(
        f"/api/v1/admin/clients/{customer_id}", json={"website": "https://Bright.example/about"}
    )
    assert r.json()["data"]["website"] == "bright.example"

    r = await client.post(
        f"/api/v1/admin/clients/{customer_id}/reports",
        files={"file": ("notes.txt", b"not a pdf", "text/plain")},
        data={"title": "November report"},
    )
    assert r.status_code == 422

    r = await client.post(
        f"/api/v1/admin/clients/{customer_id}/reports",
        files={"file": ("nov.pdf", PDF, "application/pdf")},
        data={"title": " November report ", "kind": "monthly"},
    )
    assert r.status_code == 201, r.text
    report = r.json()["data"]
    assert report["title"] == "November report"
    assert report["fileName"] == "nov.pdf"
    assert report["sharedByName"] == "Test User"

    r = await client.get(f"/api/v1/admin/clients/{customer_id}/files")
    assert [f["id"] for f in r.json()["data"]] == [upload["id"]]
    r = await client.get(f"/api/v1/admin/clients/{customer_id}/files/{upload['id']}/file")
    assert r.content == b"rows"
    r = await client.patch(
        f"/api/v1/admin/clients/{customer_id}/files/{upload['id']}", json={"status": "seen"}
    )
    assert r.json()["data"]["status"] == "seen"

    await signup(client, customer, name="Dana Client", plan="free")
    r = await client.get("/api/v1/portal/me")
    assert r.json()["data"]["website"] == "bright.example"
    r = await client.get("/api/v1/portal/reports")
    assert [x["id"] for x in r.json()["data"]] == [report["id"]]
    r = await client.get(f"/api/v1/portal/reports/{report['id']}")
    assert r.json()["data"]["title"] == "November report"
    r = await client.get(f"/api/v1/portal/reports/{report['id']}/file")
    assert r.content == PDF
    assert r.headers["content-type"] == "application/pdf"
    assert r.headers["content-disposition"].startswith("inline;")
    r = await client.get(f"/api/v1/portal/reports/{report['id']}/file", params={"download": "true"})
    assert r.headers["content-disposition"].startswith("attachment;")

    r = await client.delete(f"/api/v1/portal/files/{upload['id']}")
    assert r.status_code == 409

    other = new_email("other")
    await signup(client, other, plan="free")
    r = await client.get(f"/api/v1/portal/reports/{report['id']}")
    assert r.status_code == 404
    r = await client.get(f"/api/v1/portal/files/{upload['id']}/file")
    assert r.status_code == 404
    r = await client.post("/api/v1/portal/files", files={"file": ("a.txt", b"hi", "text/plain")})
    mine = r.json()["data"]
    r = await client.delete(f"/api/v1/portal/files/{mine['id']}")
    assert r.json()["data"] == {"id": mine["id"], "deleted": True}
    r = await client.get("/api/v1/portal/files")
    assert r.json()["data"] == []

    await signup(client, admin, plan="free")
    r = await client.delete(f"/api/v1/admin/clients/{customer_id}/reports/{report['id']}")
    assert r.json()["data"] == {"id": report["id"], "deleted": True}
    r = await client.get(f"/api/v1/admin/clients/{customer_id}/reports")
    assert r.json()["data"] == []
