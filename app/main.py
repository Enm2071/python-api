from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.openapi.utils import get_openapi

from app import models  # noqa: F401
from app.api.routes import api_router
from app.core.config import get_settings
from app.core.security import AuthMiddleware, SecurityShieldMiddleware
from app.db.base import Base
from app.db.session import engine


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncGenerator[None, None]:
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    yield


settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "CRUD demo API with SQLAlchemy 2 async models, UUIDv7 IDs, persisted Docker "
        "PostgreSQL storage, and Salesforce-ready external ID fields."
    ),
    lifespan=lifespan,
)
app.add_middleware(AuthMiddleware, settings=settings)
app.add_middleware(SecurityShieldMiddleware, settings=settings)
app.include_router(api_router)


def custom_openapi() -> dict:
    if app.openapi_schema:
        return app.openapi_schema

    schema = get_openapi(
        title=app.title,
        version=app.version,
        description=app.description,
        routes=app.routes,
    )
    schema.setdefault("components", {}).setdefault("securitySchemes", {})["BearerAuth"] = {
        "type": "http",
        "scheme": "bearer",
        "description": (
            "Demo tokens: demo-admin-token for full CRUD, demo-sales-token for create/read/update, "
            "and demo-read-token for read-only access."
        ),
    }

    for path, methods in schema.get("paths", {}).items():
        if path in {"/health", "/schema/relationships"}:
            continue
        for operation in methods.values():
            operation.setdefault("security", [{"BearerAuth": []}])

    app.openapi_schema = schema
    return app.openapi_schema


app.openapi = custom_openapi
