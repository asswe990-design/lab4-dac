from .conftest import auth


def make_resource(client, h, title="Отчёт"):
    return client.post("/api/resources", json={"title": title, "content": "секрет"}, headers=h).json()["id"]


def grant(client, h, rid, login, **flags):
    body = {"login": login, "can_read": False, "can_update": False, "can_delete": False, **flags}
    return client.put(f"/api/resources/{rid}/permissions", json=body, headers=h)


def test_owner_grants_read_and_grantee_gets_access(client):
    owner, bob = auth(client, "owner"), auth(client, "bob")
    rid = make_resource(client, owner)
    assert client.get(f"/api/resources/{rid}", headers=bob).status_code == 403
    assert grant(client, owner, rid, "bob", can_read=True).status_code == 200
    r = client.get(f"/api/resources/{rid}", headers=bob)
    assert r.status_code == 200 and r.json()["content"] == "секрет"


def test_user_without_rights_is_denied(client):
    owner, eve = auth(client, "owner"), auth(client, "eve")
    rid = make_resource(client, owner)
    assert client.get(f"/api/resources/{rid}", headers=eve).status_code == 403
    assert client.put(f"/api/resources/{rid}", json={"title": "x", "content": "y"}, headers=eve).status_code == 403
    assert client.delete(f"/api/resources/{rid}", headers=eve).status_code == 403


def test_only_owner_can_grant(client):
    owner, bob, eve = auth(client, "owner"), auth(client, "bob"), auth(client, "eve")
    rid = make_resource(client, owner)
    grant(client, owner, rid, "bob", can_read=True, can_update=True, can_delete=True)
    # получатель всех прав не может передать их дальше
    assert grant(client, bob, rid, "eve", can_read=True).status_code == 403
    assert client.get(f"/api/resources/{rid}", headers=eve).status_code == 403


def test_update_and_delete_rights(client):
    owner, bob = auth(client, "owner"), auth(client, "bob")
    rid = make_resource(client, owner)
    grant(client, owner, rid, "bob", can_update=True)
    assert client.put(f"/api/resources/{rid}", json={"title": "Новое", "content": "z"}, headers=bob).status_code == 200
    assert client.delete(f"/api/resources/{rid}", headers=bob).status_code == 403
    grant(client, owner, rid, "bob", can_delete=True)
    assert client.delete(f"/api/resources/{rid}", headers=bob).status_code == 200
    assert client.get(f"/api/resources/{rid}", headers=owner).status_code == 404


def test_revoke_permission(client):
    owner, bob = auth(client, "owner"), auth(client, "bob")
    rid = make_resource(client, owner)
    grant(client, owner, rid, "bob", can_read=True)
    assert client.get(f"/api/resources/{rid}", headers=bob).status_code == 200
    assert client.delete(f"/api/resources/{rid}/permissions/bob", headers=owner).status_code == 200
    assert client.get(f"/api/resources/{rid}", headers=bob).status_code == 403


def test_unauthenticated_request_rejected(client):
    assert client.get("/api/resources").status_code == 401
    assert client.get("/api/resources/1").status_code == 401
