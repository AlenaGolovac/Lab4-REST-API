
from datetime import timedelta

import pytest
from flask_jwt_extended import (
    create_access_token,
    decode_token
)

from auth import hash_password, verify_password
from models import db, User


# Модульні тести хешування

def test_password_hash():
    hashed = hash_password("Test12345")

    assert hashed.startswith("$argon2id$")
    assert hashed != "Test12345"


def test_correct_password():
    hashed = hash_password("Test12345")

    assert verify_password("Test12345", hashed)


def test_wrong_password():
    hashed = hash_password("Test12345")

    assert not verify_password("Wrong123", hashed)


def test_unique_salt():
    first = hash_password("Test12345")
    second = hash_password("Test12345")

    assert first != second


# Тести реєстрації

def test_registration(client):
    response = client.post("/register", json={
        "name": "NewUser",
        "password": "Password123"
    })

    assert response.status_code == 201
    assert response.json["name"] == "NewUser"
    assert response.json["role"] == "user"

    assert "password" not in response.json
    assert "password_hash" not in response.json


def test_password_stored_as_hash(client, app):
    response = client.post("/register", json={
        "name": "HashTest",
        "password": "Password123"
    })

    assert response.status_code == 201

    with app.app_context():
        user = db.session.get(
            User, response.json["id"]
        )

        assert user.password_hash != "Password123"
        assert user.password_hash.startswith("$argon2id$")
        assert verify_password(
            "Password123", user.password_hash
        )


def test_duplicate_registration(client, accounts):
    response = client.post("/register", json={
        "name": "TestUser",
        "password": "Password123"
    })

    assert response.status_code == 409


@pytest.mark.parametrize("payload", [
    {"name": "ShortPassword", "password": "123"},
    {"name": "MissingPassword"},
    {"name": "   ", "password": "Password123"},
    {
        "name": "FakeAdmin",
        "password": "Password123",
        "role": "admin"
    }
])
def test_invalid_registration(client, payload):
    response = client.post("/register", json=payload)

    assert response.status_code == 400


# Тести входу

def test_login(client, accounts, app):
    response = client.post("/login", json={
        "name": "TestUser",
        "password": "User12345"
    })

    assert response.status_code == 200
    assert response.json["token_type"] == "Bearer"

    with app.app_context():
        claims = decode_token(
            response.json["access_token"]
        )

    assert claims["sub"] == str(accounts["TestUser"]["id"])
    assert claims["roles"] == ["user"]
    assert claims["type"] == "access"
    assert claims["exp"] - claims["iat"] == 3600


def test_wrong_login_password(client, accounts):
    response = client.post("/login", json={
        "name": "TestUser",
        "password": "WrongPassword"
    })

    assert response.status_code == 401


def test_unknown_user(client):
    response = client.post("/login", json={
        "name": "UnknownUser",
        "password": "Password123"
    })

    assert response.status_code == 401


# Тести JWT

def test_missing_token(client):
    response = client.get("/users")

    assert response.status_code == 401


def test_invalid_token(client):
    response = client.get(
        "/users",
        headers={
            "Authorization": "Bearer invalid_token"
        }
    )

    assert response.status_code == 401


def test_expired_token(client, app, accounts):
    with app.app_context():
        token = create_access_token(
            identity=str(accounts["TestUser"]["id"]),
            additional_claims={"roles": ["user"]},
            expires_delta=timedelta(seconds=-1)
        )

    response = client.get(
        "/users",
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    assert response.status_code == 401


def test_modified_token(client, user_jwt_header):
    token = user_jwt_header[
        "Authorization"
    ].split()[1]

    parts = token.split(".")
    signature = parts[2]

    parts[2] = (
        "A" if signature[0] != "A" else "B"
    ) + signature[1:]

    response = client.get(
        "/users",
        headers={
            "Authorization":
                f"Bearer {'.'.join(parts)}"
        }
    )

    assert response.status_code == 401
