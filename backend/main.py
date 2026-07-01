from __future__ import annotations

from datetime import datetime, timedelta, timezone
import asyncio
import secrets
from typing import Optional
from uuid import UUID

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import RedirectResponse
import httpx
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlmodel import Session, select
from starlette.middleware.sessions import SessionMiddleware

from backend.auth import require_current_user
from backend.db import create_db_and_tables, get_session
from backend.discord_client import DiscordApiError, DiscordClient
from backend.models import (
    DiscordGuildRead,
    DiscordGuildConnection,
    DiscordGuildConnectionCreate,
    DiscordGuildConnectionRead,
    DiscordRoleMapping,
    DiscordRoleMappingCreate,
    DiscordRoleMappingRead,
    DiscordRoleJob,
    DiscordRoleJobEnqueue,
    DiscordRoleJobRead,
    DiscordOAuthToken,
    DiscordUser,
    DiscordUserRead,
    OrganisationMember,
    EntitlementAction,
    Organisation,
    OrganisationCreate,
    OrganisationRead,
    OrganisationUpdate,
    PayPalConfig,
    PayPalConfigRead,
    PayPalConfigUpsert,
    PayPalCheckoutSession,
    PayPalCheckoutStart,
    PayPalCheckoutStartBySlug,
    PayPalCheckoutStartResponse,
    PayPalWebhookEvent,
    PayPalWebhookEventRead,
    PublicGuildRead,
    PublicOrganisationRead,
    PublicProductRead,
    PublicProductDetailRead,
    MySubscriptionRead,
    Product,
    ProductCreate,
    ProductUpdate,
    ProductRead,
)
from backend.settings import settings
from backend.worker_discord_roles import discord_role_worker_loop
from backend.org_auth import require_org_member, require_org_role
from backend.paypal_client import PayPalApiError, PayPalClient
from backend.slugify import slugify

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.cors_allowed_origins.split(",") if o.strip()],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(SessionMiddleware, secret_key=settings.auth_session_secret, same_site="lax", https_only=False)


@app.get("/debug/session")
def debug_session(request: Request):
    # Dev helper: shows what the backend thinks your session contains.
    sess = dict(getattr(request, "session", {}) or {})
    # Don't leak oauth state.
    sess.pop("oauth_state", None)
    sess.pop("oauth_state_expires_at", None)
    return {
        "has_session": hasattr(request, "session"),
        "session": sess,
        "cookies_present": list(request.cookies.keys()),
    }


@app.on_event("startup")
def _startup() -> None:
    if settings.auto_create_db:
        create_db_and_tables()

    if settings.discord_worker_enabled and settings.discord_bot_token:
        asyncio.get_event_loop().create_task(discord_role_worker_loop())


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _parse_snowflake(value: str, *, field: str) -> int:
    try:
        # Keep Discord IDs as strings at the API boundary to avoid JS precision loss.
        return int(value)
    except (TypeError, ValueError):
        raise HTTPException(status_code=400, detail=f"Invalid {field}")


def _require_paypal_config(org_id: UUID, session: Session) -> PayPalConfig:
    cfg = session.exec(select(PayPalConfig).where(PayPalConfig.organisation_id == org_id)).first()
    if cfg is None:
        raise HTTPException(status_code=400, detail="PayPal not configured for this org")
    return cfg


def _safe_next_url(candidate: str | None) -> str | None:
    if not candidate:
        return None

    # Avoid open redirects: only allow redirects back to our configured frontend base url.
    allowed_prefixes = (
        settings.frontend_base_url.rstrip("/"),
    )
    c = candidate.strip()
    return c if any(c.startswith(p) for p in allowed_prefixes) else None


def _enqueue_discord_role_job(
    *,
    org_id: UUID,
    guild_id: int,
    user_id: int,
    role_id: int,
    action: str,
    session: Session,
) -> DiscordRoleJob:
    if action not in ("grant", "revoke"):
        raise HTTPException(status_code=400, detail="action must be 'grant' or 'revoke'")

    job = DiscordRoleJob(
        organisation_id=org_id,
        guild_id=guild_id,
        user_id=user_id,
        role_id=role_id,
        action=action,
    )
    session.add(job)
    session.commit()
    session.refresh(job)
    return job


@app.get("/auth/discord/login")
def discord_login(request: Request):
    if not settings.discord_oauth_client_id or not settings.discord_oauth_redirect_uri:
        raise HTTPException(status_code=500, detail="Discord OAuth is not configured")

    next_url = _safe_next_url(request.query_params.get("next")) or settings.post_login_redirect_url
    next_url = _safe_next_url(next_url)
    if next_url:
        request.session["post_login_redirect"] = next_url

    state = secrets.token_urlsafe(24)
    request.session["oauth_state"] = state
    request.session["oauth_state_expires_at"] = (_utc_now() + timedelta(minutes=10)).isoformat()

    params = {
        "client_id": settings.discord_oauth_client_id,
        "redirect_uri": settings.discord_oauth_redirect_uri,
        "response_type": "code",
        "scope": "identify guilds",
        "state": state,
    }
    url = httpx.URL("https://discord.com/api/oauth2/authorize").copy_merge_params(params)
    return RedirectResponse(str(url))


@app.get("/auth/discord/callback")
async def discord_callback(request: Request, code: str, state: str, session: Session = Depends(get_session)):
    if not settings.discord_oauth_client_id or not settings.discord_oauth_client_secret or not settings.discord_oauth_redirect_uri:
        raise HTTPException(status_code=500, detail="Discord OAuth is not configured")

    expected_state = request.session.get("oauth_state")
    expires_at = request.session.get("oauth_state_expires_at")
    if not expected_state or expected_state != state:
        raise HTTPException(status_code=400, detail="Invalid OAuth state")
    if expires_at:
        try:
            if datetime.fromisoformat(expires_at) < _utc_now():
                raise HTTPException(status_code=400, detail="OAuth state expired")
        except ValueError:
            pass

    token_url = "https://discord.com/api/oauth2/token"
    data = {
        "client_id": settings.discord_oauth_client_id,
        "client_secret": settings.discord_oauth_client_secret,
        "grant_type": "authorization_code",
        "code": code,
        "redirect_uri": settings.discord_oauth_redirect_uri,
    }
    headers = {"Content-Type": "application/x-www-form-urlencoded"}

    async with httpx.AsyncClient(timeout=20.0, trust_env=False) as client:
        token_resp = await client.post(token_url, data=data, headers=headers)
        if token_resp.status_code >= 400:
            raise HTTPException(status_code=400, detail=f"Token exchange failed: {token_resp.text}")
        token_json = token_resp.json()

        access_token = token_json.get("access_token")
        if not access_token:
            raise HTTPException(status_code=400, detail="No access_token returned from Discord")

        user_resp = await client.get(
            "https://discord.com/api/v10/users/@me",
            headers={"Authorization": f"Bearer {access_token}"},
        )
        if user_resp.status_code >= 400:
            raise HTTPException(status_code=400, detail=f"Failed to fetch user: {user_resp.text}")
        discord_user = user_resp.json()

    discord_user_id = int(discord_user["id"])
    username = discord_user.get("username") or ""
    global_name = discord_user.get("global_name")
    avatar = discord_user.get("avatar")

    expires_in = int(token_json.get("expires_in") or 0)
    expires_at_dt = _utc_now() + timedelta(seconds=expires_in or 3600)

    user = session.exec(select(DiscordUser).where(DiscordUser.discord_user_id == discord_user_id)).first()
    if user is None:
        user = DiscordUser(discord_user_id=discord_user_id, username=username, global_name=global_name, avatar=avatar)
    else:
        user.username = username
        user.global_name = global_name
        user.avatar = avatar
        user.updated_at = _utc_now()

    session.add(user)
    session.commit()
    session.refresh(user)

    token = session.exec(select(DiscordOAuthToken).where(DiscordOAuthToken.user_id == user.id)).first()
    if token is None:
        token = DiscordOAuthToken(
            user_id=user.id,
            access_token=access_token,
            refresh_token=token_json.get("refresh_token"),
            expires_at=expires_at_dt,
            scope=token_json.get("scope"),
            token_type=token_json.get("token_type"),
        )
    else:
        token.access_token = access_token
        token.refresh_token = token_json.get("refresh_token")
        token.expires_at = expires_at_dt
        token.scope = token_json.get("scope")
        token.token_type = token_json.get("token_type")
        token.updated_at = _utc_now()

    session.add(token)
    session.commit()

    request.session["user_id"] = str(user.id)

    redirect_to = request.session.pop("post_login_redirect", None)
    if redirect_to:
        return RedirectResponse(redirect_to)

    return {"status": "ok", "user_id": str(user.id)}


@app.post("/auth/logout")
def logout(request: Request):
    request.session.clear()
    return {"status": "ok"}


@app.get("/me", response_model=DiscordUserRead)
def me(user: DiscordUser = Depends(require_current_user)):
    return user


@app.get("/me/guilds", response_model=list[DiscordGuildRead])
async def my_guilds(user: DiscordUser = Depends(require_current_user), session: Session = Depends(get_session)):
    token = session.exec(select(DiscordOAuthToken).where(DiscordOAuthToken.user_id == user.id)).first()
    if token is None:
        raise HTTPException(status_code=401, detail="Not authenticated")
    if token.expires_at <= _utc_now():
        raise HTTPException(status_code=401, detail="Discord access token expired; re-login required")

    async with httpx.AsyncClient(timeout=20.0, trust_env=False) as client:
        resp = await client.get(
            "https://discord.com/api/v10/users/@me/guilds",
            headers={"Authorization": f"Bearer {token.access_token}"},
        )
        if resp.status_code >= 400:
            raise HTTPException(status_code=400, detail=f"Failed to fetch guilds: {resp.text}")

        payload = resp.json()
        # Keep only a stable subset for now.
        return [
            {
                "id": g.get("id"),
                "name": g.get("name"),
                "icon": g.get("icon"),
                "owner": g.get("owner"),
                "permissions": g.get("permissions"),
            }
            for g in payload
        ]


@app.get("/me/subscriptions", response_model=list[MySubscriptionRead])
def my_subscriptions(user: DiscordUser = Depends(require_current_user), session: Session = Depends(get_session)):
    rows = session.exec(
        select(PayPalCheckoutSession, Organisation, Product, DiscordGuildConnection)
        .join(Organisation, Organisation.id == PayPalCheckoutSession.organisation_id)
        .join(Product, Product.id == PayPalCheckoutSession.product_id)
        .join(
            DiscordGuildConnection,
            (DiscordGuildConnection.organisation_id == PayPalCheckoutSession.organisation_id)
            & (DiscordGuildConnection.guild_id == PayPalCheckoutSession.guild_id),
            isouter=True,
        )
        .where(PayPalCheckoutSession.discord_user_id == user.discord_user_id)
        .order_by(PayPalCheckoutSession.created_at.desc())
        .limit(50)
    )

    out: list[dict] = []
    for s, org, product, guild in rows:
        out.append(
            {
                "session_id": s.id,
                "organisation_id": org.id,
                "organisation_name": org.name,
                "product_id": product.id,
                "product_name": product.name,
                "guild_id": s.guild_id,
                "guild_name": getattr(guild, "guild_name", None) if guild else None,
                "status": s.status,
                "paypal_subscription_id": s.paypal_subscription_id,
                "created_at": s.created_at,
                "updated_at": s.updated_at,
            }
        )
    return out


@app.post("/me/subscriptions/{session_id}/cancel")
async def cancel_my_subscription(
    session_id: UUID,
    user: DiscordUser = Depends(require_current_user),
    session: Session = Depends(get_session),
):
    checkout = session.get(PayPalCheckoutSession, session_id)
    if checkout is None:
        raise HTTPException(status_code=404, detail="Not found")
    if checkout.discord_user_id != user.discord_user_id:
        raise HTTPException(status_code=403, detail="Forbidden")
    if not checkout.paypal_subscription_id:
        raise HTTPException(status_code=400, detail="No PayPal subscription id on session")

    cfg = _require_paypal_config(checkout.organisation_id, session)
    client = PayPalClient(environment=cfg.environment, client_id=cfg.client_id, client_secret=cfg.client_secret)
    try:
        await client.cancel_subscription(subscription_id=checkout.paypal_subscription_id)
    except PayPalApiError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e

    checkout.status = "cancelled"
    checkout.updated_at = _utc_now()
    session.add(checkout)
    session.commit()

    # Enqueue revoke immediately (webhook should also arrive, but this makes UX snappier).
    mapping = session.exec(
        select(DiscordRoleMapping).where(
            DiscordRoleMapping.organisation_id == checkout.organisation_id,
            DiscordRoleMapping.guild_id == checkout.guild_id,
            DiscordRoleMapping.product_id == checkout.product_id,
        )
    ).first()
    if mapping:
        _enqueue_discord_role_job(
            org_id=checkout.organisation_id,
            guild_id=checkout.guild_id,
            user_id=checkout.discord_user_id,
            role_id=mapping.role_id,
            action="revoke",
            session=session,
        )

    return {"status": "ok"}


@app.post("/orgs/{org_id}/discord/guilds/from-oauth", response_model=DiscordGuildConnectionRead)
async def connect_discord_guild_from_oauth(
    org_id: UUID,
    payload: DiscordGuildConnectionCreate,
    user: DiscordUser = Depends(require_current_user),
    session: Session = Depends(get_session),
):
    token = session.exec(select(DiscordOAuthToken).where(DiscordOAuthToken.user_id == user.id)).first()
    if token is None or token.expires_at <= _utc_now():
        raise HTTPException(status_code=401, detail="Discord login required")

    async with httpx.AsyncClient(timeout=20.0, trust_env=False) as client:
        resp = await client.get(
            "https://discord.com/api/v10/users/@me/guilds",
            headers={"Authorization": f"Bearer {token.access_token}"},
        )
        if resp.status_code >= 400:
            raise HTTPException(status_code=400, detail=f"Failed to fetch guilds: {resp.text}")

        guilds = resp.json()

    target = next((g for g in guilds if str(g.get("id")) == str(payload.guild_id)), None)
    if target is None:
        raise HTTPException(status_code=403, detail="You do not have access to that guild")

    # Basic permission check: owner OR has MANAGE_GUILD (1<<5)
    try:
        perms = int(target.get("permissions") or "0")
    except ValueError:
        perms = 0
    is_owner = bool(target.get("owner"))
    can_manage_guild = is_owner or ((perms & (1 << 5)) != 0)
    if not can_manage_guild:
        raise HTTPException(status_code=403, detail="Missing permission to manage that guild")

    # Reuse the normal connect endpoint logic (bot validation + DB insert)
    return await connect_discord_guild(org_id=org_id, payload=payload, session=session)

@app.get("/")
def root():
    return {"message": "Relay backend running"}

@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/db/ping")
def db_ping(session: Session = Depends(get_session)):
    session.exec(text("SELECT 1"))
    return {"db": "ok"}


@app.post("/orgs", response_model=OrganisationRead)
def create_org(
    payload: OrganisationCreate,
    user: DiscordUser = Depends(require_current_user),
    session: Session = Depends(get_session),
):
    base = slugify(payload.name, max_len=60)
    slug = base
    i = 2
    while session.exec(select(Organisation).where(Organisation.slug == slug)).first() is not None:
        slug = f"{base}-{i}"
        i += 1

    org = Organisation(name=payload.name, slug=slug)
    session.add(org)
    session.commit()
    session.refresh(org)

    member = OrganisationMember(organisation_id=org.id, user_id=user.id, role="owner")
    session.add(member)
    session.commit()
    return org


@app.get("/orgs", response_model=list[OrganisationRead])
def list_orgs(user: DiscordUser = Depends(require_current_user), session: Session = Depends(get_session)):
    rows = session.exec(
        select(Organisation)
        .join(OrganisationMember, OrganisationMember.organisation_id == Organisation.id)
        .where(OrganisationMember.user_id == user.id)
        .order_by(Organisation.created_at.desc())
    )
    return list(rows)


@app.get("/public/orgs/{org_id}", response_model=PublicOrganisationRead)
def public_org(org_id: UUID, session: Session = Depends(get_session)):
    org = session.get(Organisation, org_id)
    if org is None:
        raise HTTPException(status_code=404, detail="Organisation not found")
    return {"id": org.id, "name": org.name, "slug": org.slug}


@app.get("/public/orgs/{org_id}/products", response_model=list[PublicProductRead])
def public_org_products(org_id: UUID, session: Session = Depends(get_session)):
    org = session.get(Organisation, org_id)
    if org is None:
        raise HTTPException(status_code=404, detail="Organisation not found")
    rows = session.exec(select(Product).where(Product.organisation_id == org_id).order_by(Product.created_at.desc()))
    return [{"id": p.id, "name": p.name, "slug": p.slug} for p in rows]


@app.get("/public/orgs/{org_id}/guilds", response_model=list[PublicGuildRead])
def public_org_guilds(org_id: UUID, session: Session = Depends(get_session)):
    org = session.get(Organisation, org_id)
    if org is None:
        raise HTTPException(status_code=404, detail="Organisation not found")
    rows = session.exec(
        select(DiscordGuildConnection).where(DiscordGuildConnection.organisation_id == org_id).order_by(
            DiscordGuildConnection.created_at.desc()
        )
    )
    return [{"guild_id": g.guild_id, "guild_name": g.guild_name} for g in rows]


@app.get("/public/c/{org_slug}", response_model=PublicOrganisationRead)
def public_org_by_slug(org_slug: str, session: Session = Depends(get_session)):
    org = session.exec(select(Organisation).where(Organisation.slug == org_slug)).first()
    if org is None:
        raise HTTPException(status_code=404, detail="Organisation not found")
    return {"id": org.id, "name": org.name, "slug": org.slug}


@app.get("/public/c/{org_slug}/products", response_model=list[PublicProductRead])
def public_products_by_org_slug(org_slug: str, session: Session = Depends(get_session)):
    org = session.exec(select(Organisation).where(Organisation.slug == org_slug)).first()
    if org is None:
        raise HTTPException(status_code=404, detail="Organisation not found")

    rows = session.exec(
        select(Product)
        .where(Product.organisation_id == org.id, Product.published == True)  # noqa: E712
        .order_by(Product.created_at.desc())
    )
    return [{"id": p.id, "name": p.name, "slug": p.slug} for p in rows]


@app.get("/public/c/{org_slug}/products/{product_slug}", response_model=PublicProductDetailRead)
def public_product_detail_by_slug(org_slug: str, product_slug: str, session: Session = Depends(get_session)):
    org = session.exec(select(Organisation).where(Organisation.slug == org_slug)).first()
    if org is None:
        raise HTTPException(status_code=404, detail="Organisation not found")

    product = session.exec(
        select(Product).where(
            Product.organisation_id == org.id,
            Product.slug == product_slug,
            Product.published == True,  # noqa: E712
        )
    ).first()
    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")

    return {
        "id": product.id,
        "name": product.name,
        "slug": product.slug,
        "cover_image_url": product.cover_image_url,
        "description": product.description,
        "price_amount": float(product.price_amount) if product.price_amount is not None else None,
        "price_currency": product.price_currency,
        "billing_interval_unit": product.billing_interval_unit,
        "billing_interval_count": product.billing_interval_count,
        "faqs": product.faqs or [],
    }


@app.get("/public/c/{org_slug}/guilds", response_model=list[PublicGuildRead])
def public_guilds_by_org_slug(org_slug: str, session: Session = Depends(get_session)):
    org = session.exec(select(Organisation).where(Organisation.slug == org_slug)).first()
    if org is None:
        raise HTTPException(status_code=404, detail="Organisation not found")

    rows = session.exec(
        select(DiscordGuildConnection).where(DiscordGuildConnection.organisation_id == org.id).order_by(
            DiscordGuildConnection.created_at.desc()
        )
    )
    return [{"guild_id": g.guild_id, "guild_name": g.guild_name} for g in rows]


@app.get("/orgs/{org_id}", response_model=OrganisationRead)
def get_org(
    org_id: UUID,
    _: OrganisationMember = Depends(require_org_member),
    session: Session = Depends(get_session),
):
    org = session.get(Organisation, org_id)
    if org is None:
        raise HTTPException(status_code=404, detail="Organisation not found")
    return org


@app.patch("/orgs/{org_id}", response_model=OrganisationRead)
def update_org(
    org_id: UUID,
    payload: OrganisationUpdate,
    _: OrganisationMember = Depends(require_org_role({"owner", "admin"})),
    session: Session = Depends(get_session),
):
    org = session.get(Organisation, org_id)
    if org is None:
        raise HTTPException(status_code=404, detail="Organisation not found")

    if payload.name is not None:
        org.name = payload.name

    if payload.slug is not None:
        desired = slugify(payload.slug, max_len=60)
        existing = session.exec(select(Organisation).where(Organisation.slug == desired, Organisation.id != org_id)).first()
        if existing is not None:
            raise HTTPException(status_code=400, detail="Organisation slug already in use")
        org.slug = desired

    session.add(org)
    session.commit()
    session.refresh(org)
    return org


@app.post("/orgs/{org_id}/products", response_model=ProductRead)
def create_product(
    org_id: UUID,
    payload: ProductCreate,
    _: OrganisationMember = Depends(require_org_member),
    session: Session = Depends(get_session),
):
    base = slugify(payload.slug or payload.name, max_len=60)
    slug = base
    i = 2
    while (
        session.exec(
            select(Product).where(Product.organisation_id == org_id, Product.slug == slug)
        ).first()
        is not None
    ):
        slug = f"{base}-{i}"
        i += 1

    published = payload.published if payload.published is not None else True
    product = Product(
        organisation_id=org_id,
        name=payload.name,
        slug=slug,
        external_ref=payload.external_ref,
        published=published,
        cover_image_url=payload.cover_image_url,
        description=payload.description,
        price_amount=payload.price_amount,
        price_currency=payload.price_currency,
        billing_interval_unit=payload.billing_interval_unit,
        billing_interval_count=payload.billing_interval_count,
        faqs=payload.faqs or [],
    )
    session.add(product)
    session.commit()
    session.refresh(product)
    return product


@app.get("/orgs/{org_id}/products", response_model=list[ProductRead])
def list_products(org_id: UUID, _: OrganisationMember = Depends(require_org_member), session: Session = Depends(get_session)):
    rows = session.exec(select(Product).where(Product.organisation_id == org_id).order_by(Product.created_at.desc()))
    return list(rows)


@app.get("/orgs/{org_id}/products/{product_id}", response_model=ProductRead)
def get_product(
    org_id: UUID,
    product_id: UUID,
    _: OrganisationMember = Depends(require_org_member),
    session: Session = Depends(get_session),
):
    product = session.exec(select(Product).where(Product.organisation_id == org_id, Product.id == product_id)).first()
    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")
    return product


@app.patch("/orgs/{org_id}/products/{product_id}", response_model=ProductRead)
def update_product(
    org_id: UUID,
    product_id: UUID,
    payload: ProductUpdate,
    _: OrganisationMember = Depends(require_org_role({"owner", "admin"})),
    session: Session = Depends(get_session),
):
    product = session.exec(select(Product).where(Product.organisation_id == org_id, Product.id == product_id)).first()
    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")

    if payload.name is not None:
        product.name = payload.name
    if payload.external_ref is not None:
        product.external_ref = payload.external_ref
    if payload.published is not None:
        product.published = payload.published
    if payload.cover_image_url is not None:
        product.cover_image_url = payload.cover_image_url
    if payload.description is not None:
        product.description = payload.description
    if payload.price_amount is not None:
        product.price_amount = payload.price_amount
    if payload.price_currency is not None:
        product.price_currency = payload.price_currency
    if payload.billing_interval_unit is not None:
        product.billing_interval_unit = payload.billing_interval_unit
    if payload.billing_interval_count is not None:
        product.billing_interval_count = payload.billing_interval_count
    if payload.faqs is not None:
        product.faqs = payload.faqs

    if payload.slug is not None:
        desired = slugify(payload.slug, max_len=60)
        existing = session.exec(
            select(Product).where(
                Product.organisation_id == org_id,
                Product.slug == desired,
                Product.id != product_id,
            )
        ).first()
        if existing is not None:
            raise HTTPException(status_code=400, detail="Product slug already in use for this org")
        product.slug = desired

    product.updated_at = _utc_now()
    session.add(product)
    session.commit()
    session.refresh(product)
    return product


@app.put("/orgs/{org_id}/providers/paypal", response_model=PayPalConfigRead)
def upsert_paypal_config(
    org_id: UUID,
    payload: PayPalConfigUpsert,
    _: OrganisationMember = Depends(require_org_role({"owner", "admin"})),
    session: Session = Depends(get_session),
):
    if payload.environment not in ("sandbox", "live"):
        raise HTTPException(status_code=400, detail="environment must be 'sandbox' or 'live'")

    existing = session.exec(select(PayPalConfig).where(PayPalConfig.organisation_id == org_id)).first()
    if existing is None:
        if not payload.client_id or not payload.client_secret:
            raise HTTPException(status_code=400, detail="client_id and client_secret are required to create PayPal config")
        existing = PayPalConfig(
            organisation_id=org_id,
            environment=payload.environment,
            client_id=payload.client_id,
            client_secret=payload.client_secret,
            webhook_id=payload.webhook_id,
        )
    else:
        existing.environment = payload.environment
        if payload.client_id:
            existing.client_id = payload.client_id
        if payload.client_secret:
            existing.client_secret = payload.client_secret
        if payload.webhook_id is not None:
            existing.webhook_id = payload.webhook_id
        existing.updated_at = _utc_now()

    session.add(existing)
    session.commit()
    session.refresh(existing)
    return existing


@app.get("/orgs/{org_id}/providers/paypal", response_model=PayPalConfigRead)
def get_paypal_config(
    org_id: UUID,
    _: OrganisationMember = Depends(require_org_member),
    session: Session = Depends(get_session),
):
    return _require_paypal_config(org_id, session)


@app.post("/orgs/{org_id}/webhooks/paypal")
async def paypal_webhook(org_id: UUID, request: Request, session: Session = Depends(get_session)):
    cfg = _require_paypal_config(org_id, session)
    if not cfg.webhook_id:
        raise HTTPException(status_code=400, detail="PayPal webhook_id is not set for this org")

    body = await request.json()
    event_id = body.get("id")
    event_type = body.get("event_type") or "unknown"
    resource_type = body.get("resource_type")
    summary = body.get("summary")

    client = PayPalClient(environment=cfg.environment, client_id=cfg.client_id, client_secret=cfg.client_secret)
    try:
        verification_status = await client.verify_webhook_signature(
            webhook_id=cfg.webhook_id,
            headers=dict(request.headers),
            body=body,
        )
    except PayPalApiError as e:
        # Still persist the event for debugging.
        verification_status = f"ERROR: {e}"

    verified = verification_status == "SUCCESS"

    row = PayPalWebhookEvent(
        organisation_id=org_id,
        paypal_event_id=event_id,
        event_type=event_type,
        resource_type=resource_type,
        summary=summary,
        verified=verified,
        verification_status=verification_status,
        payload=body,
    )
    session.add(row)
    session.commit()

    # If verified, attempt to map this PayPal subscription event back to a checkout session (custom_id)
    # and enqueue the corresponding Discord entitlement job.
    if verified:
        resource = body.get("resource") or {}
        custom_id = resource.get("custom_id")
        sub_id = resource.get("id")
        if custom_id:
            try:
                session_id = UUID(str(custom_id))
                checkout = session.get(PayPalCheckoutSession, session_id)
            except ValueError:
                checkout = None

            if checkout and checkout.organisation_id == org_id:
                # Update subscription id if present.
                if sub_id and not checkout.paypal_subscription_id:
                    checkout.paypal_subscription_id = str(sub_id)

                action = None
                if event_type == "BILLING.SUBSCRIPTION.ACTIVATED":
                    action = "grant"
                    checkout.status = "active"
                elif event_type in ("BILLING.SUBSCRIPTION.CANCELLED", "BILLING.SUBSCRIPTION.SUSPENDED"):
                    action = "revoke"
                    checkout.status = "cancelled"

                if action:
                    mapping = session.exec(
                        select(DiscordRoleMapping).where(
                            DiscordRoleMapping.organisation_id == org_id,
                            DiscordRoleMapping.guild_id == checkout.guild_id,
                            DiscordRoleMapping.product_id == checkout.product_id,
                        )
                    ).first()
                    if mapping:
                        _enqueue_discord_role_job(
                            org_id=org_id,
                            guild_id=checkout.guild_id,
                            user_id=checkout.discord_user_id,
                            role_id=mapping.role_id,
                            action=action,
                            session=session,
                        )

                checkout.updated_at = _utc_now()
                session.add(checkout)
                session.commit()

    return {"status": "ok", "verified": verified, "verification_status": verification_status}


@app.get("/orgs/{org_id}/paypal/webhook-events", response_model=list[PayPalWebhookEventRead])
def list_paypal_webhook_events(
    org_id: UUID,
    _: OrganisationMember = Depends(require_org_member),
    session: Session = Depends(get_session),
):
    rows = session.exec(
        select(PayPalWebhookEvent)
        .where(PayPalWebhookEvent.organisation_id == org_id)
        .order_by(PayPalWebhookEvent.created_at.desc())
        .limit(50)
    )
    return [
        {
            "id": r.id,
            "organisation_id": r.organisation_id,
            "paypal_event_id": r.paypal_event_id,
            "event_type": r.event_type,
            "verified": r.verified,
            "verification_status": r.verification_status,
            "created_at": r.created_at,
        }
        for r in rows
    ]


@app.post("/paypal/checkout/start", response_model=PayPalCheckoutStartResponse)
async def paypal_checkout_start(
    payload: PayPalCheckoutStart,
    user: DiscordUser = Depends(require_current_user),
    session: Session = Depends(get_session),
):
    cfg = _require_paypal_config(payload.organisation_id, session)

    guild_id = _parse_snowflake(payload.guild_id, field="guild_id")

    product = session.exec(
        select(Product).where(Product.organisation_id == payload.organisation_id, Product.id == payload.product_id)
    ).first()
    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")
    if not product.external_ref:
        raise HTTPException(status_code=400, detail="Product external_ref must be set to PayPal plan_id")

    # Require that the org has a mapping for this guild+product (so we know what role to grant later).
    mapping = session.exec(
        select(DiscordRoleMapping).where(
            DiscordRoleMapping.organisation_id == payload.organisation_id,
            DiscordRoleMapping.guild_id == guild_id,
            DiscordRoleMapping.product_id == payload.product_id,
        )
    ).first()
    if mapping is None:
        raise HTTPException(status_code=400, detail="No Discord role mapping for this (guild_id, product_id)")

    checkout = PayPalCheckoutSession(
        organisation_id=payload.organisation_id,
        discord_user_id=user.discord_user_id,
        guild_id=guild_id,
        product_id=payload.product_id,
        paypal_plan_id=product.external_ref,
        status="created",
    )
    session.add(checkout)
    session.commit()
    session.refresh(checkout)

    client = PayPalClient(environment=cfg.environment, client_id=cfg.client_id, client_secret=cfg.client_secret)
    return_url = f"{settings.frontend_base_url}/checkout/success?session_id={checkout.id}"
    cancel_url = f"{settings.frontend_base_url}/checkout/cancel?session_id={checkout.id}"

    try:
        sub_id, approve_url = await client.create_subscription(
            plan_id=product.external_ref,
            custom_id=str(checkout.id),
            return_url=return_url,
            cancel_url=cancel_url,
        )
    except PayPalApiError as e:
        checkout.status = "error"
        checkout.updated_at = _utc_now()
        session.add(checkout)
        session.commit()
        raise HTTPException(status_code=400, detail=str(e)) from e

    checkout.paypal_subscription_id = sub_id
    checkout.updated_at = _utc_now()
    session.add(checkout)
    session.commit()

    return {"session_id": checkout.id, "paypal_subscription_id": sub_id, "approve_url": approve_url}


@app.post("/paypal/checkout/start/by-slug", response_model=PayPalCheckoutStartResponse)
async def paypal_checkout_start_by_slug(
    payload: PayPalCheckoutStartBySlug,
    user: DiscordUser = Depends(require_current_user),
    session: Session = Depends(get_session),
):
    org = session.exec(select(Organisation).where(Organisation.slug == payload.org_slug)).first()
    if org is None:
        raise HTTPException(status_code=404, detail="Organisation not found")

    product = session.exec(
        select(Product).where(Product.organisation_id == org.id, Product.slug == payload.product_slug)
    ).first()
    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")

    return await paypal_checkout_start(
        payload=PayPalCheckoutStart(organisation_id=org.id, product_id=product.id, guild_id=payload.guild_id),
        user=user,
        session=session,
    )


@app.post("/orgs/{org_id}/discord/role-mappings", response_model=DiscordRoleMappingRead)
def create_role_mapping(
    org_id: UUID,
    payload: DiscordRoleMappingCreate,
    _: OrganisationMember = Depends(require_org_member),
    session: Session = Depends(get_session),
):
    guild_id = _parse_snowflake(payload.guild_id, field="guild_id")
    role_id = _parse_snowflake(payload.role_id, field="role_id")

    conn = session.exec(
        select(DiscordGuildConnection).where(
            DiscordGuildConnection.organisation_id == org_id,
            DiscordGuildConnection.guild_id == guild_id,
        )
    ).first()
    if conn is None:
        raise HTTPException(status_code=400, detail="Guild is not connected for this organisation")

    product = session.exec(
        select(Product).where(Product.organisation_id == org_id, Product.id == payload.product_id)
    ).first()
    if product is None:
        raise HTTPException(status_code=400, detail="Product not found for this organisation")

    existing = session.exec(
        select(DiscordRoleMapping).where(
            DiscordRoleMapping.organisation_id == org_id,
            DiscordRoleMapping.guild_id == guild_id,
            DiscordRoleMapping.product_id == payload.product_id,
        )
    ).first()
    if existing is not None:
        existing.role_id = role_id
        session.add(existing)
        session.commit()
        session.refresh(existing)
        return existing

    mapping = DiscordRoleMapping(
        organisation_id=org_id,
        guild_id=guild_id,
        product_id=payload.product_id,
        role_id=role_id,
    )
    session.add(mapping)
    session.commit()
    session.refresh(mapping)
    return mapping


@app.get("/orgs/{org_id}/discord/role-mappings", response_model=list[DiscordRoleMappingRead])
def list_role_mappings(org_id: UUID, _: OrganisationMember = Depends(require_org_member), session: Session = Depends(get_session)):
    rows = session.exec(
        select(DiscordRoleMapping).where(DiscordRoleMapping.organisation_id == org_id).order_by(
            DiscordRoleMapping.created_at.desc()
        )
    )
    return list(rows)


@app.post("/orgs/{org_id}/discord/guilds", response_model=DiscordGuildConnectionRead)
async def connect_discord_guild(
    org_id: UUID,
    payload: DiscordGuildConnectionCreate,
    _: OrganisationMember = Depends(require_org_member),
    session: Session = Depends(get_session),
):
    guild_id = _parse_snowflake(payload.guild_id, field="guild_id")
    if not settings.discord_bot_token:
        raise HTTPException(status_code=400, detail="DISCORD_BOT_TOKEN is not set in the backend .env")

    client = DiscordClient(bot_token=settings.discord_bot_token, base_url=settings.discord_api_base_url)
    try:
        guild = await client.get_guild(guild_id)
    except DiscordApiError as e:
        raise HTTPException(
            status_code=400,
            detail=(
                "Could not validate guild with bot token. "
                "Make sure the bot is invited to the server and the guild_id is correct. "
                f"Discord error: {e}"
            ),
        ) from e

    existing = session.exec(
        select(DiscordGuildConnection).where(
            DiscordGuildConnection.organisation_id == org_id,
            DiscordGuildConnection.guild_id == guild_id,
        )
    ).first()

    if existing is not None:
        if not existing.guild_name:
            existing.guild_name = guild.get("name")
            existing.updated_at = _utc_now()
            session.add(existing)
            session.commit()
            session.refresh(existing)
        return existing

    conn = DiscordGuildConnection(organisation_id=org_id, guild_id=guild_id, guild_name=guild.get("name"))
    session.add(conn)
    session.commit()
    session.refresh(conn)
    return conn


@app.get("/orgs/{org_id}/discord/guilds", response_model=list[DiscordGuildConnectionRead])
def list_discord_guilds(org_id: UUID, _: OrganisationMember = Depends(require_org_member), session: Session = Depends(get_session)):
    conns = session.exec(
        select(DiscordGuildConnection).where(DiscordGuildConnection.organisation_id == org_id).order_by(
            DiscordGuildConnection.created_at.desc()
        )
    )
    return list(conns)


@app.get("/orgs/{org_id}/discord/guilds/{guild_id}/roles")
async def list_discord_roles_for_guild(
    org_id: UUID,
    guild_id: str,
    _: OrganisationMember = Depends(require_org_member),
    session: Session = Depends(get_session),
):
    guild_id_int = _parse_snowflake(guild_id, field="guild_id")

    conn = session.exec(
        select(DiscordGuildConnection).where(
            DiscordGuildConnection.organisation_id == org_id,
            DiscordGuildConnection.guild_id == guild_id_int,
        )
    ).first()
    if conn is None:
        raise HTTPException(status_code=404, detail="Guild not connected for this organisation")

    if not settings.discord_bot_token:
        raise HTTPException(status_code=400, detail="DISCORD_BOT_TOKEN is not set in the backend .env")

    client = DiscordClient(bot_token=settings.discord_bot_token, base_url=settings.discord_api_base_url)
    try:
        roles = await client.get_guild_roles(guild_id=guild_id_int)
    except DiscordApiError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e

    # Return a small stable subset + sort by position (highest first).
    roles_out = [
        {
            "id": r.get("id"),
            "name": r.get("name"),
            "position": r.get("position"),
            "managed": r.get("managed"),
        }
        for r in roles
    ]
    roles_out.sort(key=lambda r: int(r.get("position") or 0), reverse=True)
    return roles_out


@app.post("/orgs/{org_id}/jobs/discord/roles", response_model=DiscordRoleJobRead)
def enqueue_discord_role_job(
    org_id: UUID,
    payload: DiscordRoleJobEnqueue,
    _: OrganisationMember = Depends(require_org_member),
    session: Session = Depends(get_session),
):
    guild_id = _parse_snowflake(payload.guild_id, field="guild_id")
    user_id = _parse_snowflake(payload.user_id, field="user_id")
    role_id = _parse_snowflake(payload.role_id, field="role_id")
    if payload.action not in ("grant", "revoke"):
        raise HTTPException(status_code=400, detail="action must be 'grant' or 'revoke'")

    conn = session.exec(
        select(DiscordGuildConnection).where(
            DiscordGuildConnection.organisation_id == org_id,
            DiscordGuildConnection.guild_id == guild_id,
        )
    ).first()
    if conn is None:
        raise HTTPException(
            status_code=400,
            detail="Guild is not connected for this organisation. POST /orgs/{org_id}/discord/guilds first.",
        )

    job = DiscordRoleJob(
        organisation_id=org_id,
        guild_id=guild_id,
        user_id=user_id,
        role_id=role_id,
        action=payload.action,
    )
    session.add(job)
    session.commit()
    session.refresh(job)
    return job


@app.post("/orgs/{org_id}/entitlements", response_model=DiscordRoleJobRead)
def entitlement_action(
    org_id: UUID,
    payload: EntitlementAction,
    _: OrganisationMember = Depends(require_org_member),
    session: Session = Depends(get_session),
):
    guild_id = _parse_snowflake(payload.guild_id, field="guild_id")
    user_id = _parse_snowflake(payload.user_id, field="user_id")
    if payload.action not in ("grant", "revoke"):
        raise HTTPException(status_code=400, detail="action must be 'grant' or 'revoke'")

    mapping = session.exec(
        select(DiscordRoleMapping).where(
            DiscordRoleMapping.organisation_id == org_id,
            DiscordRoleMapping.guild_id == guild_id,
            DiscordRoleMapping.product_id == payload.product_id,
        )
    ).first()
    if mapping is None:
        raise HTTPException(status_code=400, detail="No role mapping found for (guild_id, product_id)")

    job = DiscordRoleJob(
        organisation_id=org_id,
        guild_id=guild_id,
        user_id=user_id,
        role_id=mapping.role_id,
        action=payload.action,
    )
    session.add(job)
    session.commit()
    session.refresh(job)
    return job


@app.get("/items/{item_id}")
def read_item(item_id: int, q: Optional[str] = None):
    return {"item_id": item_id, "q": q}
