import uuid
from typing import Any

from fastapi import APIRouter, HTTPException
from sqlmodel import col, func, select

from app.api.deps import CurrentUser, SessionDep
from app.models import (
    Account,
    Transaction,
    TransactionPublic,
    TransactionsPublic,
)

router = APIRouter(prefix="/accounts", tags=["transactions"])


@router.get("/{account_id}/transactions", response_model=TransactionsPublic)
def list_transactions(
    session: SessionDep,
    current_user: CurrentUser,
    account_id: uuid.UUID,
    skip: int = 0,
    limit: int = 50,
) -> Any:
    """Paginated transaction history for an account, newest first."""
    account = session.get(Account, account_id)
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")
    if not current_user.is_superuser and account.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not enough permissions")

    count_statement = (
        select(func.count())
        .select_from(Transaction)
        .where(Transaction.account_id == account_id)
    )
    count = session.exec(count_statement).one()
    statement = (
        select(Transaction)
        .where(Transaction.account_id == account_id)
        .order_by(col(Transaction.created_at).desc())
        .offset(skip)
        .limit(limit)
    )
    transactions = session.exec(statement).all()
    data = [TransactionPublic.model_validate(t) for t in transactions]
    return TransactionsPublic(data=data, count=count)
