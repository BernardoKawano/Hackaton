"""Publisher/Consumer RabbitMQ via aio-pika."""
from __future__ import annotations

import asyncio
import json
from typing import Awaitable, Callable, Optional

import aio_pika
import structlog
from aio_pika.abc import AbstractRobustConnection

from app.config import get_settings

log = structlog.get_logger(__name__)


class RabbitMQPublisher:
    def __init__(self, connection: Optional[AbstractRobustConnection] = None) -> None:
        self._settings = get_settings()
        self._connection = connection
        self._channel: aio_pika.abc.AbstractChannel | None = None
        self._exchange: aio_pika.abc.AbstractExchange | None = None
        self._lock = asyncio.Lock()

    async def _connect(self) -> None:
        if self._exchange is not None:
            return
        async with self._lock:
            if self._exchange is not None:
                return
            if self._connection is None:
                self._connection = await aio_pika.connect_robust(self._settings.amqp_url)
            self._channel = await self._connection.channel(publisher_confirms=True)
            self._exchange = await self._channel.declare_exchange(
                self._settings.rabbitmq_exchange,
                aio_pika.ExchangeType.TOPIC,
                durable=True,
            )

    async def publish(self, routing_key: str, payload: dict) -> None:
        await self._connect()
        assert self._exchange is not None
        body = json.dumps(payload, default=str).encode("utf-8")
        await self._exchange.publish(
            aio_pika.Message(
                body=body,
                content_type="application/json",
                delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
            ),
            routing_key=routing_key,
        )
        log.info("event.published", routing_key=routing_key, size=len(body))

    async def close(self) -> None:
        if self._connection is not None and not self._connection.is_closed:
            await self._connection.close()


class RabbitMQConsumer:
    """Consumer simples com handler async. Em caso de erro, re-enfileira via DLQ."""

    def __init__(self, queue_name: str) -> None:
        self._settings = get_settings()
        self._queue_name = queue_name
        self._connection: AbstractRobustConnection | None = None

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
                    log.exception("consumer.handler_error", queue=self._queue_name, error=str(exc))
                    await message.nack(requeue=False)

    async def close(self) -> None:
        if self._connection is not None and not self._connection.is_closed:
            await self._connection.close()
