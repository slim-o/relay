from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional
from uuid import UUID, uuid4

import sqlalchemy as sa
from pydantic import field_validator
from sqlmodel import Field, SQLModel


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Organisation(SQLModel, table=True):
    __tablename__ = "organisations"

    id: UUID = Field(default_factory=uuid4, primary_key=True, index=True)
    name: str = Field(min_length=1, max_length=200, index=True)
    slug: str = Field(max_length=80, index=True, unique=True)
    created_at: datetime = Field(default_factory=utc_now, nullable=False)
    updated_at: datetime = Field(default_factory=utc_now, nullable=False)


class OrganisationCreate(SQLModel):
    name: str


class OrganisationRead(SQLModel):
    id: UUID
    name: str
    slug: str
    created_at: datetime
    updated_at: datetime


class OrganisationUpdate(SQLModel):
    name: Optional[str] = None
    slug: Optional[str] = None


class OrganisationMember(SQLModel, table=True):
    __tablename__ = "organisation_members"

    id: UUID = Field(default_factory=uuid4, primary_key=True, index=True)
    organisation_id: UUID = Field(foreign_key="organisations.id", index=True)
    user_id: UUID = Field(foreign_key="discord_users.id", index=True)
    role: str = Field(default="member", max_length=50, index=True)  # owner|admin|member
    created_at: datetime = Field(default_factory=utc_now, nullable=False)


class OrganisationMemberRead(SQLModel):
    id: UUID
    organisation_id: UUID
    user_id: UUID
    role: str
    created_at: datetime


class DiscordGuildConnection(SQLModel, table=True):
    __tablename__ = "discord_guild_connections"

    id: UUID = Field(default_factory=uuid4, primary_key=True, index=True)
    organisation_id: UUID = Field(foreign_key="organisations.id", index=True)
    guild_id: int = Field(sa_column=sa.Column(sa.BigInteger(), nullable=False, index=True))
    guild_name: Optional[str] = Field(default=None, max_length=200)
    created_at: datetime = Field(default_factory=utc_now, nullable=False)
    updated_at: datetime = Field(default_factory=utc_now, nullable=False)


class DiscordGuildConnectionCreate(SQLModel):
    guild_id: str


class DiscordGuildConnectionRead(SQLModel):
    id: UUID
    organisation_id: UUID
    guild_id: str
    guild_name: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    @field_validator("guild_id", mode="before")
    @classmethod
    def _guild_id_to_str(cls, v):
        return str(v)


class DiscordRoleJob(SQLModel, table=True):
    __tablename__ = "discord_role_jobs"

    id: UUID = Field(default_factory=uuid4, primary_key=True, index=True)
    organisation_id: UUID = Field(foreign_key="organisations.id", index=True)
    guild_id: int = Field(sa_column=sa.Column(sa.BigInteger(), nullable=False, index=True))
    user_id: int = Field(sa_column=sa.Column(sa.BigInteger(), nullable=False, index=True))
    role_id: int = Field(sa_column=sa.Column(sa.BigInteger(), nullable=False, index=True))
    action: str = Field(nullable=False, index=True)  # "grant" | "revoke"

    status: str = Field(default="pending", index=True)  # pending|processing|succeeded|failed
    attempts: int = Field(default=0, nullable=False)
    last_error: Optional[str] = Field(default=None)
    run_after: datetime = Field(default_factory=utc_now, nullable=False, index=True)

    created_at: datetime = Field(default_factory=utc_now, nullable=False)
    updated_at: datetime = Field(default_factory=utc_now, nullable=False)


class DiscordRoleJobEnqueue(SQLModel):
    guild_id: str
    user_id: str
    role_id: str
    action: str  # "grant" | "revoke"


class DiscordRoleJobRead(SQLModel):
    id: UUID
    organisation_id: UUID
    guild_id: str
    user_id: str
    role_id: str
    action: str
    status: str
    attempts: int
    last_error: Optional[str]
    run_after: datetime
    created_at: datetime
    updated_at: datetime

    @field_validator("guild_id", "user_id", "role_id", mode="before")
    @classmethod
    def _snowflakes_to_str(cls, v):
        return str(v)


class Product(SQLModel, table=True):
    __tablename__ = "products"

    id: UUID = Field(default_factory=uuid4, primary_key=True, index=True)
    organisation_id: UUID = Field(foreign_key="organisations.id", index=True)
    name: str = Field(min_length=1, max_length=200, index=True)
    slug: str = Field(max_length=80, index=True)
    external_ref: Optional[str] = Field(default=None, max_length=200, index=True)
    published: bool = Field(default=True, index=True)
    cover_image_url: Optional[str] = Field(default=None, max_length=2000)
    description: Optional[str] = Field(default=None, max_length=10000)
    price_amount: Optional[float] = Field(default=None, sa_column=sa.Column(sa.Numeric(10, 2), nullable=True))
    price_currency: Optional[str] = Field(default=None, max_length=3)
    billing_interval_unit: Optional[str] = Field(default=None, max_length=20)  # MONTH|YEAR
    billing_interval_count: Optional[int] = Field(default=None)
    faqs: list[dict] = Field(default_factory=list, sa_column=sa.Column(sa.JSON(), nullable=False))
    created_at: datetime = Field(default_factory=utc_now, nullable=False)
    updated_at: datetime = Field(default_factory=utc_now, nullable=False)


class ProductCreate(SQLModel):
    name: str
    external_ref: Optional[str] = None
    slug: Optional[str] = None
    published: Optional[bool] = None
    cover_image_url: Optional[str] = None
    description: Optional[str] = None
    price_amount: Optional[float] = None
    price_currency: Optional[str] = None
    billing_interval_unit: Optional[str] = None
    billing_interval_count: Optional[int] = None
    faqs: Optional[list[dict]] = None


class ProductUpdate(SQLModel):
    name: Optional[str] = None
    slug: Optional[str] = None
    external_ref: Optional[str] = None
    published: Optional[bool] = None
    cover_image_url: Optional[str] = None
    description: Optional[str] = None
    price_amount: Optional[float] = None
    price_currency: Optional[str] = None
    billing_interval_unit: Optional[str] = None
    billing_interval_count: Optional[int] = None
    faqs: Optional[list[dict]] = None


class ProductRead(SQLModel):
    id: UUID
    organisation_id: UUID
    name: str
    slug: str
    external_ref: Optional[str]
    published: bool
    cover_image_url: Optional[str]
    description: Optional[str]
    price_amount: Optional[float]
    price_currency: Optional[str]
    billing_interval_unit: Optional[str]
    billing_interval_count: Optional[int]
    faqs: list[dict]
    created_at: datetime
    updated_at: datetime


class DiscordRoleMapping(SQLModel, table=True):
    __tablename__ = "discord_role_mappings"

    id: UUID = Field(default_factory=uuid4, primary_key=True, index=True)
    organisation_id: UUID = Field(foreign_key="organisations.id", index=True)
    guild_id: int = Field(sa_column=sa.Column(sa.BigInteger(), nullable=False, index=True))
    product_id: UUID = Field(foreign_key="products.id", index=True)
    role_id: int = Field(sa_column=sa.Column(sa.BigInteger(), nullable=False, index=True))
    created_at: datetime = Field(default_factory=utc_now, nullable=False)
    updated_at: datetime = Field(default_factory=utc_now, nullable=False)


class DiscordRoleMappingCreate(SQLModel):
    guild_id: str
    product_id: UUID
    role_id: str


class DiscordRoleMappingRead(SQLModel):
    id: UUID
    organisation_id: UUID
    guild_id: str
    product_id: UUID
    role_id: str
    created_at: datetime
    updated_at: datetime

    @field_validator("guild_id", "role_id", mode="before")
    @classmethod
    def _snowflakes_to_str(cls, v):
        return str(v)


class EntitlementAction(SQLModel):
    guild_id: str
    user_id: str
    product_id: UUID
    action: str  # "grant" | "revoke"


class DiscordUser(SQLModel, table=True):
    __tablename__ = "discord_users"

    id: UUID = Field(default_factory=uuid4, primary_key=True, index=True)
    discord_user_id: int = Field(sa_column=sa.Column(sa.BigInteger(), nullable=False, index=True, unique=True))
    username: str = Field(max_length=200)
    global_name: Optional[str] = Field(default=None, max_length=200)
    avatar: Optional[str] = Field(default=None, max_length=300)
    created_at: datetime = Field(default_factory=utc_now, nullable=False)
    updated_at: datetime = Field(default_factory=utc_now, nullable=False)


class DiscordOAuthToken(SQLModel, table=True):
    __tablename__ = "discord_oauth_tokens"

    id: UUID = Field(default_factory=uuid4, primary_key=True, index=True)
    user_id: UUID = Field(foreign_key="discord_users.id", index=True)
    access_token: str = Field(max_length=5000)
    refresh_token: Optional[str] = Field(default=None, max_length=5000)
    expires_at: datetime = Field(nullable=False)
    scope: Optional[str] = Field(default=None, max_length=500)
    token_type: Optional[str] = Field(default=None, max_length=50)
    created_at: datetime = Field(default_factory=utc_now, nullable=False)
    updated_at: datetime = Field(default_factory=utc_now, nullable=False)


class DiscordUserRead(SQLModel):
    id: UUID
    discord_user_id: int
    username: str
    global_name: Optional[str]
    avatar: Optional[str]


class DiscordGuildRead(SQLModel):
    id: str
    name: str
    icon: Optional[str] = None
    owner: Optional[bool] = None
    permissions: Optional[str] = None


class PayPalConfig(SQLModel, table=True):
    __tablename__ = "paypal_configs"

    id: UUID = Field(default_factory=uuid4, primary_key=True, index=True)
    organisation_id: UUID = Field(foreign_key="organisations.id", index=True, unique=True)
    environment: str = Field(default="sandbox", max_length=20)  # sandbox|live
    client_id: str = Field(max_length=300)
    client_secret: str = Field(max_length=300)
    webhook_id: Optional[str] = Field(default=None, max_length=200)
    created_at: datetime = Field(default_factory=utc_now, nullable=False)
    updated_at: datetime = Field(default_factory=utc_now, nullable=False)


class PayPalConfigUpsert(SQLModel):
    environment: str = "sandbox"
    client_id: Optional[str] = None
    client_secret: Optional[str] = None
    webhook_id: Optional[str] = None


class PayPalConfigRead(SQLModel):
    id: UUID
    organisation_id: UUID
    environment: str
    client_id: str
    webhook_id: Optional[str]
    created_at: datetime
    updated_at: datetime


class PayPalWebhookEvent(SQLModel, table=True):
    __tablename__ = "paypal_webhook_events"

    id: UUID = Field(default_factory=uuid4, primary_key=True, index=True)
    organisation_id: UUID = Field(foreign_key="organisations.id", index=True)
    paypal_event_id: Optional[str] = Field(default=None, max_length=120, index=True)
    event_type: str = Field(max_length=200, index=True)
    resource_type: Optional[str] = Field(default=None, max_length=120)
    summary: Optional[str] = Field(default=None, max_length=500)

    verified: bool = Field(default=False, index=True)
    verification_status: Optional[str] = Field(default=None, max_length=50)

    payload: dict = Field(sa_column=sa.Column(sa.JSON(), nullable=False))
    created_at: datetime = Field(default_factory=utc_now, nullable=False)


class PayPalWebhookEventRead(SQLModel):
    id: UUID
    organisation_id: UUID
    paypal_event_id: Optional[str]
    event_type: str
    verified: bool
    verification_status: Optional[str]
    created_at: datetime


class PayPalCheckoutSession(SQLModel, table=True):
    __tablename__ = "paypal_checkout_sessions"

    id: UUID = Field(default_factory=uuid4, primary_key=True, index=True)  # stored as PayPal custom_id
    organisation_id: UUID = Field(foreign_key="organisations.id", index=True)
    discord_user_id: int = Field(sa_column=sa.Column(sa.BigInteger(), nullable=False, index=True))
    guild_id: int = Field(sa_column=sa.Column(sa.BigInteger(), nullable=False, index=True))
    product_id: UUID = Field(foreign_key="products.id", index=True)

    paypal_plan_id: str = Field(max_length=200, index=True)
    paypal_subscription_id: Optional[str] = Field(default=None, max_length=120, index=True)
    status: str = Field(default="created", max_length=50, index=True)  # created|approved|active|cancelled|error
    created_at: datetime = Field(default_factory=utc_now, nullable=False)
    updated_at: datetime = Field(default_factory=utc_now, nullable=False)


class PayPalCheckoutStart(SQLModel):
    organisation_id: UUID
    product_id: UUID
    guild_id: str


class PayPalCheckoutStartBySlug(SQLModel):
    org_slug: str
    product_slug: str
    guild_id: str


class PayPalCheckoutStartResponse(SQLModel):
    session_id: UUID
    paypal_subscription_id: str
    approve_url: str


class PayPalCheckoutSessionRead(SQLModel):
    id: UUID
    organisation_id: UUID
    discord_user_id: str
    guild_id: str
    product_id: UUID
    paypal_plan_id: str
    paypal_subscription_id: Optional[str]
    status: str
    created_at: datetime
    updated_at: datetime

    @field_validator("discord_user_id", "guild_id", mode="before")
    @classmethod
    def _snowflakes_to_str(cls, v):
        return str(v)


class PublicOrganisationRead(SQLModel):
    id: UUID
    name: str
    slug: str


class PublicProductRead(SQLModel):
    id: UUID
    name: str
    slug: str


class PublicProductDetailRead(SQLModel):
    id: UUID
    name: str
    slug: str
    cover_image_url: Optional[str] = None
    description: Optional[str] = None
    price_amount: Optional[float] = None
    price_currency: Optional[str] = None
    billing_interval_unit: Optional[str] = None
    billing_interval_count: Optional[int] = None
    faqs: list[dict] = Field(default_factory=list)


class PublicGuildRead(SQLModel):
    guild_id: str
    guild_name: Optional[str] = None

    @field_validator("guild_id", mode="before")
    @classmethod
    def _guild_id_to_str(cls, v):
        return str(v)


class MySubscriptionRead(SQLModel):
    session_id: UUID
    organisation_id: UUID
    organisation_name: str
    product_id: UUID
    product_name: str
    guild_id: str
    guild_name: Optional[str] = None
    status: str
    paypal_subscription_id: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    @field_validator("guild_id", mode="before")
    @classmethod
    def _guild_id_to_str(cls, v):
        return str(v)
