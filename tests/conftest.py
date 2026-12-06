from pathlib import Path
import pytest
from maison import create_app, db


@pytest.fixture
def app(tmp_path, monkeypatch):
    monkeypatch.delenv("MAISON_CONFIG", raising=False)
    monkeypatch.delenv("MAISON_DATABASE", raising=False)
    monkeypatch.delenv("MAISON_AS_OF", raising=False)
    app = create_app(
        {
            "TESTING": True,
            "DATABASE": str(tmp_path / "test.sqlite3"),
            "AS_OF": "2026-12-06",
        }
    )
    with app.app_context():
        db.seed(Path(__file__).parents[1] / "data/sample.json")
    return app


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def post(client):
    def send(path, data, method="post"):
        return getattr(client, method)(
            "/api/" + path, json=data, headers={"X-Requested-With": "Maison"}
        )

    return send
