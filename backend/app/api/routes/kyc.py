import uuid
from typing import Any

from fastapi import APIRouter, HTTPException
from sqlmodel import col, select

from app.api.deps import CurrentUser, SessionDep
from app.models import KYCRecord, KYCStatusPublic, KYCVerifyRequest, User

router = APIRouter(prefix="/kyc", tags=["kyc"])

ALLOWED_DOCUMENT_TYPES = {"PASSPORT", "DRIVER_LICENSE", "NATIONAL_ID"}


@router.post("/verify", response_model=KYCStatusPublic)
def verify_kyc(
    *, session: SessionDep, current_user: CurrentUser, payload: KYCVerifyRequest
) -> Any:
    """Submit a KYC document for verification.

    Demo rules:
    - Document type must be in the allowed set.
    - Document numbers starting with "TEST_FAIL" are auto-rejected.
    - Otherwise auto-verified.
    """
    if payload.document_type not in ALLOWED_DOCUMENT_TYPES:
        raise HTTPException(status_code=400, detail="Unsupported document type")

    customer = session.get(User, payload.customer_id)
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")

    if not current_user.is_superuser and current_user.id != payload.customer_id:
        raise HTTPException(status_code=403, detail="Not enough permissions")

    if payload.document_number.startswith("TEST_FAIL"):
        record = KYCRecord(
            customer_id=payload.customer_id,
            document_type=payload.document_type,
            document_number=payload.document_number,
            status="REJECTED",
            rejection_reason="Document failed automated checks",
        )
    else:
        record = KYCRecord(
            customer_id=payload.customer_id,
            document_type=payload.document_type,
            document_number=payload.document_number,
            status="VERIFIED",
        )
    session.add(record)
    session.commit()
    session.refresh(record)
    return KYCStatusPublic(
        customer_id=record.customer_id,
        status=record.status,
        document_type=record.document_type,
        rejection_reason=record.rejection_reason,
    )


@router.get("/{customer_id}/status", response_model=KYCStatusPublic)
def get_kyc_status(
    session: SessionDep, current_user: CurrentUser, customer_id: uuid.UUID
) -> Any:
    """Return the latest KYC record for a customer."""
    if not current_user.is_superuser and current_user.id != customer_id:
        raise HTTPException(status_code=403, detail="Not enough permissions")

    statement = (
        select(KYCRecord)
        .where(KYCRecord.customer_id == customer_id)
        .order_by(col(KYCRecord.created_at).desc())
        .limit(1)
    )
    record = session.exec(statement).first()
    if not record:
        return KYCStatusPublic(customer_id=customer_id, status="NOT_SUBMITTED")
    return KYCStatusPublic(
        customer_id=record.customer_id,
        status=record.status,
        document_type=record.document_type,
        rejection_reason=record.rejection_reason,
    )
