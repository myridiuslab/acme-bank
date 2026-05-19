import uuid
from typing import Any

from fastapi import APIRouter, HTTPException
from sqlmodel import col, func, select

from app.api.deps import CurrentUser, SessionDep
from app.models import Account, AccountPublic, AccountsPublic, BalancePublic

router = APIRouter(prefix="/accounts", tags=["accounts"])


@router.get("/", response_model=AccountsPublic)
def list_accounts(
    session: SessionDep, current_user: CurrentUser, skip: int = 0, limit: int = 100
) -> Any:
    """List accounts. Superusers see all; regular users see their own."""
    if current_user.is_superuser:
        count_statement = select(func.count()).select_from(Account)
        count = session.exec(count_statement).one()
        statement = (
            select(Account)
            .order_by(col(Account.created_at).desc())
            .offset(skip)
            .limit(limit)
        )
    else:
        count_statement = (
            select(func.count())
            .select_from(Account)
            .where(Account.owner_id == current_user.id)
        )
        count = session.exec(count_statement).one()
        statement = (
            select(Account)
            .where(Account.owner_id == current_user.id)
            .order_by(col(Account.created_at).desc())
            .offset(skip)
            .limit(limit)
        )
    accounts = session.exec(statement).all()
    data = [AccountPublic.model_validate(a) for a in accounts]
    return AccountsPublic(data=data, count=count)


@router.get("/{account_id}", response_model=AccountPublic)
def get_account(
    session: SessionDep, current_user: CurrentUser, account_id: uuid.UUID
) -> Any:
    """Get an account by ID."""
    account = session.get(Account, account_id)
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")
    if not current_user.is_superuser and account.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not enough permissions")
    return account


@router.get("/{account_id}/balance", response_model=BalancePublic)
def get_balance(
    session: SessionDep, current_user: CurrentUser, account_id: uuid.UUID
) -> Any:
    """Get the current balance for an account."""
    account = session.get(Account, account_id)
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")
    if not current_user.is_superuser and account.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not enough permissions")
    if account.status == "FROZEN":
        raise HTTPException(status_code=409, detail="Account is frozen")
    return BalancePublic(
        account_id=account.id, balance=account.balance, currency=account.currency
    )
