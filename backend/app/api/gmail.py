"""Gmail API routes."""
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_active_user
from app.models.user import User
from app.schemas.gmail import (
    EmailListResponse,
    EmailResponse,
    SendEmailRequest,
    ReplyEmailRequest,
    ModifyEmailRequest,
    LabelResponse,
    CreateLabelRequest,
)
from app.services.gmail import GmailService


router = APIRouter(prefix="/gmail", tags=["Gmail"])


@router.get("/emails", response_model=EmailListResponse)
async def list_emails(
    query: str = Query("", description="Gmail search query"),
    max_results: int = Query(20, le=100),
    label_ids: Optional[List[str]] = Query(None),
    account_id: Optional[UUID] = Query(None),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """List emails with optional filters."""
    gmail_service = GmailService(db)
    emails = await gmail_service.list_emails(
        user=current_user,
        query=query,
        max_results=max_results,
        label_ids=label_ids,
        account_id=account_id,
    )
    return {"emails": emails, "count": len(emails)}


@router.get("/emails/{email_id}", response_model=EmailResponse)
async def get_email(
    email_id: str,
    format: str = Query("full", enum=["full", "metadata", "minimal"]),
    account_id: Optional[UUID] = Query(None),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get full email content."""
    gmail_service = GmailService(db)
    email = await gmail_service.get_email(
        user=current_user,
        email_id=email_id,
        format=format,
        account_id=account_id,
    )
    return email


@router.post("/emails", response_model=EmailResponse)
async def send_email(
    request: SendEmailRequest,
    account_id: Optional[UUID] = Query(None),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Send an email."""
    gmail_service = GmailService(db)
    result = await gmail_service.send_email(
        user=current_user,
        to=request.to,
        subject=request.subject,
        body=request.body,
        cc=request.cc,
        bcc=request.bcc,
        reply_to_id=request.reply_to_id,
        attachments=request.attachments,
        account_id=account_id,
    )
    return result


@router.post("/emails/{email_id}/reply", response_model=EmailResponse)
async def reply_email(
    email_id: str,
    request: ReplyEmailRequest,
    account_id: Optional[UUID] = Query(None),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Reply to an email."""
    gmail_service = GmailService(db)
    result = await gmail_service.reply_email(
        user=current_user,
        email_id=email_id,
        body=request.body,
        reply_all=request.reply_all,
        account_id=account_id,
    )
    return result


@router.patch("/emails/{email_id}", response_model=EmailResponse)
async def modify_email(
    email_id: str,
    request: ModifyEmailRequest,
    account_id: Optional[UUID] = Query(None),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Modify email labels."""
    gmail_service = GmailService(db)
    result = await gmail_service.modify_email(
        user=current_user,
        email_id=email_id,
        add_labels=request.add_labels,
        remove_labels=request.remove_labels,
        account_id=account_id,
    )
    return result


@router.post("/emails/{email_id}/archive")
async def archive_email(
    email_id: str,
    account_id: Optional[UUID] = Query(None),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Archive an email."""
    gmail_service = GmailService(db)
    result = await gmail_service.archive_email(
        user=current_user,
        email_id=email_id,
        account_id=account_id,
    )
    return result


@router.post("/emails/{email_id}/trash")
async def trash_email(
    email_id: str,
    account_id: Optional[UUID] = Query(None),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Move email to trash."""
    gmail_service = GmailService(db)
    result = await gmail_service.trash_email(
        user=current_user,
        email_id=email_id,
        account_id=account_id,
    )
    return result


@router.post("/emails/{email_id}/star")
async def star_email(
    email_id: str,
    account_id: Optional[UUID] = Query(None),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Star an email."""
    gmail_service = GmailService(db)
    result = await gmail_service.star_email(
        user=current_user,
        email_id=email_id,
        account_id=account_id,
    )
    return result


@router.post("/emails/{email_id}/read")
async def mark_read(
    email_id: str,
    account_id: Optional[UUID] = Query(None),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Mark email as read."""
    gmail_service = GmailService(db)
    result = await gmail_service.mark_read(
        user=current_user,
        email_id=email_id,
        account_id=account_id,
    )
    return result


@router.post("/emails/{email_id}/unread")
async def mark_unread(
    email_id: str,
    account_id: Optional[UUID] = Query(None),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Mark email as unread."""
    gmail_service = GmailService(db)
    result = await gmail_service.mark_unread(
        user=current_user,
        email_id=email_id,
        account_id=account_id,
    )
    return result


@router.get("/labels", response_model=List[LabelResponse])
async def list_labels(
    account_id: Optional[UUID] = Query(None),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """List all Gmail labels."""
    gmail_service = GmailService(db)
    labels = await gmail_service.list_labels(
        user=current_user,
        account_id=account_id,
    )
    return labels


@router.post("/labels", response_model=LabelResponse)
async def create_label(
    request: CreateLabelRequest,
    account_id: Optional[UUID] = Query(None),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Create a new Gmail label."""
    gmail_service = GmailService(db)
    label = await gmail_service.create_label(
        user=current_user,
        name=request.name,
        label_list_visibility=request.label_list_visibility,
        message_list_visibility=request.message_list_visibility,
        account_id=account_id,
    )
    return label


@router.get("/accounts")
async def list_accounts(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """List user's Gmail accounts."""
    from app.services.auth import AuthService
    auth_service = AuthService(db)
    accounts = await auth_service.get_gmail_accounts(current_user)
    return {
        "accounts": [
            {
                "id": str(a.id),
                "email": a.email,
                "is_primary": a.is_primary,
                "is_active": a.is_active,
                "scopes": a.scopes,
                "last_sync": a.last_sync_at.isoformat() if a.last_sync_at else None,
            }
            for a in accounts
        ]
    }