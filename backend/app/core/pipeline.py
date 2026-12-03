"""Orkestrasi pipeline pemrosesan pas foto dari bytes input hingga file output dengan DPI."""

from __future__ import annotations

import hashlib
import io
import threading
from collections import OrderedDict
from dataclasses import dataclass

import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

from app.config import get_settings
from app.core.bg_remover import bg_remover_service
from app.core.cropper import crop_and_composite_pasfoto
from app.core.face_detector import face_detector_service
from app.core.geometry import (
    calculate_roll_angle,
    compute_total_rotation_angle,
    dimensions_mm_to_px,
    rotate_image_and_points,
)
from app.schemas import OutputFormat, ProcessOptions
from app.utils.errors import InvalidFileError
from app.utils.files import (
    build_filename_from_original,
    build_output_filename,
    parse_hex_color,
)


@dataclass
class ProcessedPhotoResult:
    """Hasil akhir pemrosesan satu pas foto."""

    image_bytes: bytes
    filename: str
    content_type: str
    width_px: int
    height_px: int
    dpi: int
    detected_angle_deg: float
    applied_angle_deg: float


def _load_and_validate_image(image_bytes: bytes) -> np.ndarray:
    """Baca gambar dari bytes, terapkan EXIF orientation, dan validasi dimensi."""
    settings = get_settings()
    try:
        with Image.open(io.BytesIO(image_bytes)) as img:
            # Validasi batas dimensi sebelum decode penuh untuk mencegah decompression bomb
            w, h = img.size
            if w > settings.max_image_dimension or h > settings.max_image_dimension:
                raise InvalidFileError(
                    f"Resolusi gambar terlalu besar ({w}x{h} px). "
                    f"Maksimal {settings.max_image_dimension}x{settings.max_image_dimension} px."
                )
            if (w * h) > settings.max_image_pixels:
                raise InvalidFileError(
                    "Jumlah piksel gambar terlalu besar (maksimal 50 megapiksel). "
                    "Silakan perkecil resolusi foto terlebih dahulu."
                )

            # Tangani EXIF orientation sebelum diproses (penting untuk foto dari kamera HP)
            oriented = ImageOps.exif_transpose(img)
            rgb_img = oriented.convert("RGB")
            return np.array(rgb_img, dtype=np.uint8)
    except InvalidFileError:
        raise
    except (UnidentifiedImageError, OSError) as exc:
        raise InvalidFileError(
            "File tidak dapat dibaca sebagai gambar yang valid. Gunakan foto berformat JPG, PNG, atau WEBP."
        ) from exc


def _downscale_for_processing(
    image_rgb: np.ndarray,
    target_w_px: int,
    target_h_px: int,
) -> np.ndarray:
    """Perkecil gambar beresolusi sangat tinggi sebelum deteksi & rembg agar cepat di CPU.

    Menjaga resolusi kerja minimal 2.5x ukuran output (maks 1600 px sisi terpanjang jika
    output standar) sehingga kualitas cetak tetap tajam namun alpha matting 5-10x lebih cepat.
    """
    h, w = image_rgb.shape[:2]
    max_working_side = max(1600, max(target_w_px, target_h_px) * 2)
    longest = max(h, w)
    if longest <= max_working_side:
        return image_rgb

    scale = max_working_side / float(longest)
    new_w = max(1, int(round(w * scale)))
    new_h = max(1, int(round(h * scale)))
    pil_img = Image.fromarray(image_rgb, mode="RGB").resize((new_w, new_h), Image.Resampling.LANCZOS)
    return np.array(pil_img, dtype=np.uint8)


def _encode_with_dpi(image: Image.Image, output_format: OutputFormat, dpi: int) -> tuple[bytes, str]:
    """Encode PIL Image ke JPG (kualitas 100%) atau PNG sambil menanamkan metadata DPI."""
    buffer = io.BytesIO()
    if output_format == OutputFormat.PNG:
        image.save(buffer, format="PNG", dpi=(dpi, dpi), optimize=True)
        return buffer.getvalue(), "image/png"

    image.save(
        buffer,
        format="JPEG",
        quality=100,
        subsampling=0,
        optimize=True,
        dpi=(dpi, dpi),
    )
    return buffer.getvalue(), "image/jpeg"


@dataclass
class _CachedForeground:
    """Cache in-memory hasil deteksi wajah + hapus background agar rotasi/warna/ukuran/tone instan."""

    rgba_foreground: np.ndarray
    key_points: np.ndarray
    detected_angle_deg: float


_FOREGROUND_CACHE_LOCK = threading.Lock()
_FOREGROUND_CACHE: OrderedDict[str, _CachedForeground] = OrderedDict()
_FOREGROUND_CACHE_MAX = 16


def _make_cache_key(
    image_bytes: bytes,
    options: ProcessOptions,
    max_working_side: int,
) -> str:
    img_hash = hashlib.sha256(image_bytes).hexdigest()
    return f"{img_hash}:{options.model.value}:{options.alpha_matting}:{max_working_side}"


def _get_or_compute_foreground(
    image_bytes: bytes,
    options: ProcessOptions,
    target_w_px: int,
    target_h_px: int,
) -> _CachedForeground:
    max_working_side = max(1600, max(target_w_px, target_h_px) * 2)
    cache_key = _make_cache_key(image_bytes, options, max_working_side)

    with _FOREGROUND_CACHE_LOCK:
        cached = _FOREGROUND_CACHE.get(cache_key)
        if cached is not None:
            _FOREGROUND_CACHE.move_to_end(cache_key)
            return cached

    # 1. Baca gambar, perbaiki EXIF orientation, dan optimalkan resolusi kerja
    image_rgb = _load_and_validate_image(image_bytes)
    image_rgb = _downscale_for_processing(image_rgb, target_w_px, target_h_px)

    # 2. Deteksi landmark wajah (tolak jika 0 wajah atau >1 wajah)
    face = face_detector_service.detect_single_face(image_rgb)

    # 3. Hitung sudut kemiringan mata
    detected_angle = calculate_roll_angle(face.left_eye_center, face.right_eye_center)

    key_points = np.array(
        [
            face.left_eye_center,
            face.right_eye_center,
            face.forehead_top,
            face.chin_bottom,
            face.face_left,
            face.face_right,
        ],
        dtype=np.float64,
    )

    # 4. Hapus background dengan rembg + color decontamination & edge feathering ringan
    rgba_foreground = bg_remover_service.remove_background(
        image_rgb,
        model=options.model,
        alpha_matting=options.alpha_matting,
    )

    entry = _CachedForeground(
        rgba_foreground=rgba_foreground,
        key_points=key_points,
        detected_angle_deg=round(detected_angle, 2),
    )

    with _FOREGROUND_CACHE_LOCK:
        _FOREGROUND_CACHE[cache_key] = entry
        _FOREGROUND_CACHE.move_to_end(cache_key)
        while len(_FOREGROUND_CACHE) > _FOREGROUND_CACHE_MAX:
            _FOREGROUND_CACHE.popitem(last=False)

    return entry


def process_single_photo(
    image_bytes: bytes,
    options: ProcessOptions,
    batch_index: int | None = None,
    original_filename: str | None = None,
) -> ProcessedPhotoResult:
    """Jalankan seluruh pipeline pemrosesan pas foto secara sinkron (dipanggil via threadpool)."""
    bg_rgb = parse_hex_color(options.bg_color)
    target_w_px, target_h_px = dimensions_mm_to_px(options.width_mm, options.height_mm, options.dpi)

    # Ambil dari cache in-memory jika foto & model sama (rotate/warna/ukuran/zoom/tone jadi <0.1 detik)
    fg = _get_or_compute_foreground(image_bytes, options, target_w_px, target_h_px)

    # 5. Pelurusan geometris murni (auto-straighten + koreksi manual_angle) tanpa AI generatif
    applied_angle = compute_total_rotation_angle(
        detected_roll_angle=fg.detected_angle_deg,
        auto_straighten=options.auto_straighten,
        manual_angle=options.manual_angle,
    )
    rotated_rgba, rotated_points = rotate_image_and_points(
        fg.rgba_foreground,
        applied_angle,
        fg.key_points,
    )
    assert rotated_points is not None

    # 6. Auto-crop proporsional + tone adjustment (brightness/contrast/selective black) + komposit warna
    final_pil = crop_and_composite_pasfoto(
        rgba_image=rotated_rgba,
        key_points=rotated_points,
        target_width_px=target_w_px,
        target_height_px=target_h_px,
        bg_rgb=bg_rgb,
        zoom=options.zoom,
        offset_x=options.offset_x,
        offset_y=options.offset_y,
        brightness=options.brightness,
        contrast=options.contrast,
        selective_black=options.selective_black,
    )

    # 7. Ekspor JPG (100%) / PNG dengan metadata DPI tertanam
    encoded_bytes, content_type = _encode_with_dpi(final_pil, options.format, options.dpi)
    fallback_name = build_output_filename(
        width_mm=options.width_mm,
        height_mm=options.height_mm,
        bg_color=options.bg_color,
        ext=options.format.value,
        prefix_index=batch_index,
    )
    filename = build_filename_from_original(
        original_filename=original_filename,
        ext=options.format.value,
        fallback_filename=fallback_name,
    )

    return ProcessedPhotoResult(
        image_bytes=encoded_bytes,
        filename=filename,
        content_type=content_type,
        width_px=target_w_px,
        height_px=target_h_px,
        dpi=options.dpi,
        detected_angle_deg=fg.detected_angle_deg,
        applied_angle_deg=round(applied_angle, 2),
    )
