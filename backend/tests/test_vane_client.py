"""Unit tests for the Vane (formerly Perplexica) settings and client."""

import json

import httpx
import pytest

from src.core.config import Settings, parse_vane_sources
from src.services.vane_client import VaneClient

PROVIDERS_RESPONSE = {
    "providers": [
        {
            "id": "provider-1",
            "name": "Groq",
            "chatModels": [{"name": "Llama", "key": "llama-3.3-70b-versatile"}],
            "embeddingModels": [{"name": "Embed", "key": "embed-small"}],
        }
    ]
}

SEARCH_RESPONSE = {
    "message": "Paris is the capital of France [1].",
    "sources": [
        {"content": "...", "metadata": {"title": "Paris", "url": "https://example.com/paris"}},
        {"content": "...", "metadata": {"title": "No url"}},
    ],
}

VANE_ENV_NAMES = [
    "VANE_ENABLED",
    "VANE_ENDPOINT",
    "VANE_SOURCES",
    "VANE_OPTIMIZATION_MODE",
    "PERPLEXICA_ENABLED",
    "PERPLEXICA_ENDPOINT",
    "PERPLEXICA_FOCUS_MODE",
    "PERPLEXICA_OPTIMIZATION_MODE",
]


@pytest.fixture
def clean_vane_env(monkeypatch):
    for name in VANE_ENV_NAMES:
        monkeypatch.delenv(name, raising=False)
    return monkeypatch


def build_settings(**overrides) -> Settings:
    return Settings(_env_file=None, openrouter_api_key="dummy", **overrides)


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("web", ["web"]),
        ("web, academic", ["web", "academic"]),
        (["discussions", "web"], ["discussions", "web"]),
        ("webSearch", ["web"]),
        ("academicSearch", ["academic"]),
        ("redditSearch", ["discussions"]),
        ("youtubeSearch", ["web"]),
        ("web,webSearch", ["web"]),
    ],
)
def test_parse_vane_sources(raw, expected):
    assert parse_vane_sources(raw) == expected


@pytest.mark.parametrize("raw", ["", " , ", "images", ["web", "videos"]])
def test_parse_vane_sources_rejects_invalid(raw):
    with pytest.raises(ValueError):
        parse_vane_sources(raw)


def test_vane_env_vars_are_read(clean_vane_env):
    clean_vane_env.setenv("VANE_ENDPOINT", "http://vane:3000")
    clean_vane_env.setenv("VANE_SOURCES", "web,academic")
    clean_vane_env.setenv("VANE_OPTIMIZATION_MODE", "quality")

    settings = build_settings()

    assert settings.vane_endpoint == "http://vane:3000"
    assert settings.vane_sources == ["web", "academic"]
    assert settings.vane_optimization_mode == "quality"


def test_legacy_perplexica_env_vars_still_work(clean_vane_env):
    clean_vane_env.setenv("PERPLEXICA_ENABLED", "false")
    clean_vane_env.setenv("PERPLEXICA_ENDPOINT", "http://perplexica:3000")
    clean_vane_env.setenv("PERPLEXICA_FOCUS_MODE", "redditSearch")
    clean_vane_env.setenv("PERPLEXICA_OPTIMIZATION_MODE", "speed")

    settings = build_settings()

    assert settings.vane_enabled is False
    assert settings.vane_endpoint == "http://perplexica:3000"
    assert settings.vane_sources == ["discussions"]
    assert settings.vane_optimization_mode == "speed"


def test_vane_env_vars_win_over_legacy_ones(clean_vane_env):
    clean_vane_env.setenv("VANE_ENDPOINT", "http://vane:3000")
    clean_vane_env.setenv("PERPLEXICA_ENDPOINT", "http://perplexica:3000")

    assert build_settings().vane_endpoint == "http://vane:3000"


def test_invalid_optimization_mode_is_rejected(clean_vane_env):
    clean_vane_env.setenv("VANE_OPTIMIZATION_MODE", "turbo")

    with pytest.raises(ValueError, match="turbo"):
        build_settings()


@pytest.mark.asyncio
async def test_research_claim_sends_vane_search_payload(clean_vane_env):
    captured_requests = []

    def handle_request(request: httpx.Request) -> httpx.Response:
        captured_requests.append(request)
        if request.url.path == "/api/providers":
            return httpx.Response(200, json=PROVIDERS_RESPONSE)
        return httpx.Response(200, json=SEARCH_RESPONSE)

    settings = build_settings(
        vane_endpoint="http://vane:3000/",
        vane_sources=["web", "academic"],
        vane_optimization_mode="quality",
    )
    client = VaneClient(settings)
    client.client = httpx.AsyncClient(transport=httpx.MockTransport(handle_request))

    result = await client.research_claim("What is the capital of France?", custom_prompt="Be brief")
    await client.client.aclose()

    search_request = captured_requests[-1]
    payload = json.loads(search_request.content)

    assert str(search_request.url) == "http://vane:3000/api/search"
    assert payload["sources"] == ["web", "academic"]
    assert "focusMode" not in payload
    assert payload["optimizationMode"] == "quality"
    assert payload["chatModel"] == {"providerId": "provider-1", "key": "llama-3.3-70b-versatile"}
    assert payload["embeddingModel"] == {"providerId": "provider-1", "key": "embed-small"}
    assert payload["systemInstructions"] == "Be brief"
    assert payload["stream"] is False
    assert result["content"] == SEARCH_RESPONSE["message"]
    assert result["citations"] == ["https://example.com/paris"]
