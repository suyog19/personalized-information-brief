"""TEST fixtures must serve the selected build, never silently fall back."""

import asyncio

import httpx
import pytest

from tests.provider_admin_server import Surface


@pytest.mark.parametrize("artifact, directory", [("legacy", "dist"), ("admin", "dist-admin")])
def test_selected_build_is_served_for_deep_links(tmp_path, monkeypatch, artifact, directory):
    monkeypatch.chdir(tmp_path)
    for build in ("dist", "dist-admin"):
        root = tmp_path / "web" / build
        root.mkdir(parents=True)
        (root / "index.html").write_text(f"<html>{build}</html>")
    monkeypatch.setenv("PIB_TEST_WEB_ARTIFACT", artifact)

    async def read():
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=Surface(None)), base_url="http://test"
        ) as client:
            return await client.get("/admin/executions")

    response = asyncio.run(read())
    assert response.status_code == 200
    assert response.text == f"<html>{directory}</html>"


def test_missing_admin_build_does_not_fall_back(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    root = tmp_path / "web" / "dist"
    root.mkdir(parents=True)
    (root / "index.html").write_text("legacy")
    monkeypatch.setenv("PIB_TEST_WEB_ARTIFACT", "admin")
    with pytest.raises(ValueError, match="Build the selected TEST web artifact"):
        Surface(None)


def test_unrecognized_artifact_is_rejected(monkeypatch):
    monkeypatch.setenv("PIB_TEST_WEB_ARTIFACT", "../other")
    with pytest.raises(ValueError, match="legacy or admin"):
        Surface(None)
