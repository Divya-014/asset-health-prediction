from fastapi.testclient import TestClient
from sqlalchemy import delete

from app.database import Base, SessionLocal, engine
from app.main import app
from app.models.tables import User
from app.security import hash_password


def setup_module() -> None:
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        db.execute(delete(User))
        db.add(
            User(
                email="admin@example.com",
                full_name="Test Admin",
                password_hash=hash_password("admin-password"),
                role="Admin",
                is_active=True,
            )
        )
        db.commit()


def test_signup_login_and_admin_role_change():
    with TestClient(app) as client:
        signup = client.post(
            "/auth/signup",
            json={
                "full_name": "New Technician",
                "email": "tech@example.com",
                "password": "technician-password",
            },
        )
        assert signup.status_code == 201
        assert signup.json()["role"] == "Technician"

        duplicate = client.post(
            "/auth/signup",
            json={
                "full_name": "Another Name",
                "email": "tech@example.com",
                "password": "another-password",
            },
        )
        assert duplicate.status_code == 409
        assert duplicate.json()["error"]["code"] == "CONFLICT"

        login = client.post(
            "/auth/login",
            json={"email": "tech@example.com", "password": "technician-password"},
        )
        assert login.status_code == 200
        technician_token = login.json()["access_token"]

        technician_headers = {"Authorization": f"Bearer {technician_token}"}
        me = client.get("/auth/me", headers=technician_headers)
        assert me.status_code == 200
        assert me.json()["email"] == "tech@example.com"

        forbidden = client.get("/users", headers=technician_headers)
        assert forbidden.status_code == 403
        assert forbidden.json()["error"]["code"] == "FORBIDDEN"

        admin_login = client.post(
            "/auth/login",
            json={"email": "admin@example.com", "password": "admin-password"},
        )
        assert admin_login.status_code == 200
        admin_headers = {"Authorization": f"Bearer {admin_login.json()['access_token']}"}

        users = client.get("/users", headers=admin_headers)
        assert users.status_code == 200
        technician = next(user for user in users.json() if user["email"] == "tech@example.com")

        changed = client.patch(
            f"/users/{technician['id']}/role",
            headers=admin_headers,
            json={"role": "Maintenance Manager"},
        )
        assert changed.status_code == 200
        assert changed.json()["role"] == "Maintenance Manager"


def test_login_rejects_bad_password():
    with TestClient(app) as client:
        response = client.post(
            "/auth/login",
            json={"email": "admin@example.com", "password": "wrong-password"},
        )

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHORIZED"
