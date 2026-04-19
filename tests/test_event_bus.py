
import pytest

from jarvis.core.event_bus import EventBus


@pytest.mark.asyncio
async def test_publish_fans_out_to_all_subscribers():
    bus = EventBus()
    received: list[str] = []

    async def h1(evt):
        received.append(f"h1:{evt.payload['v']}")

    async def h2(evt):
        received.append(f"h2:{evt.payload['v']}")

    bus.subscribe("ping", h1)
    bus.subscribe("ping", h2)
    await bus.publish("ping", v=1)

    assert sorted(received) == ["h1:1", "h2:1"]


@pytest.mark.asyncio
async def test_publish_with_no_subscribers_is_noop():
    bus = EventBus()
    await bus.publish("nobody_listening", x=1)


@pytest.mark.asyncio
async def test_unsubscribe_removes_handler():
    bus = EventBus()
    hits: list[int] = []

    async def h(evt):
        hits.append(evt.payload["v"])

    bus.subscribe("e", h)
    await bus.publish("e", v=1)
    bus.unsubscribe("e", h)
    await bus.publish("e", v=2)

    assert hits == [1]
