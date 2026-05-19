import uuid

from sqlmodel import Session, select

from app.core.config import settings
from app.models import Account, User


def get_superuser(db: Session) -> User:
    user = db.exec(select(User).where(User.email == settings.FIRST_SUPERUSER)).first()
    assert user is not None
    return user


def create_test_account(
    db: Session,
    *,
    balance: float = 1000.0,
    status: str = "ACTIVE",
    currency: str = "USD",
) -> Account:
    user = get_superuser(db)
    account = Account(
        account_number=f"TEST{uuid.uuid4().hex[:10].upper()}",
        balance=balance,
        currency=currency,
        status=status,
        owner_id=user.id,
    )
    db.add(account)
    db.commit()
    db.refresh(account)
    return account
