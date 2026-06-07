import uuid

from fastapi import APIRouter

from app.api.crud_router import build_crud_router
from app.models import Account, AccountProfile, Contact, Opportunity, OpportunityProduct, Product
from app.schemas import (
    AccountCreate,
    AccountProfileCreate,
    AccountProfileRead,
    AccountProfileUpdate,
    AccountRead,
    AccountUpdate,
    ContactCreate,
    ContactRead,
    ContactUpdate,
    OpportunityCreate,
    OpportunityProductCreate,
    OpportunityProductRead,
    OpportunityProductUpdate,
    OpportunityRead,
    OpportunityUpdate,
    ProductCreate,
    ProductRead,
    ProductUpdate,
)
from app.services.crud import AccountProfileService, CrudService

api_router = APIRouter()


@api_router.get("/health", tags=["system"])
async def health() -> dict[str, str]:
    return {"status": "ok"}


@api_router.get("/schema/relationships", tags=["database-design"])
async def relationship_map() -> dict[str, object]:
    return {
        "one_to_one": {
            "tables": ["accounts", "account_profiles"],
            "rule": "account_profiles.account_id is unique, so each account has at most one profile.",
        },
        "one_to_many": {
            "tables": ["accounts", "contacts"],
            "rule": "contacts.account_id allows many contacts for the same account.",
        },
        "many_to_many": {
            "tables": ["opportunities", "products", "opportunity_products"],
            "rule": "opportunity_products connects opportunities and products and stores line-item data.",
        },
        "id_strategy": {
            "integers": ["accounts", "opportunities", "opportunity_products"],
            "uuid7": ["account_profiles", "contacts", "products"],
        },
        "salesforce_sync_fields": [
            "sf_account_id",
            "sf_contact_id",
            "sf_product_id",
            "sf_opportunity_id",
            "sf_line_item_id",
            "last_synced_at",
            "sync_status",
        ],
    }


api_router.include_router(
    build_crud_router(
        prefix="/accounts",
        tags=["accounts"],
        id_type=int,
        service=CrudService(Account),
        create_schema=AccountCreate,
        update_schema=AccountUpdate,
        read_schema=AccountRead,
    )
)
api_router.include_router(
    build_crud_router(
        prefix="/account-profiles",
        tags=["account-profiles"],
        id_type=uuid.UUID,
        service=AccountProfileService(AccountProfile),
        create_schema=AccountProfileCreate,
        update_schema=AccountProfileUpdate,
        read_schema=AccountProfileRead,
    )
)
api_router.include_router(
    build_crud_router(
        prefix="/contacts",
        tags=["contacts"],
        id_type=uuid.UUID,
        service=CrudService(Contact),
        create_schema=ContactCreate,
        update_schema=ContactUpdate,
        read_schema=ContactRead,
    )
)
api_router.include_router(
    build_crud_router(
        prefix="/products",
        tags=["products"],
        id_type=uuid.UUID,
        service=CrudService(Product),
        create_schema=ProductCreate,
        update_schema=ProductUpdate,
        read_schema=ProductRead,
    )
)
api_router.include_router(
    build_crud_router(
        prefix="/opportunities",
        tags=["opportunities"],
        id_type=int,
        service=CrudService(Opportunity),
        create_schema=OpportunityCreate,
        update_schema=OpportunityUpdate,
        read_schema=OpportunityRead,
    )
)
api_router.include_router(
    build_crud_router(
        prefix="/opportunity-products",
        tags=["opportunity-products"],
        id_type=int,
        service=CrudService(OpportunityProduct),
        create_schema=OpportunityProductCreate,
        update_schema=OpportunityProductUpdate,
        read_schema=OpportunityProductRead,
    )
)
