"""
Security utilities and FastAPI authentication dependencies.
Validates Supabase JWT access tokens and enforces Role-Based Access Control (RBAC).
"""

from typing import Annotated, Callable
from uuid import UUID
from fastapi import Depends, HTTPException, Security, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.supabase_client import get_supabase_admin_client, get_supabase_client
from app.models.enums import UserRole
from app.models.tables import Profile
from app.repositories.profile_repository import ProfileRepository

# Bearer token extractor
security_bearer = HTTPBearer(auto_error=True)
_profile_repo = ProfileRepository()


def verify_supabase_jwt(credentials: HTTPAuthorizationCredentials) -> dict:
    """Verify Supabase JWT token with Supabase Auth service.
    Returns user payload dict containing 'id' and 'email'.
    """
    token = credentials.credentials
    try:
        # Call Supabase auth to get the user corresponding to this access token
        sb_client = get_supabase_client()
        user_response = sb_client.auth.get_user(token)

        if not user_response or not user_response.user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authentication credentials.",
                headers={"WWW-Authenticate": "Bearer"},
            )

        user = user_response.user
        return {
            "id": str(user.id),
            "email": user.email,
            "user_metadata": user.user_metadata or {},
        }
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Authentication failed: {str(exc)}",
            headers={"WWW-Authenticate": "Bearer"},
        )


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials, Security(security_bearer)],
) -> Profile:
    """FastAPI dependency to retrieve the verified Profile for the caller."""
    token_user = verify_supabase_jwt(credentials)
    user_id = token_user["id"]

    profile = _profile_repo.get_by_id(user_id)
    if not profile:
        # Graceful fallback: If profile was not automatically created by trigger,
        # provision it here using verified Auth details.
        email = token_user.get("email", "")
        meta = token_user.get("user_metadata", {})
        full_name = meta.get("full_name", email.split("@")[0] if "@" in email else "User")

        profile_data = {
            "id": user_id,
            "email": email,
            "full_name": full_name,
            "role": UserRole.MEMBER.value,
            "is_verified": False,
        }
        try:
            profile = _profile_repo.create(profile_data)
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User profile could not be found or provisioned.",
            )

    return profile


def require_role(required_role: UserRole) -> Callable[[Profile], Profile]:
    """Dependency factory that enforces a specific role."""

    def role_checker(
        current_user: Annotated[Profile, Depends(get_current_user)],
    ) -> Profile:
        if current_user.role != required_role:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access forbidden: requires '{required_role.value}' role.",
            )
        return current_user

    return role_checker


async def require_admin(
    current_user: Annotated[Profile, Depends(get_current_user)],
) -> Profile:
    """Enforces administrator role (ADMINISTRATOR, GLOBAL_ADMIN, or INSTITUTION_ADMIN)."""
    if current_user.role not in (UserRole.ADMINISTRATOR, UserRole.GLOBAL_ADMIN, UserRole.INSTITUTION_ADMIN):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access forbidden: requires Administrator privileges.",
        )
    return current_user


async def require_global_admin(
    current_user: Annotated[Profile, Depends(get_current_user)],
) -> Profile:
    """Enforces GLOBAL_ADMIN or platform ADMINISTRATOR privileges."""
    if current_user.role not in (UserRole.ADMINISTRATOR, UserRole.GLOBAL_ADMIN):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access forbidden: requires Global Administrator privileges.",
        )
    return current_user


async def require_storage_member(
    current_user: Annotated[Profile, Depends(get_current_user)],
) -> Profile:
    """Enforces approved STORAGE_MEMBER privileges."""
    if current_user.role not in (UserRole.STORAGE_MEMBER, UserRole.ADMINISTRATOR, UserRole.GLOBAL_ADMIN):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access forbidden: requires approved Storage Member privileges.",
        )
    return current_user


async def require_security(
    current_user: Annotated[Profile, Depends(get_current_user)],
) -> Profile:
    """Enforces SECURITY role."""
    if current_user.role != UserRole.SECURITY:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access forbidden: requires Security Personnel privileges.",
        )
    return current_user


async def require_admin_or_security(
    current_user: Annotated[Profile, Depends(get_current_user)],
) -> Profile:
    """Enforces ADMINISTRATOR or SECURITY role."""
    if current_user.role not in (UserRole.ADMINISTRATOR, UserRole.SECURITY):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access forbidden: requires Administrator or Security privileges.",
        )
    return current_user
