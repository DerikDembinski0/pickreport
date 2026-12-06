import os, sys
os.environ["DATABASE_URL"] = "sqlite:///./test_pickreport.db"
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import pytest
from fastapi.testclient import TestClient
from app.database import Base, engine
from app.main import app
from app.seed import popular


@pytest.fixture(autouse=True)
def banco_limpo():
    Base.metadata.drop_all(bind=engine)
    popular()
    yield


@pytest.fixture
def client():
    return TestClient(app)


def token(client, matricula):
    r = client.post("/auth/login", json={"matricula": matricula, "senha": "senha123"})
    return {"Authorization": f"Bearer {r.json()['access_token']}"}
