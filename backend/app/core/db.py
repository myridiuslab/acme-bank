from sqlmodel import Session, SQLModel, create_engine, select

from app import crud
from app.core.config import settings
from app.models import Account, KYCRecord, Transaction, User, UserCreate

engine = create_engine(str(settings.SQLALCHEMY_DATABASE_URI))


# make sure all SQLModel models are imported (app.models) before initializing DB
# otherwise, SQLModel might fail to initialize relationships properly
# for more details: https://github.com/fastapi/full-stack-fastapi-template/issues/28


def init_db(session: Session) -> None:
    SQLModel.metadata.create_all(engine)

    user = session.exec(
        select(User).where(User.email == settings.FIRST_SUPERUSER)
    ).first()
    if not user:
        user_in = UserCreate(
            email=settings.FIRST_SUPERUSER,
            password=settings.FIRST_SUPERUSER_PASSWORD,
            is_superuser=True,
        )
        user = crud.create_user(session=session, user_create=user_in)

    _seed_banking_demo_data(session, owner=user)


def _seed_banking_demo_data(session: Session, owner: User) -> None:
    existing = session.exec(select(Account).limit(1)).first()
    if existing is not None:
        return

    accounts = [
        Account(
            account_number="BANK0000000001",
            balance=15_000.00,
            currency="USD",
            status="ACTIVE",
            owner_id=owner.id,
        ),
        Account(
            account_number="BANK0000000002",
            balance=350.50,
            currency="USD",
            status="ACTIVE",
            owner_id=owner.id,
        ),
        Account(
            account_number="BANK0000000003",
            balance=0.00,
            currency="USD",
            status="DORMANT",
            owner_id=owner.id,
        ),
        Account(
            account_number="BANK0000000004",
            balance=9_999.99,
            currency="EUR",
            status="ACTIVE",
            owner_id=owner.id,
        ),
    ]
    for account in accounts:
        session.add(account)
    session.commit()
    for account in accounts:
        session.refresh(account)

    seed_transactions = [
        Transaction(
            account_id=accounts[0].id,
            amount=500.00,
            direction="CREDIT",
            description="Opening deposit",
        ),
        Transaction(
            account_id=accounts[1].id,
            amount=125.75,
            direction="DEBIT",
            description="Groceries",
        ),
    ]
    for txn in seed_transactions:
        session.add(txn)

    kyc = KYCRecord(
        customer_id=owner.id,
        document_type="PASSPORT",
        document_number="X1234567",
        status="VERIFIED",
    )
    session.add(kyc)
    session.commit()
