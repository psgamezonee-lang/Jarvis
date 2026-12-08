"""Authentication service."""
from datetime import datetime, timezone
from uuid import UUID
from typing import Optional, Dict, Any
from urllib.parse import urlencode

import httpx
from authlib.integrations.httpx_client import AsyncOAuth2Client
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update

from app.core.config import settings
from app.core.security import (
    create_token_pair,
    verify_password,
    get_password_hash,
)
from app.models.user import User, UserRole, GmailAccount


class AuthService:
    """Authentication service handling user auth, Google OAuth, and tokens."""

    def __init__(self, db: AsyncSession):
        self.db = db

    # --- Google OAuth ---

    def get_google_auth_url(self, state: str) -> str:
        """Generate Google OAuth authorization URL."""
        params = {
            "client_id": settings.GOOGLE_CLIENT_ID,
            "redirect_uri": settings.GOOGLE_REDIRECT_URI,
            "response_type": "code",
            "scope": " ".join(settings.GOOGLE_SCOPES),
            "state": state,
            "access_type": "offline",
            "prompt": "consent",
        }
        return f"https://accounts.google.com/o/oauth2/v2/auth?{urlencode(params)}"

    async def handle_google_callback(self, code: str) -> Dict[str, Any]:
        """Handle Google OAuth callback and create/update user."""
        # Exchange code for tokens
        async with AsyncOAuth2Client(
            client_id=settings.GOOGLE_CLIENT_ID,
            client_secret=settings.GOOGLE_CLIENT_SECRET,
        ) as client:
            token_response = await client.fetch_token(
                "https://oauth2.googleapis.com/token",
                grant_type="authorization_code",
                code=code,
                redirect_uri=settings.GOOGLE_REDIRECT_URI,
            )

        access_token = token_response["access_token"]
        refresh_token = token_response.get("refresh_token")
        expires_in = token_response.get("expires_in", 3600)
        id_token = token_response.get("id_token")

        # Get user info from Google
        async with httpx.AsyncClient() as client:
            userinfo_response = await client.get(
                "https://www.googleapis.com/oauth2/v3/userinfo",
                headers={"Authorization": f"Bearer {access_token}"},
            )
            userinfo = userinfo_response.json()

        google_id = userinfo["sub"]
        email = userinfo["email"]
        full_name = userinfo.get("name")
        avatar_url = userinfo.get("picture")

        # Find or create user
        user = await self._get_or_create_user(
            google_id=google_id,
            email=email,
            full_name=full_name,
            avatar_url=avatar_url,
        )

        # Update Google tokens
        await self._update_google_tokens(
            user=user,
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=expires_in,
        )

        # Create token pair
        tokens = create_token_pair(user)

        return {
            "user": user,
            "tokens": tokens,
            "is_new_user": user.created_at == user.updated_at,
        }

    async def _get_or_create_user(
        self,
        google_id: str,
        email: str,
        full_name: Optional[str] = None,
        avatar_url: Optional[str] = None,
    ) -> User:
        """Get existing user or create new one."""
        # Try to find by Google ID
        result = await self.db.execute(
            select(User).where(User.google_id == google_id)
        )
        user = result.scalar_one_or_none()

        if user:
            # Update user info
            user.full_name = full_name
            user.avatar_url = avatar_url
            user.last_login_at = datetime.now(timezone.utc)
            user.is_verified = True
            await self.db.flush()
            return user

        # Try to find by email
        result = await self.db.execute(select(User).where(User.email == email))
        user = result.scalar_one_or_none()

        if user:
            # Link Google account
            user.google_id = google_id
            user.full_name = full_name or user.full_name
            user.avatar_url = avatar_url or user.avatar_url
            user.last_login_at = datetime.now(timezone.utc)
            user.is_verified = True
            await self.db.flush()
            return user

        # Create new user
        user = User(
            email=email,
            google_id=google_id,
            full_name=full_name,
            avatar_url=avatar_url,
            is_verified=True,
            last_login_at=datetime.now(timezone.utc),
            role=UserRole.USER,
        )
        self.db.add(user)
        await self.db.flush()
        return user

    async def _update_google_tokens(
        self,
        user: User,
        access_token: str,
        refresh_token: Optional[str],
        expires_in: int,
    ) -> None:
        """Update user's Google tokens."""
        expires_at = datetime.now(timezone.utc).replace(
            microsecond=0
        ) + __import__("datetime").timedelta(seconds=expires_in - 60)  # Buffer

        user.google_access_token = access_token
        if refresh_token:
            user.google_refresh_token = refresh_token
        user.google_token_expires_at = expires_at

        await self.db.flush()

    # --- Gmail Account Management ---

    async def add_gmail_account(
        self,
        user: User,
        access_token: str,
        refresh_token: Optional[str],
        expires_in: int,
        scopes: list,
        email: str,
    ) -> GmailAccount:
        """Add or update a Gmail account for the user."""
        expires_at = datetime.now(timezone.utc).replace(
            microsecond=0
        ) + __import__("datetime").timedelta(seconds=expires_in - 60)

        # Check if account already exists
        result = await self.db.execute(
            select(GmailAccount).where(
                GmailAccount.user_id == user.id,
                GmailAccount.email == email,
            )
        )
        account = result.scalar_one_or_none()

        if account:
            account.access_token = access_token
            account.refresh_token = refresh_token
            account.token_expires_at = expires_at
            account.scopes = scopes
            account.is_active = True
        else:
            # Check if this is the first account (make it primary)
            result = await self.db.execute(
                select(GmailAccount).where(GmailAccount.user_id == user.id)
            )
            is_first = result.scalar_one_or_none() is None

            account = GmailAccount(
                user_id=user.id,
                email=email,
                access_token=access_token,
                refresh_token=refresh_token,
                token_expires_at=expires_at,
                scopes=scopes,
                is_primary=is_first,
                is_active=True,
            )
            self.db.add(account)

        await self.db.flush()
        return account

    async def get_gmail_accounts(self, user: User) -> list[GmailAccount]:
        """Get all Gmail accounts for user."""
        result = await self.db.execute(
            select(GmailAccount)
            .where(GmailAccount.user_id == user.id, GmailAccount.is_active == True)
            .order_by(GmailAccount.is_primary.desc())
        )
        return list(result.scalars().all())

    async def get_primary_gmail_account(self, user: User) -> Optional[GmailAccount]:
        """Get primary Gmail account for user."""
        result = await self.db.execute(
            select(GmailAccount).where(
                GmailAccount.user_id == user.id,
                GmailAccount.is_primary == True,
                GmailAccount.is_active == True,
            )
        )
        return result.scalar_one_or_none()

    # --- Token Management ---

    async def refresh_access_token(self, refresh_token: str) -> Dict[str, str]:
        """Refresh access token using refresh token."""
        payload = __import__("jose").jwt.decode(
            refresh_token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM]
        )

        if payload.get("type") != "refresh":
            raise ValueError("Invalid token type")

        user_id = payload.get("sub")
        result = await self.db.execute(select(User).where(User.id == user_id))
        user = result.scalar_one_or_none()

        if not user or not user.is_active:
            raise ValueError("User not found or inactive")

        return create_token_pair(user)

    async def revoke_refresh_token(self, refresh_token: str) -> bool:
        """Revoke a refresh token (add to blacklist in Redis)."""
        # In a production system, you'd add the token JTI to a Redis blacklist
        # For now, we'll just return True
        return True

    # --- Password Auth (for non-OAuth users) ---

    async def authenticate_user(self, email: str, password: str) -> Optional[User]:
        """Authenticate user with email and password."""
        result = await self.db.execute(select(User).where(User.email == email))
        user = result.scalar_one_or_none()

        if not user or not user.hashed_password:
            return None

        if not verify_password(password, user.hashed_password):
            return None

        user.last_login_at = datetime.now(timezone.utc)
        await self.db.flush()
        return user

    async def create_user_with_password(
        self,
        email: str,
        password: str,
        full_name: Optional[str] = None,
    ) -> User:
        """Create a new user with password authentication."""
        result = await self.db.execute(select(User).where(User.email == email))
        if result.scalar_one_or_none():
            raise ValueError("Email already registered")

        user = User(
            email=email,
            hashed_password=get_password_hash(password),
            full_name=full_name,
            is_verified=False,
            role=UserRole.USER,
        )
        self.db.add(user)
        await self.db.flush()
        return user

    async def change_password(self, user: User, new_password: str) -> None:
        """Change user's password."""
        user.hashed_password = get_password_hash(new_password)
        await self.db.flush()