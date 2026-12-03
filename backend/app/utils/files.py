"""Utilitas validasi file, warna HEX, penamaan output, dan pembersihan file sementara."""

from __future__ import annotations

import logging
import re
import time
from pathlib import Path

from app.utils.errors import InvalidFileError

logger = logging.getLogger(__name__)

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
ALLOWED_CONTENT_TYPES = {
    "image/jpeg",
    "image/jpg",
    "image/png",
    "image/webp",
}

HEX_COLOR_PATTERN = re.compile(r"^#?([0-9A-Fa-f]{6})$")


def parse_hex_color(color: str) -> tuple[int, int, int]:
    """Validasi kode warna HEX dan konversi menjadi tuple (R, G, B)."""
    if not color or not isinstance(color, str):
        raise InvalidFileError("Kode warna background tidak valid. Gunakan format HEX seperti #DC143C.")

    match = HEX_COLOR_PATTERN.match(color.strip())
    if not match:
        raise InvalidFileError(
            f"Format warna '{color}' tidak valid. Gunakan kode HEX 6 digit seperti #DC143C atau #0000FF."
        )

    hex_value = match.group(1)
    r = int(hex_value[0:2], 16)
    g = int(hex_value[2:4], 16)
    b = int(hex_value[4:6], 16)
    return (r, g, b)


def normalize_hex_for_filename(color: str) -> str:
    """Normalisasi warna HEX menjadi string 6 karakter huruf besar tanpa '#'."""
    r, g, b = parse_hex_color(color)
    return f"{r:02X}{g:02X}{b:02X}"


def format_cm_label(mm: float) -> str:
    """Format nilai milimeter menjadi string sentimeter yang ringkas (misal 30 -> '3', 35 -> '3.5')."""
    cm = mm / 10.0
    if abs(cm - round(cm)) < 1e-6:
        return str(int(round(cm)))
    return f"{cm:.2f}".rstrip("0").rstrip(".")


def build_output_filename(
    width_mm: float,
    height_mm: float,
    bg_color: str,
    ext: str,
    prefix_index: int | None = None,
) -> str:
    """Buat nama file standar: pasfoto_{lebar}x{tinggi}cm_{warna}.{ext}."""
    w_label = format_cm_label(width_mm)
    h_label = format_cm_label(height_mm)
    color_label = normalize_hex_for_filename(bg_color)
    clean_ext = ext.lower().lstrip(".")
    if clean_ext == "jpeg":
        clean_ext = "jpg"

    base = f"pasfoto_{w_label}x{h_label}cm_{color_label}"
    if prefix_index is not None:
        return f"{base}_{prefix_index:02d}.{clean_ext}"
    return f"{base}.{clean_ext}"


def build_filename_from_original(
    original_filename: str | None,
    ext: str,
    fallback_filename: str,
) -> str:
    """Buat nama file output mengikuti nama foto asli dengan ekstensi output yang dipilih."""
    clean_ext = ext.lower().lstrip(".")
    if clean_ext == "jpeg":
        clean_ext = "jpg"

    if not original_filename:
        return fallback_filename

    stem = Path(original_filename).stem.strip()
    # Hapus karakter berbahaya untuk header/filesystem namun pertahankan spasi, huruf, angka, -, _
    safe_stem = re.sub(r'[\\/:*?"<>|\r\n]+', "_", stem).strip(" .")
    if not safe_stem:
        return fallback_filename
    return f"{safe_stem}.{clean_ext}"


def validate_upload_metadata(
    filename: str | None,
    content_type: str | None,
    file_size_bytes: int,
    max_file_size_bytes: int,
) -> None:
    """Validasi ekstensi, MIME type, dan ukuran file upload."""
    if file_size_bytes <= 0:
        raise InvalidFileError("File gambar kosong. Silakan unggah file foto yang valid.")

    if file_size_bytes > max_file_size_bytes:
        max_mb = max_file_size_bytes // (1024 * 1024)
        raise InvalidFileError(
            f"Ukuran file melebihi batas maksimal {max_mb} MB. Silakan kompres atau pilih foto yang lebih kecil."
        )

    ext = Path(filename or "").suffix.lower()
    if ext and ext not in ALLOWED_EXTENSIONS:
        raise InvalidFileError(
            f"Format file '{ext}' tidak didukung. Gunakan file JPG, PNG, atau WEBP."
        )

    if content_type and content_type.lower() not in ALLOWED_CONTENT_TYPES:
        # Beberapa browser mengirim application/octet-stream; tolak hanya jika ekstensi juga tidak cocok
        if ext not in ALLOWED_EXTENSIONS:
            raise InvalidFileError(
                f"Tipe konten '{content_type}' tidak didukung. Gunakan file JPG, PNG, atau WEBP."
            )


def cleanup_expired_temp_files(temp_dir: Path, ttl_seconds: int) -> int:
    """Hapus file sementara yang usianya melebihi ttl_seconds (default maks 1 jam)."""
    if not temp_dir.exists():
        return 0

    now = time.time()
    deleted_count = 0
    for item in temp_dir.iterdir():
        try:
            age = now - item.stat().st_mtime
            if age >= ttl_seconds:
                if item.is_file():
                    item.unlink(missing_ok=True)
                    deleted_count += 1
        except OSError as exc:
            logger.warning("Gagal menghapus file sementara %s: %s", item, exc)

    return deleted_count


def safe_remove_file(path: Path | None) -> None:
    """Hapus satu file sementara secara aman."""
    if path is None:
        return
    try:
        path.unlink(missing_ok=True)
    except OSError as exc:
        logger.warning("Gagal menghapus file sementara %s: %s", path, exc)
