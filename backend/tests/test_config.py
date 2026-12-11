"""Pengujian konfigurasi dan alur dasar API. Jalankan: pytest (dari folder backend)."""
import importlib
import pytest


def load(monkeypatch, **env):
    for k in ("APP_ENV", "SECRET_KEY", "ADMIN_EMAIL", "ADMIN_PASSWORD", "CORS_ORIGINS", "FINE_PER_DAY"):
        monkeypatch.delenv(k, raising=False)
    for k, v in env.items():
        monkeypatch.setenv(k, v)
    import config
    return importlib.reload(config).Config


def test_development_memakai_nilai_bawaan(monkeypatch):
    cfg = load(monkeypatch).validate()
    assert cfg.APP_ENV == "development" and cfg.SECRET_KEY


def test_production_menolak_tanpa_secret(monkeypatch):
    cfg = load(monkeypatch, APP_ENV="production")
    with pytest.raises(Exception):
        cfg.validate()


def test_production_menerima_konfigurasi_lengkap(monkeypatch):
    cfg = load(monkeypatch, APP_ENV="production", SECRET_KEY="x" * 40,
               ADMIN_EMAIL="a@b.c", ADMIN_PASSWORD="rahasia123", CORS_ORIGINS="https://a.id, https://b.id")
    assert cfg.validate().CORS_ORIGINS == ["https://a.id", "https://b.id"]


def test_nilai_numerik_dari_environment(monkeypatch):
    assert load(monkeypatch, FINE_PER_DAY="2500").FINE_PER_DAY == 2500


def test_login_dan_health(monkeypatch):
    load(monkeypatch)
    import data, app as app_module
    importlib.reload(data); importlib.reload(app_module)
    c = app_module.app.test_client()
    assert c.get("/health").status_code == 200
    r = c.post("/api/auth/login", json={"email": "admin@libtrack.com", "password": "admin123"})
    assert r.status_code == 200
    h = {"Authorization": "Bearer " + r.get_json()["token"]}
    assert c.get("/api/books", headers=h).status_code == 200
