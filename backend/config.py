"""Konfigurasi aplikasi LibTrack (Twelve-Factor App, faktor III: Config).

Seluruh nilai yang berbeda antar-lingkungan (development, staging, production)
dibaca dari environment variable. Kode tidak memuat nilai rahasia maupun alamat
yang bergantung pada lingkungan tertentu.

Saat pengembangan lokal, nilai dapat ditulis pada berkas ``backend/.env``
(salin dari ``.env.example``). Berkas tersebut tidak masuk ke repositori.
"""
import os

try:  # python-dotenv bersifat opsional pada production (variabel diberikan oleh sistem)
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:  # pragma: no cover
    pass


class ConfigError(RuntimeError):
    """Dilempar bila konfigurasi wajib tidak tersedia atau tidak valid."""


def _int(name, default):
    raw = os.environ.get(name)
    if raw in (None, ""):
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise ConfigError(f"{name} harus berupa bilangan bulat, diterima: {raw!r}") from exc


def _list(name, default):
    raw = os.environ.get(name)
    if raw in (None, ""):
        return default
    return [item.strip() for item in raw.split(",") if item.strip()]


class Config:
    APP_ENV = os.environ.get("APP_ENV", "development").lower()
    IS_PRODUCTION = APP_ENV == "production"

    HOST = os.environ.get("HOST", "0.0.0.0")
    PORT = _int("PORT", 5000)

    # Kunci penandatangan token. Wajib diisi pada production.
    SECRET_KEY = os.environ.get("SECRET_KEY", "")

    # Aturan bisnis yang dapat disesuaikan per lingkungan
    LOAN_DAYS = _int("LOAN_DAYS", 7)
    FINE_PER_DAY = _int("FINE_PER_DAY", 1000)
    TOKEN_MAX_AGE_HOURS = _int("TOKEN_MAX_AGE_HOURS", 8)

    # Asal (origin) front-end yang diizinkan mengakses API. "*" hanya untuk development.
    CORS_ORIGINS = _list("CORS_ORIGINS", ["*"] if APP_ENV != "production" else [])

    # Akun Petugas awal (seed). Pada production wajib diatur lewat environment.
    ADMIN_NAME = os.environ.get("ADMIN_NAME", "Petugas Perpustakaan")
    ADMIN_EMAIL = os.environ.get("ADMIN_EMAIL", "admin@libtrack.com" if APP_ENV != "production" else "")
    ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "admin123" if APP_ENV != "production" else "")

    @classmethod
    def validate(cls):
        """Memastikan konfigurasi aman sebelum aplikasi dijalankan."""
        if cls.APP_ENV not in ("development", "staging", "production"):
            raise ConfigError("APP_ENV harus development, staging, atau production")
        if cls.IS_PRODUCTION:
            missing = [n for n in ("SECRET_KEY", "ADMIN_EMAIL", "ADMIN_PASSWORD")
                       if not getattr(cls, n)]
            if missing:
                raise ConfigError("Variabel wajib pada production belum diatur: " + ", ".join(missing))
            if len(cls.SECRET_KEY) < 32:
                raise ConfigError("SECRET_KEY pada production minimal 32 karakter")
        elif not cls.SECRET_KEY:
            # Hanya untuk pengembangan lokal; tidak pernah dipakai pada production.
            cls.SECRET_KEY = "dev-only-secret-jangan-dipakai-di-production"
        if cls.LOAN_DAYS < 1 or cls.FINE_PER_DAY < 0:
            raise ConfigError("LOAN_DAYS minimal 1 dan FINE_PER_DAY tidak boleh negatif")
        return cls
