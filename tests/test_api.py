# tests/test_api.py

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base, get_db
from app.main import app


@pytest.fixture
def client(tmp_path):
    db_url = f"sqlite:///{tmp_path / 'test_devtrack.db'}"
    engine = create_engine(db_url, connect_args={"check_same_thread": False})
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def test_health_check(client: TestClient):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_create_and_get_task(client: TestClient):
    payload = {
        "title": "Build REST API",
        "description": "Implement task endpoints",
        "assignee": "alice",
        "status": "Todo",
        "priority": "High",
        "project": "devtrack",
    }
    created = client.post("/tasks", json=payload)
    assert created.status_code == 201
    data = created.json()
    assert data["title"] == payload["title"]
    assert data["status"] == "Todo"
    assert data["priority"] == "High"
    assert data["assignee"] == "alice"

    fetched = client.get(f"/tasks/{data['id']}")
    assert fetched.status_code == 200
    assert fetched.json()["id"] == data["id"]


def test_get_task_not_found(client: TestClient):
    response = client.get("/tasks/999")
    assert response.status_code == 404


def test_update_task_patch_and_put(client: TestClient):
    created = client.post("/tasks", json={"title": "Initial", "project": "devtrack"})
    assert created.status_code == 201
    task_id = created.json()["id"]

    patched = client.patch(f"/tasks/{task_id}", json={"status": "In Progress"})
    assert patched.status_code == 200
    assert patched.json()["status"] == "In Progress"
    assert patched.json()["title"] == "Initial"

    replaced = client.put(
        f"/tasks/{task_id}",
        json={"title": "Updated", "status": "Completed", "priority": "Critical", "project": "devtrack"},
    )
    assert replaced.status_code == 200
    assert replaced.json()["title"] == "Updated"
    assert replaced.json()["status"] == "Completed"
    assert replaced.json()["priority"] == "Critical"


def test_assign_and_unassign_task(client: TestClient):
    created = client.post("/tasks", json={"title": "Assign me", "project": "devtrack"})
    task_id = created.json()["id"]

    assigned = client.patch(f"/tasks/{task_id}/assign", json={"assignee": "bob"})
    assert assigned.status_code == 200
    assert assigned.json()["assignee"] == "bob"

    unassigned = client.patch(f"/tasks/{task_id}/assign", json={"assignee": None})
    assert unassigned.status_code == 200
    assert unassigned.json()["assignee"] is None


def test_delete_task(client: TestClient):
    created = client.post("/tasks", json={"title": "Remove me", "project": "devtrack"})
    task_id = created.json()["id"]

    deleted = client.delete(f"/tasks/{task_id}")
    assert deleted.status_code == 204
    assert client.get(f"/tasks/{task_id}").status_code == 404


def test_filter_tasks(client: TestClient):
    client.post("/tasks", json={"title": "T1", "status": "Todo", "priority": "High", "assignee": "alice", "project": "alpha"})
    client.post("/tasks", json={"title": "T2", "status": "In Progress", "priority": "Medium", "assignee": "bob", "project": "alpha"})
    client.post("/tasks", json={"title": "T3", "status": "Completed", "priority": "Low", "assignee": "alice", "project": "beta"})

    by_status = client.get("/tasks", params={"status": "In Progress"})
    assert by_status.status_code == 200
    assert [t["title"] for t in by_status.json()] == ["T2"]

    by_priority = client.get("/tasks", params={"priority": "High"})
    assert by_priority.status_code == 200
    assert [t["title"] for t in by_priority.json()] == ["T1"]

    by_assignee = client.get("/tasks", params={"assignee": "alice", "project": "beta"})
    assert by_assignee.status_code == 200
    assert [t["title"] for t in by_assignee.json()] == ["T3"]


def test_project_summary(client: TestClient):
    client.post("/tasks", json={"title": "A1", "status": "Completed", "priority": "High", "assignee": "alice", "project": "alpha"})
    client.post("/tasks", json={"title": "A2", "status": "Todo", "priority": "Medium", "assignee": None, "project": "alpha"})
    client.post("/tasks", json={"title": "B1", "status": "Completed", "priority": "Low", "assignee": "bob", "project": "beta"})

    summary = client.get("/summary", params={"project": "alpha"})
    assert summary.status_code == 200
    data = summary.json()
    assert data["project"] == "alpha"
    assert data["total_tasks"] == 2
    assert data["by_status"] == {"Todo": 1, "In Progress": 0, "Completed": 1}
    assert data["by_priority"] == {"Low": 0, "Medium": 1, "High": 1, "Critical": 0}
    assert data["by_assignee"] == {"alice": 1, "Unassigned": 1}
    assert data["completion_rate"] == 50.0


def test_validation_errors(client: TestClient):
    assert client.post("/tasks", json={}).status_code == 422
    assert client.post("/tasks", json={"title": ""}).status_code == 422
    assert client.post("/tasks", json={"title": "Bad", "status": "Unknown"}).status_code == 422
