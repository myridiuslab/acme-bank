from fastapi.testclient import TestClient
from sqlmodel import Session

from app.core.config import settings
from tests.utils.banking import create_test_account


def test_create_transfer_happy_path_moves_funds(
    client: TestClient, superuser_token_headers: dict[str, str], db: Session
) -> None:
    source = create_test_account(db, balance=1000.0)
    dest = create_test_account(db, balance=200.0)
    response = client.post(
        f"{settings.API_V1_STR}/transfers/",
        headers=superuser_token_headers,
        json={
            "from_account_id": str(source.id),
            "to_account_id": str(dest.id),
            "amount": 250.0,
            "reference": "Test transfer",
        },
    )
    assert response.status_code == 200
    content = response.json()
    assert content["state"] == "COMPLETED"
    assert content["amount"] == 250.0

    db.refresh(source)
    db.refresh(dest)
    assert source.balance == 750.0
    assert dest.balance == 450.0


def test_create_transfer_rejects_insufficient_funds(
    client: TestClient, superuser_token_headers: dict[str, str], db: Session
) -> None:
    source = create_test_account(db, balance=50.0)
    dest = create_test_account(db, balance=0.0)
    response = client.post(
        f"{settings.API_V1_STR}/transfers/",
        headers=superuser_token_headers,
        json={
            "from_account_id": str(source.id),
            "to_account_id": str(dest.id),
            "amount": 100.0,
        },
    )
    assert response.status_code == 409
    assert response.json()["detail"] == "Insufficient funds"

    db.refresh(source)
    db.refresh(dest)
    assert source.balance == 50.0
    assert dest.balance == 0.0
