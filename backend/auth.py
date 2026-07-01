from __future__ import annotations

from typing import Optional
from uuid import UUID

from fastapi import Depends, HTTPException, Request
from sqlmodel import Session

from backend.db import get_session
from backend.models import DiscordUser


def get_current_user_id(request: Request) -> Optional[UUID]:
    if not hasattr(request, "session"):
        return None

    raw = request.session.get("user_id")
    if not raw:
        return None

    try:
        return UUID(str(raw))
    except ValueError:
        return None


def require_current_user_id(request: Request) -> UUID:
    user_id = get_current_user_id(request)
    if not user_id:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return user_id


def require_current_user(
    user_id: UUID = Depends(require_current_user_id),
    session: Session = Depends(get_session),
) -> DiscordUser:
    user = session.get(DiscordUser, user_id)
    if user is None:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return user
