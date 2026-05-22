import asyncio
import logging

from dishka import AsyncContainer

from app.config import settings
from app.services.reservation import ReservationService

logger = logging.getLogger(__name__)


async def expire_sync_loop(container: AsyncContainer) -> None:
    interval = settings.expire_sync_interval_seconds
    while True:
        await asyncio.sleep(interval)
        try:
            async with container() as request_container:
                service = await request_container.get(ReservationService)
                count = await service.sync_expired()
                if count:
                    logger.info("Expired reservations: %s", count)
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("expire sync failed")
