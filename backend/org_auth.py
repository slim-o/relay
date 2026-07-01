from __future__ import annotations

from typing import Optional
from uuid import UUID

from fastapi import Depends, HTTPException
from sqlmodel import Session, select

from backend.auth import require_current_user
from backend.db import get_session
from backend.models import DiscordUser, OrganisationMember


def require_org_member(
    org_id: UUID,
    user: DiscordUser = Depends(require_current_user),
    session: Session = Depends(get_session),
) -> OrganisationMember:
    membership = session.exec(
        select(OrganisationMember).where(
            OrganisationMember.organisation_id == org_id,
            OrganisationMember.user_id == user.id,
        )
    ).first()
    if membership is None:
        raise HTTPException(status_code=403, detail="Forbidden")
    return membership


def require_org_role(allowed_roles: set[str]):
    def _dep(membership: OrganisationMember = Depends(require_org_member)) -> OrganisationMember:
        if membership.role not in allowed_roles:
            raise HTTPException(status_code=403, detail="Forbidden")
        return membership

    return _dep

