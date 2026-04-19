"""FSM for the voice loop. Enforces valid transitions, emits events."""

from __future__ import annotations

import asyncio
from enum import Enum

from .event_bus import EventBus


class State(str, Enum):
    IDLE = "idle"
    LISTENING = "listening"
    THINKING = "thinking"
    SPEAKING = "speaking"


VALID_TRANSITIONS: dict[State, set[State]] = {
    State.IDLE: {State.LISTENING},
    State.LISTENING: {State.THINKING, State.IDLE},
    State.THINKING: {State.SPEAKING, State.IDLE},
    State.SPEAKING: {State.IDLE, State.LISTENING},
}


class InvalidTransition(RuntimeError):
    pass


class StateMachine:
    def __init__(self, bus: EventBus) -> None:
        self._state = State.IDLE
        self._bus = bus
        self._lock = asyncio.Lock()

    @property
    def state(self) -> State:
        return self._state

    async def transition(self, target: State) -> None:
        async with self._lock:
            if target not in VALID_TRANSITIONS[self._state]:
                raise InvalidTransition(f"{self._state} -> {target}")
            previous = self._state
            self._state = target
        await self._bus.publish("state_changed", previous=previous, current=target)
