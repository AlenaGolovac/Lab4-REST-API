
import pytest


def test_admin_creates_global_category(global_category):
    assert global_category["user_id"] is None


@pytest.mark.parametrize("name", [
    "TestUser", "TestAuditor"
])
def test_global_category_forbidden(
    client, headers, name
):
    response = client.post(
        "/category/global",
        headers=headers[name],
        json={"name": "Forbidden Global"}
    )

    assert response.status_code == 403


def test_user_creates_personal_category(
    client, accounts, user_jwt_header
):
    response = client.post(
        "/category",
        headers=user_jwt_header,
        json={"name": "Personal"}
    )

    assert response.status_code == 201
    assert response.json["user_id"] == accounts["TestUser"]["id"]


def test_user_creates_foreign_category(
    client, accounts, user_jwt_header
):
    response = client.post(
        "/category",
        headers=user_jwt_header,
        json={
            "name": "Foreign",
            "user_id": accounts["SecondUser"]["id"]
        }
    )

    assert response.status_code == 404


def test_auditor_create_forbidden(
    client, auditor_jwt_header
):
    response = client.post(
        "/category",
        headers=auditor_jwt_header,
        json={"name": "Forbidden"}
    )

    assert response.status_code == 403


def test_category_isolation(
    client, accounts, user_jwt_header,
    admin_jwt_header, global_category
):
    own = client.post(
        "/category",
        headers=user_jwt_header,
        json={"name": "Own"}
    )

    foreign = client.post(
        "/category",
        headers=admin_jwt_header,
        json={
            "name": "Foreign",
            "user_id": accounts["SecondUser"]["id"]
        }
    )

    assert own.status_code == 201
    assert foreign.status_code == 201

    response = client.get(
        "/category", headers=user_jwt_header
    )

    assert response.status_code == 200

    ids = [item["id"] for item in response.json]

    assert global_category["id"] in ids
    assert own.json["id"] in ids
    assert foreign.json["id"] not in ids


def test_user_delete_global_forbidden(
    client, global_category, user_jwt_header
):
    response = client.delete(
        f"/category/{global_category['id']}",
        headers=user_jwt_header
    )

    assert response.status_code == 403


def test_auditor_delete_forbidden(
    client, global_category, auditor_jwt_header
):
    response = client.delete(
        f"/category/{global_category['id']}",
        headers=auditor_jwt_header
    )

    assert response.status_code == 403


def test_admin_deletes_global_category(
    client, global_category, admin_jwt_header
):
    response = client.delete(
        f"/category/{global_category['id']}",
        headers=admin_jwt_header
    )

    assert response.status_code == 204
