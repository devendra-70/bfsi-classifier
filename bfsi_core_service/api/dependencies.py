# api/dependencies.py

from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import jwt

from core.security import decode_access_token
from core.rate_limit import is_rate_limited
from config.settings import settings

security = HTTPBearer()


async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> dict:
    """
    Decodes the stateless JWT and validates the user.
    Fails fast if the token is tampered with or expired.
    """
    try:
        return decode_access_token(credentials.credentials)
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Session expired. Please log in again.")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid authentication token.")


async def require_super_admin(user: dict = Depends(get_current_user)) -> dict:
    """
    Strict RBAC enforcement for the telemetry dashboard.
    """
    if user.get("role") != "super_admin":
        raise HTTPException(status_code=403, detail="Insufficient administrative privileges.")
    return user


async def enforce_rate_limits(request: Request, user: dict = Depends(get_current_user)) -> bool:
    """
    Two-layer firewall checking both IP footprint and authenticated User ID.
    Returns standard HTTP 429 Retry-After headers on breach.
    """
    client_ip = request.client.host
    user_id = user.get("user_id")

    # Layer 1: IP Anonymity Check
    if await is_rate_limited(f"ip:{client_ip}", settings.RATE_LIMIT_IP_PER_MIN, 60):
        raise HTTPException(
            status_code=429,
            detail="Please wait before submitting another request.",
            headers={"Retry-After": "60"}
        )

    # Layer 2: Authenticated User Bounds
    if await is_rate_limited(f"user:{user_id}", settings.RATE_LIMIT_USER_PER_DAY, 86400):
        raise HTTPException(
            status_code=429,
            detail="Daily complaint submission limit reached.",
            headers={"Retry-After": "86400"}
        )

    return True