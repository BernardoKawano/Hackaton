"""Consumer de eventos para o servico Reports."""
from __future__ import annotations

import json
from typing import Awaitable, Callable

import aio_pika
import structlog

from app.config import get_settings

log = structlog.get_logger(__name__)


class RabbitMQConsumer:
    def __init__(self, queue_name: str) -> None:
        self._settings = get_settings()
        self._queue_name = queue_name
        self._connection: aio_pika.abc.AbstractRobustConnection | None = None

    async def consume(self, handler: Callable[[dict], Awaitable[None]]) -> None:
        self._connection = await aio_pika.connect_robust(self._settings.amqp_url)
        channel = await self._connection.channel()
        await channel.set_qos(prefetch_count=4)
        queue = await channel.get_queue(self._queue_name)
        log.info("consumer.started", queue=self._queue_name)

        async with queue.iterator() as it:
            async for message in it:
                try:
                    payload = json.loads(message.body.decode("utf-8"))
                    await handler(payload)
                    await message.ack()
                except Exception as exc:
                    log.exception("consumer.handler_error", error=str(exc))
                    await message.nack(requeue=False)

    async def close(self) -> None:
        if self._connection and not self._connection.is_closed:
            await self._connection.close()
