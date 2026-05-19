from fastapi.testclient import TestClient
from sqlmodel import Session

from app.core.config import settings
from tests.utils.banking import create_test_account


def test_list_accounts_returns_owned_accounts(
    client: TestClient, superuser_token_headers: dict[str, str], db: Session
) -> None:
    create_test_account(db, balance=2500.0)
    response = client.get(
        f"{settings.API_V1_STR}/accounts/",
        headers=superuser_token_headers,
    )
    assert response.status_code == 200
    content = response.json()
    assert content["count"] >= 1
    assert len(content["data"]) >= 1
    assert all("balance" in row for row in content["data"])


def test_get_balance_returns_current_balance_and_currency(
    client: TestClient, superuser_token_headers: dict[str, str], db: Session
) -> None:
    account = create_test_account(db, balance=750.25, currency="USD")
    response = client.get(
        f"{settings.API_V1_STR}/accounts/{account.id}/balance",
        headers=superuser_token_headers,
    )
    assert response.status_code == 200
    content = response.json()
    assert content["account_id"] == str(account.id)
    assert content["balance"] == 750.25
    assert content["currency"] == "USD"
