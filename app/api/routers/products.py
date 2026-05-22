from dishka.integrations.fastapi import FromDishka, inject
from fastapi import APIRouter, status

from app.api.schemas import ProductCreate, ProductResponse
from app.services.product import ProductService

router = APIRouter(prefix="/products", tags=["products"])


@router.post("", response_model=ProductResponse, status_code=status.HTTP_201_CREATED)
@inject
async def create_product(
    body: ProductCreate,
    service: FromDishka[ProductService],
) -> ProductResponse:
    product = await service.create_product(body.name, body.stock)
    return ProductResponse.model_validate(product)


@router.get("", response_model=list[ProductResponse])
@inject
async def list_products(service: FromDishka[ProductService]) -> list[ProductResponse]:
    products = await service.list_products()
    return [ProductResponse.model_validate(p) for p in products]
