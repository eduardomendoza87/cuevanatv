import os
from pathlib import Path


_test_directory = Path(__file__).resolve().parents[1] / ".pytest_cache"
_test_directory.mkdir(exist_ok=True)
os.environ["APP_EMAIL"] = "test@example.com"
os.environ["APP_PASSWORD"] = "test-password"
os.environ["JWT_SECRET"] = "test-only-secret-key-with-at-least-32-bytes"
os.environ["TOKEN_EXPIRE_MINUTES"] = "60"
os.environ["CORS_ORIGINS"] = "http://localhost:5500"
os.environ["DATABASE_URL"] = (
    f"sqlite:///{(_test_directory / 'api-test.sqlite').as_posix()}"
)

from fastapi.testclient import TestClient

from main import app


def test_login_and_authenticated_movie_crud():
    with TestClient(app) as client:
        unauthorized = client.get("/movies")
        assert unauthorized.status_code == 401

        invalid_token = client.get(
            "/movies",
            headers={"Authorization": "Bearer not-a-valid-token"},
        )
        assert invalid_token.status_code == 401

        rejected = client.post(
            "/login",
            json={"email": "test@example.com", "password": "wrong-password"},
        )
        assert rejected.status_code == 401

        login = client.post(
            "/login",
            json={"email": "test@example.com", "password": "test-password"},
        )
        assert login.status_code == 200
        token = login.json()["token"]
        headers = {"Authorization": f"Bearer {token}"}

        catalog = client.get("/movies", headers=headers)
        assert catalog.status_code == 200
        assert len(catalog.json()) == 9

        movie = {
            "title": "Prueba CRUD temporal",
            "overview": "Película de prueba para validar las operaciones.",
            "year": 2024,
            "rating": 7.5,
            "category": "Pruebas",
        }
        created = client.post("/movies", json=movie, headers=headers)
        assert created.status_code == 201
        movie_id = created.json()["movie"]["id"]

        updated_movie = {**movie, "title": "Prueba CRUD actualizada"}
        updated = client.put(
            f"/movies/{movie_id}",
            json=updated_movie,
            headers=headers,
        )
        assert updated.status_code == 200
        assert client.get(
            f"/movies/{movie_id}", headers=headers
        ).json()["title"] == "Prueba CRUD actualizada"

        filtered = client.get(
            "/movies/?category=Pruebas",
            headers=headers,
        )
        assert filtered.status_code == 200
        assert [item["id"] for item in filtered.json()] == [movie_id]

        deleted = client.delete(f"/movies/{movie_id}", headers=headers)
        assert deleted.status_code == 200
        assert client.get(
            f"/movies/{movie_id}", headers=headers
        ).json() == []
        assert len(client.get("/movies", headers=headers).json()) == 9


def test_cors_preflight_allows_frontend_origin():
    with TestClient(app) as client:
        response = client.options(
            "/login",
            headers={
                "Origin": "http://localhost:5500",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "content-type",
            },
        )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:5500"
