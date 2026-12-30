from .conftest import png_bytes

H = {"X-Requested-With": "samajh"}
PW = "Strong-Pass-123"


async def signup(c, email="a@x.com"):
    r = await c.post("/api/v1/auth/register", json={"email": email, "name": "Ali", "password": PW})
    assert r.status_code == 201, r.text
    return r.json()["access_token"]


def auth(t):
    return {"Authorization": f"Bearer {t}"}


async def test_register_login_me(client):
    t = await signup(client)
    me = await client.get("/api/v1/auth/me", headers=auth(t))
    assert me.status_code == 200 and me.json()["email"] == "a@x.com" and me.json()["role"] == "user"
    r = await client.post("/api/v1/auth/login", json={"email": "a@x.com", "password": PW})
    assert r.status_code == 200


async def test_weak_password_rejected(client):
    r = await client.post("/api/v1/auth/register", json={"email": "b@x.com", "name": "Bo", "password": "alllowercase1"})
    assert r.status_code == 422 and "needs_mixed_case" in r.text


async def test_wrong_password_same_error_and_lockout(client):
    await signup(client)
    for _ in range(5):
        r = await client.post("/api/v1/auth/login", json={"email": "a@x.com", "password": "wrong-Pass-1"})
        assert r.status_code == 401
    r = await client.post("/api/v1/auth/login", json={"email": "a@x.com", "password": PW})
    assert r.status_code == 429                      # locked even with the right password
    r = await client.post("/api/v1/auth/login", json={"email": "nobody@x.com", "password": "x"})
    assert r.status_code == 401 and r.json()["detail"] == "invalid_credentials"


async def test_protected_routes_need_token(client):
    assert (await client.get("/api/v1/documents")).status_code == 401
    assert (await client.get("/api/v1/admin/stats")).status_code == 401


async def test_refresh_rotation_and_csrf(client):
    await signup(client)
    assert (await client.post("/api/v1/auth/refresh")).status_code == 403        # no CSRF header
    old = client.cookies.get("samajh_refresh")
    r = await client.post("/api/v1/auth/refresh", headers=H)
    assert r.status_code == 200
    client.cookies.set("samajh_refresh", old)                                      # replay the OLD token
    assert (await client.post("/api/v1/auth/refresh", headers=H)).status_code == 401


async def test_logout_revokes_access_token(client):
    t = await signup(client)
    assert (await client.post("/api/v1/auth/logout", headers={**H, **auth(t)})).status_code == 204
    assert (await client.get("/api/v1/auth/me", headers=auth(t))).status_code == 401


async def test_upload_demo_quota_and_ownership(client):
    t1 = await signup(client, "u1@x.com")
    t2 = await signup(client, "u2@x.com")
    f = {"file": ("p.png", png_bytes(), "image/png")}
    r = await client.post("/api/v1/documents", files=f, data={"hint": "lab"}, headers=auth(t1))
    assert r.status_code == 201 and r.json()["is_demo"] and r.json()["doc_type"] == "lab"
    did = r.json()["id"]
    # another user must not see it (IDOR) -> 404
    assert (await client.get(f"/api/v1/documents/{did}", headers=auth(t2))).status_code == 404
    assert (await client.get(f"/api/v1/documents/{did}", headers=auth(t1))).status_code == 200
    await client.post("/api/v1/documents", files=f, headers=auth(t1))
    assert (await client.post("/api/v1/documents", files=f, headers=auth(t1))).status_code == 429   # quota=2


async def test_upload_rejects_non_images(client):
    t = await signup(client)
    r = await client.post("/api/v1/documents", files={"file": ("x.png", b"<?php evil ?>", "image/png")}, headers=auth(t))
    assert r.status_code == 415


async def test_admin_flow(client):
    u = await signup(client, "victim@x.com")
    r = await client.post("/api/v1/auth/login", json={"email": "admin@test.dev", "password": "AdminPass12345"})
    a = r.json()["access_token"]
    assert (await client.get("/api/v1/admin/stats", headers=auth(u))).status_code == 403   # normal user blocked
    assert (await client.get("/api/v1/admin/stats", headers=auth(a))).status_code == 200
    users = (await client.get("/api/v1/admin/users?q=victim", headers=auth(a))).json()
    uid = users["items"][0]["id"]
    r = await client.patch(f"/api/v1/admin/users/{uid}", json={"is_active": False}, headers=auth(a))
    assert r.status_code == 200
    assert (await client.get("/api/v1/auth/me", headers=auth(u))).status_code == 401       # kicked immediately
    me = (await client.get("/api/v1/auth/me", headers=auth(a))).json()
    assert (await client.patch(f"/api/v1/admin/users/{me['id']}", json={"is_active": False}, headers=auth(a))).status_code == 400
    assert (await client.get("/api/v1/admin/audit", headers=auth(a))).json()["total"] > 0


async def test_security_headers_and_samples(client):
    r = await client.get("/api/v1/samples/bill")
    assert r.status_code == 200 and r.headers["x-content-type-options"] == "nosniff"
    assert (await client.get("/api/v1/samples/../etc")).status_code in (404, 307)


async def test_mobile_login_gets_refresh_token_in_body(client):
    """The Expo app sends X-Client: mobile, keeps the refresh token in secure storage and sends it back in the body."""
    H = {"X-Requested-With": "samajh", "X-Client": "mobile"}
    r = await client.post("/api/v1/auth/register", headers=H,
                          json={"email": "m@load.example.com", "name": "Mobile User", "password": "Strong-Pass-12345"})
    assert r.status_code == 201
    body = r.json()
    assert body["refresh_token"] and "set-cookie" not in r.headers          # no cookie for mobile
    # rotation works with the token in the body, and the old one dies
    r2 = await client.post("/api/v1/auth/refresh", headers=H, json={"refresh_token": body["refresh_token"]})
    assert r2.status_code == 200 and r2.json()["refresh_token"] != body["refresh_token"]
    client.cookies.clear()
    r3 = await client.post("/api/v1/auth/refresh", headers=H, json={"refresh_token": body["refresh_token"]})
    assert r3.status_code == 401
    # logout with the body token revokes it
    new = r2.json()
    out = await client.post("/api/v1/auth/logout", headers={**H, "Authorization": f"Bearer {new['access_token']}"},
                            json={"refresh_token": new["refresh_token"]})
    assert out.status_code == 204
    r4 = await client.post("/api/v1/auth/refresh", headers=H, json={"refresh_token": new["refresh_token"]})
    assert r4.status_code == 401


async def test_browser_login_still_uses_cookie_not_body(client):
    r = await client.post("/api/v1/auth/register", headers={"X-Requested-With": "samajh"},
                          json={"email": "b@load.example.com", "name": "Web User", "password": "Strong-Pass-12345"})
    assert r.status_code == 201 and r.json()["refresh_token"] is None and "samajh_refresh" in r.headers["set-cookie"]


async def test_samples_in_other_languages_keep_printed_text_and_translations(client):
    """Arabic / French sample papers: printed text in `o`, English translation in `en`, plus Urdu and Roman."""
    for kind, src in (("ar", "ar"), ("fr", "fr")):
        r = await client.get(f"/api/v1/samples/{kind}")
        assert r.status_code == 200
        d = r.json()
        assert d["src"] == src
        kv = next(l for l in d["lines"] if l["t"] == "kv")
        assert kv["o"] and kv["en"] and kv["ur"] and kv["ro"] and kv["vo"] is not None
    # English papers are unchanged: src defaults to "en" and there is no printed-text field
    d = (await client.get("/api/v1/samples/bill")).json()
    assert d["src"] == "en" and d["lines"][0]["o"] is None
