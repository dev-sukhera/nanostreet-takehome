from fastapi.testclient import TestClient

from app.main import create_app


def names(client: TestClient) -> list[str]:
    return [w["name"] for w in client.get("/watchlists").json()["watchlists"]]


def test_watchlists_survive_a_restart(settings):
    with TestClient(create_app(settings)) as before:
        assert before.post("/watchlists", json={"name": "Tech"}).status_code == 201
    with TestClient(create_app(settings)) as after:
        assert names(after) == ["Tech"]


def test_same_name_in_different_case_or_spacing_is_rejected(client):
    client.post("/watchlists", json={"name": "Énergie"})
    response = client.post("/watchlists", json={"name": "  éNERGIE "})
    assert response.status_code == 409
    assert response.json()["code"] == "duplicate_watchlist_name"
    assert names(client) == ["Énergie"]


def test_blank_name_is_rejected(client):
    assert client.post("/watchlists", json={"name": "   "}).status_code == 422
    assert names(client) == []


def test_deleting_removes_only_that_list_and_never_reuses_its_id(client):
    client.post("/watchlists", json={"name": "Keep"})
    deleted_id = client.post("/watchlists", json={"name": "Drop"}).json()["id"]

    assert client.delete(f"/watchlists/{deleted_id}").status_code == 204
    assert names(client) == ["Keep"]
    assert client.delete(f"/watchlists/{deleted_id}").status_code == 404
    assert client.post("/watchlists", json={"name": "New"}).json()["id"] != deleted_id
