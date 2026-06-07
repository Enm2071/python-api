import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, Numeric, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin
from app.db.ids import new_uuid7
from app.db.types import GUID


class Account(TimestampMixin, Base):
    __tablename__ = "accounts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    sf_account_id: Mapped[str | None] = mapped_column(String(18), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(180), index=True)
    industry: Mapped[str] = mapped_column(String(80))
    annual_revenue: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=0)
    employee_count: Mapped[int] = mapped_column(Integer, default=0)
    billing_country: Mapped[str] = mapped_column(String(80))
    lifecycle_stage: Mapped[str] = mapped_column(String(40), default="prospect")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    last_synced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    profile: Mapped["AccountProfile | None"] = relationship(
        back_populates="account", cascade="all, delete-orphan", uselist=False
    )
    contacts: Mapped[list["Contact"]] = relationship(back_populates="account", cascade="all, delete-orphan")
    opportunities: Mapped[list["Opportunity"]] = relationship(
        back_populates="account", cascade="all, delete-orphan"
    )


class AccountProfile(TimestampMixin, Base):
    __tablename__ = "account_profiles"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=new_uuid7)
    account_id: Mapped[int] = mapped_column(ForeignKey("accounts.id", ondelete="CASCADE"), unique=True)
    legal_name: Mapped[str] = mapped_column(String(220))
    tax_id: Mapped[str] = mapped_column(String(60), unique=True)
    website: Mapped[str] = mapped_column(String(240))
    phone: Mapped[str] = mapped_column(String(40))
    timezone: Mapped[str] = mapped_column(String(80), default="UTC")
    preferred_currency: Mapped[str] = mapped_column(String(3), default="USD")
    data_residency_region: Mapped[str] = mapped_column(String(80), default="US")
    sync_status: Mapped[str] = mapped_column(String(40), default="pending")

    account: Mapped[Account] = relationship(back_populates="profile")


class Contact(TimestampMixin, Base):
    __tablename__ = "contacts"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=new_uuid7)
    account_id: Mapped[int] = mapped_column(ForeignKey("accounts.id", ondelete="CASCADE"), index=True)
    sf_contact_id: Mapped[str | None] = mapped_column(String(18), unique=True, index=True)
    first_name: Mapped[str] = mapped_column(String(80))
    last_name: Mapped[str] = mapped_column(String(80), index=True)
    email: Mapped[str] = mapped_column(String(240), unique=True, index=True)
    title: Mapped[str] = mapped_column(String(120))
    phone: Mapped[str] = mapped_column(String(40))
    lead_source: Mapped[str] = mapped_column(String(80), default="web")
    is_primary: Mapped[bool] = mapped_column(Boolean, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    account: Mapped[Account] = relationship(back_populates="contacts")


class Product(TimestampMixin, Base):
    __tablename__ = "products"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=new_uuid7)
    sf_product_id: Mapped[str | None] = mapped_column(String(18), unique=True, index=True)
    sku: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(180), index=True)
    family: Mapped[str] = mapped_column(String(80))
    description: Mapped[str] = mapped_column(Text, default="")
    unit_price: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    currency: Mapped[str] = mapped_column(String(3), default="USD")
    inventory_count: Mapped[int] = mapped_column(Integer, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    opportunity_links: Mapped[list["OpportunityProduct"]] = relationship(
        back_populates="product", cascade="all, delete-orphan"
    )


class Opportunity(TimestampMixin, Base):
    __tablename__ = "opportunities"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("accounts.id", ondelete="CASCADE"), index=True)
    sf_opportunity_id: Mapped[str | None] = mapped_column(String(18), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(180), index=True)
    stage: Mapped[str] = mapped_column(String(60), default="Prospecting")
    amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=0)
    currency: Mapped[str] = mapped_column(String(3), default="USD")
    probability: Mapped[int] = mapped_column(Integer, default=10)
    close_date: Mapped[date] = mapped_column(Date)
    forecast_category: Mapped[str] = mapped_column(String(80), default="Pipeline")
    is_won: Mapped[bool] = mapped_column(Boolean, default=False)

    account: Mapped[Account] = relationship(back_populates="opportunities")
    product_links: Mapped[list["OpportunityProduct"]] = relationship(
        back_populates="opportunity", cascade="all, delete-orphan"
    )


class OpportunityProduct(TimestampMixin, Base):
    __tablename__ = "opportunity_products"
    __table_args__ = (UniqueConstraint("opportunity_id", "product_id", name="uq_opportunity_product_pair"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    opportunity_id: Mapped[int] = mapped_column(ForeignKey("opportunities.id", ondelete="CASCADE"))
    product_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("products.id", ondelete="CASCADE"))
    sf_line_item_id: Mapped[str | None] = mapped_column(String(18), unique=True, index=True)
    quantity: Mapped[int] = mapped_column(Integer, default=1)
    unit_price: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    discount_percent: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=0)
    service_start: Mapped[date] = mapped_column(Date)
    service_end: Mapped[date] = mapped_column(Date)
    line_status: Mapped[str] = mapped_column(String(40), default="draft")

    opportunity: Mapped[Opportunity] = relationship(back_populates="product_links")
    product: Mapped[Product] = relationship(back_populates="opportunity_links")

