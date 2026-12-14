from __future__ import annotations

import json

import cv2
import pytest
from conftest import make_wound_image
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def _png(img) -> bytes:
    ok, buf = cv2.imencode(".png", img)
    assert ok
    return buf.tobytes()


def test_health_and_models(client):
    assert client.get("/api/health").json() == {"status": "ok"}
    models = client.get("/api/models").json()
    assert {m["name"] for m in models} == {
        "wound_type",
        "burn_degree",
        "ulcer_stage",
        "segmentation",
    }
    assert all(not m["loaded"] for m in models)  # no models in test dir


def test_marker_png(client):
    r = client.get("/api/marker.png")
    assert r.status_code == 200 and r.headers["content-type"] == "image/png"


def test_precheck_detects_marker_and_quality(client):
    r = client.post(
        "/api/precheck",
        files={"image": ("w.png", _png(make_wound_image(wound_radius_px=80)), "image/png")},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["marker_detected"] is True
    assert body["px_per_cm"] is not None
    assert body["ok"] is True



def test_full_flow(client):
    p = client.post("/api/patients", json={"name": "Test Patient", "age": 60}).json()
    w = client.post(
        f"/api/patients/{p['id']}/wounds", json={"location": "left heel", "category": "chronic"}
    ).json()

    for day, radius in [("01", 90), ("08", 70)]:
        r = client.post(
            f"/api/wounds/{w['id']}/assessments",
            files={"image": ("w.png", _png(make_wound_image(wound_radius_px=radius)), "image/png")},
            data={
                "symptoms": json.dumps({"warmth": True}),
                "captured_at": f"2026-12-{day}T10:00:00",
            },
        )
        assert r.status_code == 201, r.text
        body = r.json()
        assert body["area_cm2"] is not None
        assert body["segmentation_source"] == "fallback"
        assert body["wound_type"] is None  # classifier not trained in tests
        assert body["symptoms"]["warmth"] is True

    detail = client.get(f"/api/wounds/{w['id']}").json()
    assert len(detail["assessments"]) == 2
    assert detail["trend"]["status"] == "healing"
    assert detail["trend"]["reduction_pct"] > 30

    img = client.get(detail["assessments"][0]["overlay_url"])
    assert img.status_code == 200

    pdf = client.get(f"/api/wounds/{w['id']}/report.pdf")
    assert pdf.status_code == 200 and pdf.content[:4] == b"%PDF"


def test_rejects_non_image(client):
    p = client.post("/api/patients", json={"name": "X"}).json()
    w = client.post(f"/api/patients/{p['id']}/wounds", json={"location": "arm"}).json()
    r = client.post(
        f"/api/wounds/{w['id']}/assessments",
        files={"image": ("a.txt", b"hello", "text/plain")},
    )
    assert r.status_code == 415


def test_404s(client):
    assert client.get("/api/patients/9999").status_code == 404
    assert client.get("/api/wounds/9999").status_code == 404


def test_demo_seed_endpoint(client):
    r = client.post("/api/demo/seed")
    assert r.status_code == 200
    data = r.json()
    assert data["patients_created"] == 3
    assert data["assessments_created"] == 12
    # Calling again is idempotent
    r2 = client.post("/api/demo/seed")
    assert r2.status_code == 200
    assert r2.json()["patients_created"] == 0
