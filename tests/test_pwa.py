import struct
from pathlib import Path

import pytest
from flask import Flask
from flask_jwt_extended import JWTManager, create_access_token

from routes.auth import auth
from routes.pages import pages


PROJECT_ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def client():
    app = Flask(__name__, template_folder="../templates", static_folder="../static")
    app.config.update(
        JWT_SECRET_KEY="test-secret-for-jwt-signature-32",
        TESTING=True,
    )
    JWTManager(app)
    app.register_blueprint(auth)
    app.register_blueprint(pages)
    with app.app_context():
        token = create_access_token(identity="student")

    test_client = app.test_client()
    test_client.auth_headers = {"Authorization": "Bearer " + token}
    return test_client


def test_manifest_contains_installable_app_details(client):
    response = client.get("/manifest.json")

    assert response.status_code == 200
    assert response.mimetype == "application/manifest+json"
    manifest = response.get_json()
    assert manifest["name"] == "Verdict"
    assert manifest["short_name"] == "Verdict"
    assert manifest["display"] == "standalone"
    assert manifest["start_url"] == "/problems"
    assert manifest["scope"] == "/"
    assert manifest["background_color"] == "#F6F7FB"
    assert manifest["theme_color"] == "#4F46E5"
    assert {icon["sizes"] for icon in manifest["icons"]} == {"192x192", "512x512"}
    assert all(icon["purpose"] == "any maskable" for icon in manifest["icons"])


def test_manifest_icons_exist_and_match_declared_png_sizes(client):
    manifest = client.get("/manifest.json").get_json()
    for icon in manifest["icons"]:
        icon_path = PROJECT_ROOT / icon["src"].lstrip("/")
        image_header = icon_path.read_bytes()[:24]

        assert image_header[:8] == b"\x89PNG\r\n\x1a\n"
        width, height = struct.unpack(">II", image_header[16:24])
        assert icon["sizes"] == str(width) + "x" + str(height)


def test_service_worker_is_served_uncached_as_javascript(client):
    response = client.get("/sw.js")

    assert response.status_code == 200
    assert response.mimetype == "application/javascript"
    assert "no-cache" in response.headers["Cache-Control"]


def test_service_worker_uses_versioned_cache_and_skips_api_calls(client):
    worker = client.get("/sw.js").get_data(as_text=True)

    assert 'verdict-static-v1' in worker
    assert 'url.pathname.startsWith("/api/")' in worker


def test_offline_page_is_public_and_has_retry_message(client):
    response = client.get("/offline")

    assert response.status_code == 200
    assert "You are offline. Reconnect and try again." in response.get_data(as_text=True)
    assert 'id="retry"' in response.get_data(as_text=True)


def test_logged_in_page_links_manifest_and_uses_primary_theme_color(client):
    response = client.get("/problems", headers=client.auth_headers)
    html = response.get_data(as_text=True)

    assert response.status_code == 200
    assert '<link rel="manifest" href="/manifest.json">' in html
    assert '<meta name="theme-color" content="#4F46E5">' in html
    assert '<link rel="apple-touch-icon" href="/static/icons/icon-192.png">' in html
    assert "static/js/pwa.js" in html


def test_api_routes_still_require_authentication(client):
    response = client.get("/api/me")
    assert response.status_code == 401
