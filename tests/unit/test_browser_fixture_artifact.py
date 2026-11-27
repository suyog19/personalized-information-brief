"""TEST fixtures must serve the selected build, never silently fall back."""

import asyncio

import httpx
import pytest

from tests.provider_admin_server import Surface


def test_unified_build_is_served_for_admin_deep_links(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    root = tmp_path / "pib-app" / "dist"
    root.mkdir(parents=True)
    (root / "index.html").write_text("<html>unified</html>")

    async def read():
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=Surface(None)), base_url="http://test"
        ) as client:
            return await client.get("/admin/executions")

    response = asyncio.run(read())
    assert response.status_code == 200
    assert response.text == "<html>unified</html>"


def test_missing_unified_build_does_not_fall_back_to_public_build(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    root = tmp_path / "pib-app" / "dist-browser"
    root.mkdir(parents=True)
    (root / "index.html").write_text("public")
    with pytest.raises(ValueError, match="Build the unified TEST web artifact"):
        Surface(None)
