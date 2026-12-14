
import os
import secrets

import pytest
from dotenv import load_dotenv
from sqlalchemy.engine import make_url


load_dotenv()

# Використання окремої тестової бази даних
test_url = os.environ.get("TEST_DATABASE_URL")

if not test_url:
    test_url = make_url(
        os.environ["DATABASE_URL"]
    ).set(
        database="expenses_test"
    ).render_as_string(hide_password=False)

url = make_url(test_url)

# Захист основної бази даних від видалення таблиць
if url.database not in ("expenses_test", "test_db"):
    raise RuntimeError(
        "Tests must use a dedicated test database"
    )

os.environ["DATABASE_URL"] = test_url
os.environ["JWT_SECRET_KEY"] = secrets.token_hex(32)

from app import app as flask_app
from models import db, User, Category, Record
from auth import hash_password


@pytest.fixture(scope="session")
def app():
    flask_app.config.update(
        TESTING=True
    )

    with flask_app.app_context():
        if db.engine.url.database not in (
            "expenses_test", "test_db"
        ):
            raise RuntimeError("Unsafe database for testing")

        db.create_all()

    yield flask_app

    with flask_app.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    with app.app_context():
        db.session.query(Record).delete()
        db.session.query(Category).delete()
        db.session.query(User).delete()
        db.session.commit()

    return app.test_client()


@pytest.fixture
def accounts(client, app):
    users = [
        ("TestUser", "User12345", "user"),
        ("SecondUser", "Second12345", "user"),
        ("TestAuditor", "Auditor12345", "auditor"),
        ("TestAdmin", "Admin12345", "admin")
    ]

    result = {}

    with app.app_context():
        for name, password, role in users:
            user = User(
                name=name,
                password_hash=hash_password(password),
                role=role
            )

            db.session.add(user)
            db.session.flush()

            result[name] = {
                "id": user.id,
                "name": name,
                "password": password,
                "role": role
            }

        db.session.commit()

    return result


@pytest.fixture
def headers(client, accounts):
    result = {}

    for name, account in accounts.items():
        response = client.post("/login", json={
            "name": name,
            "password": account["password"]
        })

        assert response.status_code == 200

        result[name] = {
            "Authorization":
                f"Bearer {response.json['access_token']}"
        }

    return result


@pytest.fixture
def user_jwt_header(headers):
    return headers["TestUser"]


@pytest.fixture
def auditor_jwt_header(headers):
    return headers["TestAuditor"]


@pytest.fixture
def admin_jwt_header(headers):
    return headers["TestAdmin"]


@pytest.fixture
def global_category(client, admin_jwt_header):
    response = client.post(
        "/category/global",
        headers=admin_jwt_header,
        json={"name": "Global Test Category"}
    )

    assert response.status_code == 201

    return response.json
