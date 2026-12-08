"""Authentication API routes."""
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.responses import RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.core.security import (
    get_current_user,
    get_current_active_user,
    create_token_pair,
)
from app.models.user import User
from app.schemas.auth import (
    TokenResponse,
    GoogleAuthRequest,
    GoogleCallbackRequest,
    RefreshTokenRequest,
    UserResponse,
    ChangePasswordRequest,
)
from app.services.auth import AuthService


router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.get("/google")
async def google_auth(
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """Initiate Google OAuth flow."""
    auth_service = AuthService(db)

    # Generate state for CSRF protection
    import secrets
    state = secrets.token_urlsafe(32)

    # Store state in session/redis (simplified - use Redis in production)
    request.session["oauth_state"] = state

    auth_url = auth_service.get_google_auth_url(state)
    return RedirectResponse(url=auth_url)


@router.get("/google/callback")
async def google_callback(
    request: Request,
    code: str,
    state: str,
    db: AsyncSession = Depends(get_db),
):
    """Handle Google OAuth callback."""
    # Verify state
    stored_state = request.session.get("oauth_state")
    if not stored_state or stored_state != state:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid OAuth state",
        )

    auth_service = AuthService(db)

    try:
        result = await auth_service.handle_google_callback(code)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Authentication failed: {str(e)}",
        )

    user = result["user"]
    tokens = result["tokens"]

    # Clear state
    request.session.pop("oauth_state", None)

    # Redirect to frontend with tokens
    frontend_url = f"{settings.FRONTEND_URL}/auth/callback"
    redirect_url = f"{frontend_url}?access_token={tokens['access_token']}&refresh_token={tokens['refresh_token']}"

    return RedirectResponse(url=redirect_url)


@router.post("/google/token", response_model=TokenResponse)
async def google_token(
    request: GoogleCallbackRequest,
    db: AsyncSession = Depends(get_db),
):
    """Exchange Google auth code for tokens (for frontend handling OAuth)."""
    auth_service = AuthService(db)

    try:
        result = await auth_service.handle_google_callback(request.code)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Authentication failed: {str(e)}",
        )

    return TokenResponse(**result["tokens"])


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(
    request: RefreshTokenRequest,
    db: AsyncSession = Depends(get_db),
):
    """Refresh access token using refresh token."""
    auth_service = AuthService(db)

    try:
        tokens = await auth_service.refresh_access_token(request.refresh_token)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e),
        )

    return TokenResponse(**tokens)


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: User = Depends(get_current_active_user),
):
    """Get current user information."""
    return UserResponse.model_validate(current_user)


@router.post("/logout")
async def logout(
    response: Response,
    current_user: User = Depends(get_current_active_user),
):
    """Logout user (client should delete tokens)."""
    # In a production system, you'd blacklist the refresh token
    return {"message": "Logged out successfully"}


@router.post("/change-password")
async def change_password(
    request: ChangePasswordRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Change user password."""
    auth_service = AuthService(db)

    # Verify current password if user has one
    if current_user.hashed_password:
        from app.core.security import verify_password
        if not verify_password(request.current_password, current_user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Current password is incorrect",
            )

    await auth_service.change_password(current_user, request.new_password)
    return {"message": "Password changed successfully"}


@router.delete("/account")
async def delete_account(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Delete user account."""
    await db.delete(current_user)
    await db.flush()
    return {"message": "Account deleted successfully"}