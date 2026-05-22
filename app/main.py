import asyncio
from contextlib import asynccontextmanager

from dishka.integrations.fastapi import setup_dishka
from fastapi import FastAPI

from app.api.errors import register_exception_handlers
from app.api.routers import admin, products, reservations
from app.background.expire_worker import expire_sync_loop
from app.di.container import create_container


@asynccontextmanager
async def lifespan(app: FastAPI):
    worker = asyncio.create_task(expire_sync_loop(app.state.dishka_container))
    yield
    worker.cancel()
    try:
        await worker
    except asyncio.CancelledError:
        pass
    await app.state.dishka_container.close()


def create_app() -> FastAPI:
    app = FastAPI(title="Flash-Sale Reservations", version="0.1.0", lifespan=lifespan)
    register_exception_handlers(app)

    app.include_router(products.router)
    app.include_router(reservations.router)
    app.include_router(admin.router)

    container = create_container()
    setup_dishka(container, app)
    return app


app = create_app()
