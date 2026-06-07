from typing import Any

from fastapi import APIRouter, Depends, Query, Response, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_session
from app.services.crud import CrudService


def build_crud_router(
    *,
    prefix: str,
    tags: list[str],
    id_type: type,
    service: CrudService[Any, Any, Any],
    create_schema: type[BaseModel],
    update_schema: type[BaseModel],
    read_schema: type[BaseModel],
) -> APIRouter:
    router = APIRouter(prefix=prefix, tags=tags)

    @router.post("", response_model=read_schema, status_code=status.HTTP_201_CREATED)
    async def create(payload: create_schema, session: AsyncSession = Depends(get_session)):  # type: ignore[valid-type]
        return await service.create(session, payload)

    @router.get("", response_model=list[read_schema])  # type: ignore[valid-type]
    async def list_items(
        limit: int = Query(100, ge=1, le=500),
        offset: int = Query(0, ge=0),
        session: AsyncSession = Depends(get_session),
    ):
        return await service.list(session, limit=limit, offset=offset)

    @router.get("/{entity_id}", response_model=read_schema)
    async def get(entity_id: id_type, session: AsyncSession = Depends(get_session)):  # type: ignore[valid-type]
        return await service.get(session, entity_id)

    @router.patch("/{entity_id}", response_model=read_schema)
    async def update(
        entity_id: id_type,  # type: ignore[valid-type]
        payload: update_schema,  # type: ignore[valid-type]
        session: AsyncSession = Depends(get_session),
    ):
        return await service.update(session, entity_id, payload)

    @router.delete("/{entity_id}", status_code=status.HTTP_204_NO_CONTENT)
    async def delete(entity_id: id_type, session: AsyncSession = Depends(get_session)):  # type: ignore[valid-type]
        await service.delete(session, entity_id)
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    return router

