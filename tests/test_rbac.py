
import pytest


@pytest.mark.parametrize("name, expected", [
    ("TestUser", 403),
    ("TestAuditor", 200),
    ("TestAdmin", 200)
])
def test_users_list_access(client, headers, name, expected):
    response = client.get(
        "/users", headers=headers[name]
    )

    assert response.status_code == expected


def test_own_profile(client, accounts, user_jwt_header):
    user_id = accounts["TestUser"]["id"]

    response = client.get(
        f"/user/{user_id}",
        headers=user_jwt_header
    )

    assert response.status_code == 200
    assert response.json["id"] == user_id


def test_foreign_profile(client, accounts, user_jwt_header):
    user_id = accounts["SecondUser"]["id"]

    response = client.get(
        f"/user/{user_id}",
        headers=user_jwt_header
    )

    assert response.status_code == 404


def test_auditor_profile_access(
    client, accounts, auditor_jwt_header
):
    user_id = accounts["TestUser"]["id"]

    response = client.get(
        f"/user/{user_id}",
        headers=auditor_jwt_header
    )

    assert response.status_code == 200


@pytest.mark.parametrize("name", [
    "TestUser", "TestAuditor"
])
def test_role_change_forbidden(
    client, accounts, headers, name
):
    user_id = accounts["SecondUser"]["id"]

    response = client.patch(
        f"/user/{user_id}/role",
        headers=headers[name],
        json={"role": "admin"}
    )

    assert response.status_code == 403


def test_admin_changes_role(
    client, accounts, admin_jwt_header
):
    user_id = accounts["TestUser"]["id"]

    response = client.patch(
        f"/user/{user_id}/role",
        headers=admin_jwt_header,
        json={"role": "auditor"}
    )

    assert response.status_code == 200
    assert response.json["role"] == "auditor"


def test_invalid_role(
    client, accounts, admin_jwt_header
):
    user_id = accounts["TestUser"]["id"]

    response = client.patch(
        f"/user/{user_id}/role",
        headers=admin_jwt_header,
        json={"role": "superuser"}
    )

    assert response.status_code == 400


def test_old_token_after_role_change(
    client, accounts,
    admin_jwt_header, user_jwt_header
):
    user_id = accounts["TestUser"]["id"]

    response = client.patch(
        f"/user/{user_id}/role",
        headers=admin_jwt_header,
        json={"role": "auditor"}
    )

    assert response.status_code == 200

    response = client.get(
        f"/user/{user_id}",
        headers=user_jwt_header
    )

    assert response.status_code == 401


@pytest.mark.parametrize("name", [
    "TestUser", "TestAuditor"
])
def test_user_deletion_forbidden(
    client, accounts, headers, name
):
    user_id = accounts["SecondUser"]["id"]

    response = client.delete(
        f"/user/{user_id}",
        headers=headers[name]
    )

    assert response.status_code == 403


def test_admin_deletes_user(
    client, accounts, admin_jwt_header
):
    user_id = accounts["SecondUser"]["id"]

    response = client.delete(
        f"/user/{user_id}",
        headers=admin_jwt_header
    )

    assert response.status_code == 204

    response = client.get(
        f"/user/{user_id}",
        headers=admin_jwt_header
    )

    assert response.status_code == 404


def test_deleted_user_token(
    client, accounts, headers, admin_jwt_header
):
    user_id = accounts["SecondUser"]["id"]

    response = client.delete(
        f"/user/{user_id}",
        headers=admin_jwt_header
    )

    assert response.status_code == 204

    response = client.get(
        "/record", headers=headers["SecondUser"]
    )

    assert response.status_code == 401
