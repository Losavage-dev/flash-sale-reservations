import uuid

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Product
from app.domain.exceptions import NotFoundError


class ProductRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(self, name: str, stock: int) -> Product:
        product = Product(name=name, stock=stock)
        self._session.add(product)
        await self._session.flush()
        await self._session.refresh(product)
        return product

    async def list_all(self) -> list[Product]:
        result = await self._session.execute(select(Product).order_by(Product.created_at))
        return list(result.scalars().all())

    async def get_by_id(self, product_id: uuid.UUID) -> Product:
        product = await self._session.get(Product, product_id)
        if product is None:
            raise NotFoundError("Product not found")
        return product

    async def decrement_stock(self, product_id: uuid.UUID) -> bool:
        result = await self._session.execute(
            update(Product)
            .where(Product.id == product_id, Product.stock > 0)
            .values(stock=Product.stock - 1)
            .returning(Product.id)
        )
        return result.scalar_one_or_none() is not None

    async def increment_stock(self, product_id: uuid.UUID) -> None:
        await self._session.execute(
            update(Product).where(Product.id == product_id).values(stock=Product.stock + 1)
        )
