import pytest

from jarvis.reasoning.router import route_l1


@pytest.mark.parametrize(
    "text, tool",
    [
        ("abre Chrome", "open_application"),
        ("Ábreme la calculadora", "open_application"),
        ("ejecuta spotify", "open_application"),
        ("sube el volumen", "set_volume"),
        ("baja el volumen", "set_volume"),
        ("silencia el volumen", "set_volume"),
        ("pon el volumen al 60", "set_volume"),
        ("busca en google clima en Lima", "search_web"),
        ("busca últimas noticias de tecnología", "search_web"),
    ],
)
def test_l1_matches(text, tool):
    m = route_l1(text)
    assert m is not None, f"sin match: {text!r}"
    assert m.tool == tool


def test_l1_no_match_returns_none():
    assert route_l1("¿qué piensas sobre el universo?") is None


def test_volume_set_clamps_and_parses():
    m = route_l1("pon el volumen al 200")
    assert m is not None and m.arguments == {"action": "set", "level": 100}


def test_open_app_extracts_name():
    m = route_l1("abre Chrome")
    assert m is not None and m.arguments["name"].lower() == "chrome"


def test_search_extracts_query():
    m = route_l1("busca el clima en Lima")
    assert m is not None
    assert "clima" in m.arguments["query"].lower()
