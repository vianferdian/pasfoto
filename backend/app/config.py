"""Konfigurasi terpusat aplikasi backend."""

from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Pengaturan aplikasi yang dibaca dari environment variables."""

    app_name: str = "PasFoto Studio API"
    app_version: str = "1.0.0"

    backend_host: str = "0.0.0.0"
    backend_port: int = 8000
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"

    # Cache model (BiRefNet, ISNet, MediaPipe Face Landmarker)
    model_cache_dir: str = "./models"
    u2net_home: str = "./models/rembg"

    # Penyimpanan sementara & privasi (maks 1 jam = 3600 detik)
    temp_dir: str = "./tmp_pasfoto"
    temp_file_ttl_seconds: int = 3600
    cleanup_interval_seconds: int = 600

    # Batas validasi file upload
    max_file_size_mb: int = 15
    max_batch_files: int = 30
    max_image_dimension: int = 10000
    max_image_pixels: int = 50_000_000

    # Konkurensi pemrosesan citra
    max_workers: int = 2

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def max_file_size_bytes(self) -> int:
        return self.max_file_size_mb * 1024 * 1024

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def model_cache_path(self) -> Path:
        return Path(self.model_cache_dir)

    @property
    def rembg_cache_path(self) -> Path:
        return Path(self.u2net_home)

    @property
    def temp_path(self) -> Path:
        return Path(self.temp_dir)

    @property
    def face_landmarker_model_path(self) -> Path:
        return self.model_cache_path / "mediapipe" / "face_landmarker.task"


@lru_cache
def get_settings() -> Settings:
    return Settings()
