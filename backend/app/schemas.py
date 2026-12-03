"""Skema data dan enum untuk API Pas Foto."""

from enum import Enum
from pydantic import BaseModel, Field


class RembgModel(str, Enum):
    BIREFNET_PORTRAIT = "birefnet-portrait"
    ISNET_GENERAL = "isnet-general-use"


class OutputFormat(str, Enum):
    JPG = "jpg"
    PNG = "png"


class ProcessOptions(BaseModel):
    """Parameter pemrosesan pas foto."""

    bg_color: str = Field(default="#AE0101", description="Kode warna HEX background")
    width_mm: float = Field(default=30.0, gt=5.0, le=300.0, description="Lebar pas foto dalam mm")
    height_mm: float = Field(default=40.0, gt=5.0, le=300.0, description="Tinggi pas foto dalam mm")
    dpi: int = Field(default=300, ge=72, le=1200, description="Resolusi cetak (DPI)")
    auto_straighten: bool = Field(default=True, description="Aktifkan pelurusan wajah otomatis")
    manual_angle: float = Field(
        default=0.0,
        ge=-15.0,
        le=15.0,
        description="Koreksi sudut manual (-15 sampai +15 derajat, positif searah jarum jam)",
    )
    model: RembgModel = Field(
        default=RembgModel.BIREFNET_PORTRAIT,
        description="Model penghapusan background rembg",
    )
    alpha_matting: bool = Field(
        default=True,
        description="Aktifkan alpha matting untuk merapikan tepi rambut",
    )
    format: OutputFormat = Field(default=OutputFormat.JPG, description="Format file hasil")
    zoom: float = Field(default=1.0, ge=0.5, le=1.8, description="Faktor zoom manual di preview")
    offset_x: float = Field(
        default=0.0,
        ge=-0.5,
        le=0.5,
        description="Pergeseran horizontal manual (-0.5 sampai +0.5)",
    )
    offset_y: float = Field(
        default=0.0,
        ge=-0.5,
        le=0.5,
        description="Pergeseran vertikal manual (-0.5 sampai +0.5)",
    )
    brightness: float = Field(
        default=0.0,
        ge=-50.0,
        le=50.0,
        description="Penyesuaian kecerahan subjek (-50 sampai +50)",
    )
    contrast: float = Field(
        default=0.0,
        ge=-50.0,
        le=50.0,
        description="Penyesuaian kontras subjek (-50 sampai +50)",
    )
    selective_black: float = Field(
        default=0.0,
        ge=-50.0,
        le=100.0,
        description="Selective Color Blacks untuk mempertegas warna hitam rambut/dasi/jas (-50 sampai +100)",
    )


class HealthResponse(BaseModel):
    status: str
    version: str
    execution_providers: list[str]
    gpu_available: bool
    cached_models: dict[str, bool]
