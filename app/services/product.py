import uuid

from app.domain.exceptions import ValidationError
from app.repositories.product import ProductRepository


class ProductService:
    def __init__(self, repo: ProductRepository) -> None:
        self._repo = repo

    async def create_product(self, name: str, stock: int):
        if stock < 0:
            raise ValidationError("Stock cannot be negative")
        return await self._repo.create(name=name, stock=stock)

    async def list_products(self):
        return await self._repo.list_all()

    async def get_product(self, product_id: uuid.UUID):
        return await self._repo.get_by_id(product_id)
