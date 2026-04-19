"""Async pub/sub event bus. Single in-process instance wires all layers."""

from __future__ import annotations

import asyncio
from collections import defaultdict
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import Any

EventHandler = Callable[["Event"], Awaitable[None]]


@dataclass
class Event:
    name: str
    payload: dict[str, Any] = field(default_factory=dict)


class EventBus:
    def __init__(self) -> None:
        self._subs: dict[str, list[EventHandler]] = defaultdict(list)
        self._lock = asyncio.Lock()

    def subscribe(self, name: str, handler: EventHandler) -> None:
        self._subs[name].append(handler)

    def unsubscribe(self, name: str, handler: EventHandler) -> None:
        if handler in self._subs.get(name, []):
            self._subs[name].remove(handler)

    async def publish(self, name: str, **payload: Any) -> None:
        evt = Event(name=name, payload=payload)
        handlers = list(self._subs.get(name, []))
        if not handlers:
            return
        await asyncio.gather(*(h(evt) for h in handlers), return_exceptions=False)

    def clear(self) -> None:
        self._subs.clear()
