"""Gmail service for email management."""
import base64
import json
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional
from uuid import UUID

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.config import settings
from app.models.user import User, GmailAccount


class GmailService:
    """Service for Gmail API operations."""

    def __init__(self, db: AsyncSession):
        self.db = db

    def _get_service(self, account: GmailAccount):
        """Create Gmail API service from account credentials."""
        credentials = Credentials(
            token=account.access_token,
            refresh_token=account.refresh_token,
            token_uri="https://oauth2.googleapis.com/token",
            client_id=settings.GOOGLE_CLIENT_ID,
            client_secret=settings.GOOGLE_CLIENT_SECRET,
            scopes=account.scopes,
        )
        return build("gmail", "v1", credentials=credentials)

    async def _get_account(self, user: User, account_id: Optional[UUID] = None) -> GmailAccount:
        """Get Gmail account for user."""
        if account_id:
            result = await self.db.execute(
                select(GmailAccount).where(
                    GmailAccount.id == account_id,
                    GmailAccount.user_id == user.id,
                    GmailAccount.is_active == True,
                )
            )
        else:
            # Get primary account
            result = await self.db.execute(
                select(GmailAccount).where(
                    GmailAccount.user_id == user.id,
                    GmailAccount.is_primary == True,
                    GmailAccount.is_active == True,
                )
            )
        account = result.scalar_one_or_none()
        if not account:
            raise ValueError("No active Gmail account found")
        return account

    def _parse_email(self, message: Dict[str, Any], format: str = "full") -> Dict[str, Any]:
        """Parse Gmail message into readable format."""
        payload = message.get("payload", {})
        headers = payload.get("headers", [])

        # Extract headers
        header_dict = {h["name"]: h["value"] for h in headers}

        # Get body
        body = ""
        if format == "full":
            body = self._extract_body(payload)

        return {
            "id": message["id"],
            "thread_id": message.get("threadId"),
            "label_ids": message.get("labelIds", []),
            "snippet": message.get("snippet", ""),
            "history_id": message.get("historyId"),
            "internal_date": message.get("internalDate"),
            "headers": {
                "from": header_dict.get("From", ""),
                "to": header_dict.get("To", ""),
                "cc": header_dict.get("Cc", ""),
                "subject": header_dict.get("Subject", ""),
                "date": header_dict.get("Date", ""),
                "message_id": header_dict.get("Message-ID", ""),
                "in_reply_to": header_dict.get("In-Reply-To", ""),
                "references": header_dict.get("References", ""),
            },
            "body": body,
            "size_estimate": message.get("sizeEstimate", 0),
        }

    def _extract_body(self, payload: Dict[str, Any]) -> str:
        """Extract email body from payload."""
        if "parts" in payload:
            # Multipart message
            for part in payload["parts"]:
                if part["mimeType"] == "text/plain":
                    data = part["body"].get("data", "")
                    if data:
                        return base64.urlsafe_b64decode(data).decode("utf-8", errors="ignore")
                elif part["mimeType"] == "text/html":
                    data = part["body"].get("data", "")
                    if data:
                        return base64.urlsafe_b64decode(data).decode("utf-8", errors="ignore")
                elif "parts" in part:
                    # Nested parts
                    result = self._extract_body(part)
                    if result:
                        return result
        else:
            # Single part
            if payload["mimeType"] in ["text/plain", "text/html"]:
                data = payload["body"].get("data", "")
                if data:
                    return base64.urlsafe_b64decode(data).decode("utf-8", errors="ignore")
        return ""

    # --- Public Methods ---

    async def list_emails(
        self,
        user: User,
        query: str = "",
        max_results: int = 20,
        label_ids: Optional[List[str]] = None,
        account_id: Optional[UUID] = None,
    ) -> List[Dict[str, Any]]:
        """List emails with optional filters."""
        account = await self._get_account(user, account_id)
        service = self._get_service(account)

        try:
            request = service.users().messages().list(
                userId="me",
                q=query,
                maxResults=max_results,
                labelIds=label_ids,
            )
            response = request.execute()

            messages = response.get("messages", [])
            emails = []

            for msg in messages:
                # Get minimal metadata for each
                msg_detail = service.users().messages().get(
                    userId="me",
                    id=msg["id"],
                    format="metadata",
                    metadataHeaders=["From", "To", "Subject", "Date"],
                ).execute()
                emails.append(self._parse_email(msg_detail, format="metadata"))

            return emails

        except HttpError as e:
            raise Exception(f"Gmail API error: {e}")

    async def get_email(
        self,
        user: User,
        email_id: str,
        format: str = "full",
        account_id: Optional[UUID] = None,
    ) -> Dict[str, Any]:
        """Get full email content."""
        account = await self._get_account(user, account_id)
        service = self._get_service(account)

        try:
            message = service.users().messages().get(
                userId="me",
                id=email_id,
                format=format,
            ).execute()

            return self._parse_email(message, format=format)

        except HttpError as e:
            raise Exception(f"Gmail API error: {e}")

    async def send_email(
        self,
        user: User,
        to: str,
        subject: str,
        body: str,
        cc: Optional[str] = None,
        bcc: Optional[str] = None,
        reply_to_id: Optional[str] = None,
        attachments: Optional[List[str]] = None,
        account_id: Optional[UUID] = None,
    ) -> Dict[str, Any]:
        """Send an email."""
        account = await self._get_account(user, account_id)
        service = self._get_service(account)

        try:
            # Create message
            message = self._create_message(
                to=to,
                subject=subject,
                body=body,
                cc=cc,
                bcc=bcc,
                reply_to_id=reply_to_id,
            )

            # Send
            sent = service.users().messages().send(
                userId="me",
                body=message,
            ).execute()

            return {"id": sent["id"], "thread_id": sent["threadId"], "status": "sent"}

        except HttpError as e:
            raise Exception(f"Gmail API error: {e}")

    async def reply_email(
        self,
        user: User,
        email_id: str,
        body: str,
        reply_all: bool = False,
        account_id: Optional[UUID] = None,
    ) -> Dict[str, Any]:
        """Reply to an email."""
        # Get original email
        original = await self.get_email(user, email_id, format="metadata", account_id=account_id)
        headers = original["headers"]

        # Determine recipients
        to = headers["from"]
        if reply_all:
            cc_list = []
            if headers["to"]:
                cc_list.append(headers["to"])
            if headers["cc"]:
                cc_list.append(headers["cc"])
            cc = ", ".join(cc_list)
        else:
            cc = None

        # Create reply subject
        subject = headers["subject"]
        if not subject.lower().startswith("re:"):
            subject = f"Re: {subject}"

        # Send reply with threading
        return await self.send_email(
            user=user,
            to=to,
            subject=subject,
            body=body,
            cc=cc,
            reply_to_id=email_id,
            account_id=account_id,
        )

    async def modify_email(
        self,
        user: User,
        email_id: str,
        add_labels: Optional[List[str]] = None,
        remove_labels: Optional[List[str]] = None,
        account_id: Optional[UUID] = None,
    ) -> Dict[str, Any]:
        """Modify email labels (archive, trash, star, etc.)."""
        account = await self._get_account(user, account_id)
        service = self._get_service(account)

        try:
            body = {}
            if add_labels:
                body["addLabelIds"] = add_labels
            if remove_labels:
                body["removeLabelIds"] = remove_labels

            result = service.users().messages().modify(
                userId="me",
                id=email_id,
                body=body,
            ).execute()

            return {"id": result["id"], "label_ids": result.get("labelIds", [])}

        except HttpError as e:
            raise Exception(f"Gmail API error: {e}")

    async def list_labels(
        self,
        user: User,
        account_id: Optional[UUID] = None,
    ) -> List[Dict[str, Any]]:
        """List all Gmail labels."""
        account = await self._get_account(user, account_id)
        service = self._get_service(account)

        try:
            result = service.users().labels().list(userId="me").execute()
            return result.get("labels", [])

        except HttpError as e:
            raise Exception(f"Gmail API error: {e}")

    async def create_label(
        self,
        user: User,
        name: str,
        label_list_visibility: str = "labelShow",
        message_list_visibility: str = "show",
        account_id: Optional[UUID] = None,
    ) -> Dict[str, Any]:
        """Create a new Gmail label."""
        account = await self._get_account(user, account_id)
        service = self._get_service(account)

        try:
            label = {
                "name": name,
                "labelListVisibility": label_list_visibility,
                "messageListVisibility": message_list_visibility,
            }

            result = service.users().labels().create(
                userId="me",
                body=label,
            ).execute()

            return result

        except HttpError as e:
            raise Exception(f"Gmail API error: {e}")

    async def search_emails(
        self,
        user: User,
        query: str,
        max_results: int = 50,
        account_id: Optional[UUID] = None,
    ) -> List[Dict[str, Any]]:
        """Search emails with advanced query."""
        return await self.list_emails(
            user=user,
            query=query,
            max_results=max_results,
            account_id=account_id,
        )

    async def archive_email(
        self,
        user: User,
        email_id: str,
        account_id: Optional[UUID] = None,
    ) -> Dict[str, Any]:
        """Archive an email (remove INBOX label)."""
        return await self.modify_email(
            user=user,
            email_id=email_id,
            remove_labels=["INBOX"],
            account_id=account_id,
        )

    async def trash_email(
        self,
        user: User,
        email_id: str,
        account_id: Optional[UUID] = None,
    ) -> Dict[str, Any]:
        """Move email to trash."""
        return await self.modify_email(
            user=user,
            email_id=email_id,
            add_labels=["TRASH"],
            account_id=account_id,
        )

    async def star_email(
        self,
        user: User,
        email_id: str,
        account_id: Optional[UUID] = None,
    ) -> Dict[str, Any]:
        """Star an email."""
        return await self.modify_email(
            user=user,
            email_id=email_id,
            add_labels=["STARRED"],
            account_id=account_id,
        )

    async def mark_read(
        self,
        user: User,
        email_id: str,
        account_id: Optional[UUID] = None,
    ) -> Dict[str, Any]:
        """Mark email as read."""
        return await self.modify_email(
            user=user,
            email_id=email_id,
            remove_labels=["UNREAD"],
            account_id=account_id,
        )

    async def mark_unread(
        self,
        user: User,
        email_id: str,
        account_id: Optional[UUID] = None,
    ) -> Dict[str, Any]:
        """Mark email as unread."""
        return await self.modify_email(
            user=user,
            email_id=email_id,
            add_labels=["UNREAD"],
            account_id=account_id,
        )

    def _create_message(
        self,
        to: str,
        subject: str,
        body: str,
        cc: Optional[str] = None,
        bcc: Optional[str] = None,
        reply_to_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Create a MIME message for sending."""
        from email.mime.text import MIMEText
        from email.mime.multipart import MIMEMultipart

        message = MIMEMultipart()
        message["to"] = to
        message["subject"] = subject

        if cc:
            message["cc"] = cc
        if bcc:
            message["bcc"] = bcc
        if reply_to_id:
            message["In-Reply-To"] = reply_to_id
            message["References"] = reply_to_id

        message.attach(MIMEText(body, "html"))

        raw = base64.urlsafe_b64encode(message.as_bytes()).decode()
        return {"raw": raw}