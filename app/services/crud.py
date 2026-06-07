from typing import Any, Generic, TypeVar

from fastapi import HTTPException, status
from pydantic import BaseModel
from sqlalchemy import Select, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.base import Base
from app.models import Account, AccountProfile
from app.schemas import AccountProfileCreate, AccountProfileUpdate

ModelT = TypeVar("ModelT", bound=Base)
CreateT = TypeVar("CreateT", bound=BaseModel)
UpdateT = TypeVar("UpdateT", bound=BaseModel)


class CrudService(Generic[ModelT, CreateT, UpdateT]):
    def __init__(self, model: type[ModelT]) -> None:
        self.model = model

    async def list(self, session: AsyncSession, limit: int = 100, offset: int = 0) -> list[ModelT]:
        statement: Select[tuple[ModelT]] = select(self.model).offset(offset).limit(limit)
        result = await session.scalars(statement)
        return list(result.all())

    async def get(self, session: AsyncSession, entity_id: Any) -> ModelT:
        entity = await session.get(self.model, entity_id)
        if entity is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resource not found")
        return entity

    async def create(self, session: AsyncSession, payload: CreateT) -> ModelT:
        entity = self.model(**payload.model_dump())
        session.add(entity)
        await self._commit(session)
        await session.refresh(entity)
        return entity

    async def update(self, session: AsyncSession, entity_id: Any, payload: UpdateT) -> ModelT:
        entity = await self.get(session, entity_id)
        for field, value in payload.model_dump(exclude_unset=True).items():
            setattr(entity, field, value)
        await self._commit(session)
        await session.refresh(entity)
        return entity

    async def delete(self, session: AsyncSession, entity_id: Any) -> None:
        entity = await self.get(session, entity_id)
        await session.delete(entity)
        await self._commit(session)

    @staticmethod
    async def _commit(session: AsyncSession) -> None:
        try:
            await session.commit()
        except IntegrityError as exc:
            await session.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Database constraint violated. Check unique fields and related IDs.",
            ) from exc


class AccountProfileService(CrudService[AccountProfile, AccountProfileCreate, AccountProfileUpdate]):
    async def create(self, session: AsyncSession, payload: AccountProfileCreate) -> AccountProfile:
        await self._ensure_account_exists(session, payload.account_id)
        return await super().create(session, payload)

    async def update(
        self, session: AsyncSession, entity_id: Any, payload: AccountProfileUpdate
    ) -> AccountProfile:
        if payload.account_id is not None:
            await self._ensure_account_exists(session, payload.account_id)
        return await super().update(session, entity_id, payload)

    @staticmethod
    async def _ensure_account_exists(session: AsyncSession, account_id: int) -> None:
        if await session.get(Account, account_id) is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=f"Account profile requires an existing account_id. Account {account_id} was not found.",
            )
