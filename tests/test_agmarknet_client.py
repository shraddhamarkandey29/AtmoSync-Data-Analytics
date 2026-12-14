import pytest
import requests
from unittest.mock import Mock

from pipeline.agmarknet_client import AgmarknetError, fetch_market_prices


def test_missing_url(monkeypatch):
    monkeypatch.delenv("AGMARKNET_API_URL", raising=False)
    with pytest.raises(AgmarknetError, match="must be configured"):
        fetch_market_prices()


def test_success(monkeypatch):
    monkeypatch.setenv("AGMARKNET_API_URL", "https://example.test/api")
    monkeypatch.setenv("AGMARKNET_API_KEY", "test-key")
    session = Mock()
    response = Mock()
    response.json.return_value = {"records": [{"commodity": "Test"}]}
    session.get.return_value = response

    result = fetch_market_prices({"state": "Test"}, session=session)

    assert result["source"] == "Agmarknet"
    assert result["raw_response"]["records"][0]["commodity"] == "Test"
    assert session.get.call_args.kwargs["headers"]["Authorization"] == "Bearer test-key"


def test_http_error(monkeypatch):
    monkeypatch.setenv("AGMARKNET_API_URL", "https://example.test/api")
    session = Mock()
    session.get.side_effect = requests.HTTPError("server error")
    with pytest.raises(AgmarknetError, match="request failed"):
        fetch_market_prices(session=session)


def test_invalid_json(monkeypatch):
    monkeypatch.setenv("AGMARKNET_API_URL", "https://example.test/api")
    session = Mock()
    response = Mock()
    response.json.side_effect = ValueError("bad JSON")
    session.get.return_value = response
    with pytest.raises(AgmarknetError, match="invalid JSON"):
        fetch_market_prices(session=session)


def test_invalid_response_type(monkeypatch):
    monkeypatch.setenv("AGMARKNET_API_URL", "https://example.test/api")
    session = Mock()
    response = Mock()
    response.json.return_value = "not an object"
    session.get.return_value = response
    with pytest.raises(AgmarknetError, match="JSON object or list"):
        fetch_market_prices(session=session)


def test_invalid_timeout(monkeypatch):
    monkeypatch.setenv("AGMARKNET_API_URL", "https://example.test/api")
    monkeypatch.setenv("AGMARKNET_TIMEOUT", "-5")
    with pytest.raises(AgmarknetError, match="must be positive"):
        fetch_market_prices()
