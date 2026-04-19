import pytest

from jarvis.action.tool_registry import ToolRegistry


@pytest.mark.asyncio
async def test_register_async_tool_and_call():
    reg = ToolRegistry()

    @reg.register("echo", "echo back", {"type": "object", "properties": {"x": {"type": "string"}}, "required": ["x"]})
    async def echo(x: str):
        return {"ok": True, "x": x}

    spec = reg.get("echo")
    assert spec is not None
    out = await spec.fn(x="hi")
    assert out == {"ok": True, "x": "hi"}


def test_register_rejects_sync_function():
    reg = ToolRegistry()

    with pytest.raises(TypeError):
        @reg.register("bad", "no", {"type": "object"})
        def bad():
            return {}


def test_to_ollama_format_emits_function_block():
    reg = ToolRegistry()

    @reg.register("foo", "does foo", {"type": "object", "properties": {}, "required": []})
    async def foo():
        return {"ok": True}

    out = reg.to_ollama_format()
    assert len(out) == 1
    assert out[0]["type"] == "function"
    assert out[0]["function"]["name"] == "foo"
    assert out[0]["function"]["description"] == "does foo"


def test_unknown_tool_returns_none():
    reg = ToolRegistry()
    assert reg.get("missing") is None


def test_builtin_tools_load_via_package_import():
    """Importing jarvis.action.tools should auto-register apps/system/web."""
    from jarvis.action.tool_registry import registry
    from jarvis.action.tools import apps, system, web  # noqa: F401

    names = {t.name for t in registry.all()}
    assert {"open_application", "set_volume", "search_web"} <= names
