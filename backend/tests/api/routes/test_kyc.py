from fastapi.testclient import TestClient
from sqlmodel import Session

from app.core.config import settings
from tests.utils.banking import get_superuser


def test_verify_kyc_marks_customer_as_verified(
    client: TestClient, superuser_token_headers: dict[str, str], db: Session
) -> None:
    user = get_superuser(db)
    response = client.post(
        f"{settings.API_V1_STR}/kyc/verify",
        headers=superuser_token_headers,
        json={
            "customer_id": str(user.id),
            "document_type": "PASSPORT",
            "document_number": "X9999999",
        },
    )
    assert response.status_code == 200
    content = response.json()
    assert content["status"] == "VERIFIED"
    assert content["customer_id"] == str(user.id)
    assert content["document_type"] == "PASSPORT"
