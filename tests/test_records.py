
import pytest


@pytest.fixture
def records(
    client, accounts, global_category,
    user_jwt_header, admin_jwt_header
):
    own = client.post(
        "/record",
        headers=user_jwt_header,
        json={
            "category_id": global_category["id"],
            "amount": "150.00"
        }
    )

    foreign = client.post(
        "/record",
        headers=admin_jwt_header,
        json={
            "user_id": accounts["SecondUser"]["id"],
            "category_id": global_category["id"],
            "amount": "250.00"
        }
    )

    assert own.status_code == 201
    assert foreign.status_code == 201

    return {
        "own": own.json,
        "foreign": foreign.json
    }


def test_user_creates_record(records, accounts):
    assert records["own"]["user_id"] == accounts["TestUser"]["id"]


def test_user_creates_foreign_record(
    client, accounts, global_category, user_jwt_header
):
    response = client.post(
        "/record",
        headers=user_jwt_header,
        json={
            "user_id": accounts["SecondUser"]["id"],
            "category_id": global_category["id"],
            "amount": "100.00"
        }
    )

    assert response.status_code == 404


def test_auditor_create_forbidden(
    client, global_category, auditor_jwt_header
):
    response = client.post(
        "/record",
        headers=auditor_jwt_header,
        json={
            "category_id": global_category["id"],
            "amount": "100.00"
        }
    )

    assert response.status_code == 403


def test_user_reads_own_record(
    client, records, user_jwt_header
):
    response = client.get(
        f"/record/{records['own']['id']}",
        headers=user_jwt_header
    )

    assert response.status_code == 200


def test_user_reads_foreign_record(
    client, records, user_jwt_header
):
    response = client.get(
        f"/record/{records['foreign']['id']}",
        headers=user_jwt_header
    )

    assert response.status_code == 404


def test_auditor_reads_foreign_record(
    client, records, auditor_jwt_header
):
    response = client.get(
        f"/record/{records['foreign']['id']}",
        headers=auditor_jwt_header
    )

    assert response.status_code == 200


def test_record_isolation(
    client, records, user_jwt_header
):
    response = client.get(
        "/record", headers=user_jwt_header
    )

    assert response.status_code == 200

    ids = [item["id"] for item in response.json]

    assert records["own"]["id"] in ids
    assert records["foreign"]["id"] not in ids


def test_foreign_filter_forbidden(
    client, accounts, records, user_jwt_header
):
    user_id = accounts["SecondUser"]["id"]

    response = client.get(
        f"/record?user_id={user_id}",
        headers=user_jwt_header
    )

    assert response.status_code == 404


def test_auditor_filter(
    client, accounts, records, auditor_jwt_header
):
    user_id = accounts["SecondUser"]["id"]

    response = client.get(
        f"/record?user_id={user_id}",
        headers=auditor_jwt_header
    )

    assert response.status_code == 200

    assert len(response.json) == 1
    assert response.json[0]["user_id"] == user_id


def test_user_deletes_own_record(
    client, records, user_jwt_header
):
    response = client.delete(
        f"/record/{records['own']['id']}",
        headers=user_jwt_header
    )

    assert response.status_code == 204


def test_user_deletes_foreign_record(
    client, records, user_jwt_header
):
    response = client.delete(
        f"/record/{records['foreign']['id']}",
        headers=user_jwt_header
    )

    assert response.status_code == 404


def test_auditor_delete_forbidden(
    client, records, auditor_jwt_header
):
    response = client.delete(
        f"/record/{records['own']['id']}",
        headers=auditor_jwt_header
    )

    assert response.status_code == 403


def test_admin_deletes_foreign_record(
    client, records, admin_jwt_header
):
    response = client.delete(
        f"/record/{records['foreign']['id']}",
        headers=admin_jwt_header
    )

    assert response.status_code == 204


def test_foreign_category_protection(
    client, accounts, user_jwt_header, admin_jwt_header
):
    category = client.post(
        "/category",
        headers=admin_jwt_header,
        json={
            "name": "Foreign Category",
            "user_id": accounts["SecondUser"]["id"]
        }
    )

    assert category.status_code == 201

    response = client.post(
        "/record",
        headers=user_jwt_header,
        json={
            "category_id": category.json["id"],
            "amount": "100.00"
        }
    )

    assert response.status_code == 404
