from enum import StrEnum
from typing import Annotated

import structlog
from fastapi import Depends, HTTPException, Security, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from pydantic import BaseModel

log = structlog.get_logger()
security = HTTPBearer()


class Role(StrEnum):
    HR = "hr"
    MANAGER = "manager"


class CurrentUser(BaseModel):
    sub: str
    email: str
    role: Role
    employee_id: str


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials, Security(security)],
) -> CurrentUser:
    try:
        # API Gateway Cognito authorizer already validated the token signature.
        # We only need to read the claims.
        claims = jwt.get_unverified_claims(credentials.credentials)
    except JWTError as exc:
        log.warning("token_decode_failed", error=str(exc))
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token"
        ) from exc

    role_value = claims.get("custom:role", "manager")
    try:
        role = Role(role_value)
    except ValueError:
        role = Role.MANAGER

    return CurrentUser(
        sub=claims["sub"],
        email=claims.get("email", ""),
        role=role,
        employee_id=claims.get("custom:employee_id", claims["sub"]),
    )


def require_hr(user: Annotated[CurrentUser, Depends(get_current_user)]) -> CurrentUser:
    if user.role != Role.HR:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="HR role required"
        )
    return user
