import uuid
from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class ApiModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class AccountBase(ApiModel):
    sf_account_id: str | None = Field(None, max_length=18)
    name: str
    industry: str
    annual_revenue: Decimal = Decimal("0.00")
    employee_count: int = 0
    billing_country: str
    lifecycle_stage: str = "prospect"
    is_active: bool = True
    last_synced_at: datetime | None = None


class AccountCreate(AccountBase):
    pass


class AccountUpdate(ApiModel):
    sf_account_id: str | None = None
    name: str | None = None
    industry: str | None = None
    annual_revenue: Decimal | None = None
    employee_count: int | None = None
    billing_country: str | None = None
    lifecycle_stage: str | None = None
    is_active: bool | None = None
    last_synced_at: datetime | None = None


class AccountRead(AccountBase):
    id: int
    created_at: datetime
    updated_at: datetime


class AccountProfileBase(ApiModel):
    account_id: int
    legal_name: str
    tax_id: str
    website: str
    phone: str
    timezone: str = "UTC"
    preferred_currency: str = Field("USD", min_length=3, max_length=3)
    data_residency_region: str = "US"
    sync_status: str = "pending"


class AccountProfileCreate(AccountProfileBase):
    pass


class AccountProfileUpdate(ApiModel):
    account_id: int | None = None
    legal_name: str | None = None
    tax_id: str | None = None
    website: str | None = None
    phone: str | None = None
    timezone: str | None = None
    preferred_currency: str | None = Field(None, min_length=3, max_length=3)
    data_residency_region: str | None = None
    sync_status: str | None = None


class AccountProfileRead(AccountProfileBase):
    id: uuid.UUID
    created_at: datetime
    updated_at: datetime


class ContactBase(ApiModel):
    account_id: int
    sf_contact_id: str | None = Field(None, max_length=18)
    first_name: str
    last_name: str
    email: EmailStr
    title: str
    phone: str
    lead_source: str = "web"
    is_primary: bool = False
    is_active: bool = True


class ContactCreate(ContactBase):
    pass


class ContactUpdate(ApiModel):
    account_id: int | None = None
    sf_contact_id: str | None = None
    first_name: str | None = None
    last_name: str | None = None
    email: EmailStr | None = None
    title: str | None = None
    phone: str | None = None
    lead_source: str | None = None
    is_primary: bool | None = None
    is_active: bool | None = None


class ContactRead(ContactBase):
    id: uuid.UUID
    created_at: datetime
    updated_at: datetime


class ProductBase(ApiModel):
    sf_product_id: str | None = Field(None, max_length=18)
    sku: str
    name: str
    family: str
    description: str = ""
    unit_price: Decimal
    currency: str = Field("USD", min_length=3, max_length=3)
    inventory_count: int = 0
    is_active: bool = True


class ProductCreate(ProductBase):
    pass


class ProductUpdate(ApiModel):
    sf_product_id: str | None = None
    sku: str | None = None
    name: str | None = None
    family: str | None = None
    description: str | None = None
    unit_price: Decimal | None = None
    currency: str | None = Field(None, min_length=3, max_length=3)
    inventory_count: int | None = None
    is_active: bool | None = None


class ProductRead(ProductBase):
    id: uuid.UUID
    created_at: datetime
    updated_at: datetime


class OpportunityBase(ApiModel):
    account_id: int
    sf_opportunity_id: str | None = Field(None, max_length=18)
    name: str
    stage: str = "Prospecting"
    amount: Decimal = Decimal("0.00")
    currency: str = Field("USD", min_length=3, max_length=3)
    probability: int = Field(10, ge=0, le=100)
    close_date: date
    forecast_category: str = "Pipeline"
    is_won: bool = False


class OpportunityCreate(OpportunityBase):
    pass


class OpportunityUpdate(ApiModel):
    account_id: int | None = None
    sf_opportunity_id: str | None = None
    name: str | None = None
    stage: str | None = None
    amount: Decimal | None = None
    currency: str | None = Field(None, min_length=3, max_length=3)
    probability: int | None = Field(None, ge=0, le=100)
    close_date: date | None = None
    forecast_category: str | None = None
    is_won: bool | None = None


class OpportunityRead(OpportunityBase):
    id: int
    created_at: datetime
    updated_at: datetime


class OpportunityProductBase(ApiModel):
    opportunity_id: int
    product_id: uuid.UUID
    sf_line_item_id: str | None = Field(None, max_length=18)
    quantity: int = Field(1, ge=1)
    unit_price: Decimal
    discount_percent: Decimal = Field(Decimal("0.00"), ge=0, le=100)
    service_start: date
    service_end: date
    line_status: str = "draft"


class OpportunityProductCreate(OpportunityProductBase):
    pass


class OpportunityProductUpdate(ApiModel):
    opportunity_id: int | None = None
    product_id: uuid.UUID | None = None
    sf_line_item_id: str | None = None
    quantity: int | None = Field(None, ge=1)
    unit_price: Decimal | None = None
    discount_percent: Decimal | None = Field(None, ge=0, le=100)
    service_start: date | None = None
    service_end: date | None = None
    line_status: str | None = None


class OpportunityProductRead(OpportunityProductBase):
    id: int
    created_at: datetime
    updated_at: datetime

