def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_shorten_then_redirect(client):
    r = client.post("/shorten", json={"url": "https://example.com"})
    assert r.status_code == 200
    code = r.json()["code"]

    r = client.get(f"/{code}", follow_redirects=False)
    assert r.status_code == 307
    assert r.headers["location"] == "https://example.com/"


def test_unknown_code_returns_404(client):
    r = client.get("/inconnu", follow_redirects=False)
    assert r.status_code == 404


def test_invalid_url_is_rejected(client):
    r = client.post("/shorten", json={"url": "pas-une-url"})
    assert r.status_code == 422