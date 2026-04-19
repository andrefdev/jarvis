import pytest

from jarvis.core.event_bus import EventBus
from jarvis.core.state_machine import InvalidTransition, State, StateMachine


@pytest.mark.asyncio
async def test_idle_to_listening_then_thinking_then_speaking_then_idle():
    fsm = StateMachine(EventBus())
    assert fsm.state == State.IDLE
    await fsm.transition(State.LISTENING)
    assert fsm.state == State.LISTENING
    await fsm.transition(State.THINKING)
    await fsm.transition(State.SPEAKING)
    await fsm.transition(State.IDLE)
    assert fsm.state == State.IDLE


@pytest.mark.asyncio
async def test_invalid_transition_raises():
    fsm = StateMachine(EventBus())
    with pytest.raises(InvalidTransition):
        await fsm.transition(State.SPEAKING)


@pytest.mark.asyncio
async def test_state_changed_event_emitted():
    bus = EventBus()
    fsm = StateMachine(bus)
    seen: list[tuple] = []

    async def listener(evt):
        seen.append((evt.payload["previous"], evt.payload["current"]))

    bus.subscribe("state_changed", listener)
    await fsm.transition(State.LISTENING)
    await fsm.transition(State.IDLE)
    assert seen == [(State.IDLE, State.LISTENING), (State.LISTENING, State.IDLE)]


@pytest.mark.asyncio
async def test_speaking_can_return_to_listening_for_barge_in():
    fsm = StateMachine(EventBus())
    await fsm.transition(State.LISTENING)
    await fsm.transition(State.THINKING)
    await fsm.transition(State.SPEAKING)
    await fsm.transition(State.LISTENING)
    assert fsm.state == State.LISTENING
