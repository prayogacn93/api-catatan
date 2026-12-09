
import os

# API_KEY harus diatur sebelum main diimpor
os.environ["API_KEY"] = "rahasia-test"

import pytest
from fastapi.testclient import TestClient
import main

client = TestClient(main.app)

H = {"X-API-Key": "rahasia-test"}

BARU = {
    "judul": "Belajar deploy",
    "isi": "Vercel",
    "tag": ["Deploy", "python"],
}


@pytest.fixture(autouse=True)
def bersihkan_data():
    main.db.clear()
    main._next_id = 1


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_buat_dan_baca():
    r = client.post("/catatan", json=BARU, headers=H)
    assert r.status_code == 201

    data = r.json()
    assert data["id"] == 1
    assert data["tag"] == ["deploy", "python"]

    r = client.get("/catatan/1")
    assert r.status_code == 200
    assert r.json()["judul"] == "Belajar deploy"


def test_tanpa_api_key_ditolak():
    r = client.post("/catatan", json=BARU)
    assert r.status_code == 401


def test_api_key_salah_ditolak():
    r = client.post(
        "/catatan",
        json=BARU,
        headers={"X-API-Key": "salah"},
    )
    assert r.status_code == 401


def test_server_tanpa_api_key_terkonfigurasi(monkeypatch):
    monkeypatch.delenv("API_KEY", raising=False)

    r = client.post("/catatan", json=BARU, headers=H)
    assert r.status_code == 503


def test_validasi_judul_terlalu_pendek():
    data = {
        "judul": "ab",
        "isi": "Tes",
        "tag": [],
    }
    r = client.post("/catatan", json=data, headers=H)
    assert r.status_code == 422


def test_catatan_tidak_ada():
    r = client.get("/catatan/99")
    assert r.status_code == 404


def test_ubah_catatan():
    client.post("/catatan", json=BARU, headers=H)

    data = {
        "judul": "Judul baru",
        "isi": "Isi baru",
        "tag": ["update"],
    }

    r = client.put("/catatan/1", json=data, headers=H)
    assert r.status_code == 200
    assert r.json()["judul"] == "Judul baru"
    assert r.json()["id"] == 1


def test_hapus_catatan():
    client.post("/catatan", json=BARU, headers=H)

    r = client.delete("/catatan/1", headers=H)
    assert r.status_code == 204

    r = client.get("/catatan/1")
    assert r.status_code == 404


def test_filter_tag_dan_pencarian():
    client.post("/catatan", json={
        "judul": "Belajar Python",
        "isi": "Dasar Python",
        "tag": ["python"],
    }, headers=H)

    client.post("/catatan", json={
        "judul": "Belajar Deploy",
        "isi": "Deploy ke Vercel",
        "tag": ["deploy"],
    }, headers=H)

    r = client.get("/catatan", params={"tag": "python"})
    assert r.status_code == 200
    assert len(r.json()) == 1
    assert r.json()[0]["judul"] == "Belajar Python"

    r = client.get("/catatan", params={"q": "vercel"})
    assert r.status_code == 200
    assert len(r.json()) == 1
    assert r.json()[0]["judul"] == "Belajar Deploy"


def test_pagination():
    for i in range(1, 4):
        client.post("/catatan", json={
            "judul": f"Catatan {i}",
            "isi": "Isi catatan",
            "tag": [],
        }, headers=H)

    r = client.get(
        "/catatan",
        params={"skip": 1, "limit": 1},
    )

    assert r.status_code == 200
    assert len(r.json()) == 1
    assert r.json()[0]["judul"] == "Catatan 2"
