import uuid
from typing import Any

from fastapi import APIRouter, HTTPException

from app.api.deps import CurrentUser, SessionDep
from app.models import Account, Transaction, Transfer, TransferCreate, TransferPublic

router = APIRouter(prefix="/transfers", tags=["transfers"])


@router.post("/", response_model=TransferPublic)
def create_transfer(
    *, session: SessionDep, current_user: CurrentUser, transfer_in: TransferCreate
) -> Any:
    """Move funds between two accounts.

    Fails with 409 when the source has insufficient funds or is not ACTIVE.
    The caller must own (or be superuser of) the source account.
    """
    if transfer_in.from_account_id == transfer_in.to_account_id:
        raise HTTPException(status_code=400, detail="Source and destination must differ")

    from_account = session.get(Account, transfer_in.from_account_id)
    to_account = session.get(Account, transfer_in.to_account_id)
    if not from_account or not to_account:
        raise HTTPException(status_code=404, detail="Account not found")

    if not current_user.is_superuser and from_account.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not enough permissions")

    if from_account.status != "ACTIVE":
        transfer = Transfer.model_validate(
            transfer_in,
            update={"state": "FAILED", "failure_reason": f"Source account is {from_account.status}"},
        )
        session.add(transfer)
        session.commit()
        session.refresh(transfer)
        raise HTTPException(status_code=409, detail=f"Source account is {from_account.status}")

    if from_account.balance < transfer_in.amount:
        transfer = Transfer.model_validate(
            transfer_in,
            update={"state": "FAILED", "failure_reason": "Insufficient funds"},
        )
        session.add(transfer)
        session.commit()
        session.refresh(transfer)
        raise HTTPException(status_code=409, detail="Insufficient funds")

    from_account.balance -= transfer_in.amount
    to_account.balance += transfer_in.amount
    transfer = Transfer.model_validate(transfer_in, update={"state": "COMPLETED"})
    session.add(from_account)
    session.add(to_account)
    session.add(transfer)
    session.commit()
    session.refresh(transfer)

    debit = Transaction(
        account_id=from_account.id,
        amount=transfer_in.amount,
        direction="DEBIT",
        description=transfer_in.reference or f"Transfer to {to_account.account_number}",
        transfer_id=transfer.id,
    )
    credit = Transaction(
        account_id=to_account.id,
        amount=transfer_in.amount,
        direction="CREDIT",
        description=transfer_in.reference or f"Transfer from {from_account.account_number}",
        transfer_id=transfer.id,
    )
    session.add(debit)
    session.add(credit)
    session.commit()

    return transfer


@router.get("/{transfer_id}", response_model=TransferPublic)
def get_transfer(
    session: SessionDep, current_user: CurrentUser, transfer_id: uuid.UUID
) -> Any:
    """Look up a transfer by ID."""
    transfer = session.get(Transfer, transfer_id)
    if not transfer:
        raise HTTPException(status_code=404, detail="Transfer not found")
    if not current_user.is_superuser:
        from_account = session.get(Account, transfer.from_account_id)
        to_account = session.get(Account, transfer.to_account_id)
        owns_either = (from_account and from_account.owner_id == current_user.id) or (
            to_account and to_account.owner_id == current_user.id
        )
        if not owns_either:
            raise HTTPException(status_code=403, detail="Not enough permissions")
    return transfer
