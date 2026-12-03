"""Auto-crop proporsional pas foto (tinggi kepala 70-80%) + dukungan pan & zoom manual."""

from __future__ import annotations

import numpy as np
from PIL import Image


def _estimate_hair_top_y(
    alpha: np.ndarray,
    face_center_x: float,
    face_width: float,
    forehead_y: float,
    face_height: float,
) -> float:
    """Estimasi titik puncak kepala/rambut menggunakan kombinasi landmark dahi dan mask alpha.

    Secara anatomi standar, puncak kepala berada ~35-42% tinggi wajah di atas dahi.
    Jika pengguna memiliki rambut tebal atau hijab, kita memindai kolom tengah mask alpha
    di atas dahi untuk menemukan puncak kepala aktual agar tidak terpotong.
    """
    h, w = alpha.shape[:2]
    default_top = forehead_y - 0.38 * face_height

    x_start = max(0, int(face_center_x - 0.45 * face_width))
    x_end = min(w, int(face_center_x + 0.45 * face_width))
    y_search_top = max(0, int(forehead_y - 0.85 * face_height))
    y_search_bottom = min(h, int(forehead_y))

    if x_end <= x_start or y_search_bottom <= y_search_top:
        return default_top

    strip = alpha[y_search_top:y_search_bottom, x_start:x_end]
    # Cari baris paling atas yang memiliki cukup piksel foreground (>12% lebar strip)
    fg_ratio_per_row = (strip > 128).mean(axis=1)
    fg_rows = np.where(fg_ratio_per_row > 0.12)[0]

    if len(fg_rows) == 0:
        return default_top

    detected_top = float(y_search_top + int(fg_rows[0]))
    # Batasi agar tidak terlalu ekstrem (misal noise di atas kepala)
    min_allowed = forehead_y - 0.72 * face_height
    max_allowed = forehead_y - 0.22 * face_height
    return float(np.clip(detected_top, min_allowed, max_allowed))


def adjust_foreground_tones(
    rgba_image: np.ndarray,
    brightness: float = 0.0,
    contrast: float = 0.0,
    selective_black: float = 0.0,
) -> np.ndarray:
    """Terapkan penyesuaian Kecerahan, Kontras, dan Selective Color (Blacks) khusus pada subjek.

    Diterapkan pada foreground RGBA sebelum komposit agar warna background solid tetap 100% akurat.
    - brightness: -50 s.d. +50
    - contrast: -50 s.d. +50
    - selective_black: -50 s.d. +100 (mirip Photoshop Selective Color -> Blacks -> Black,
      mempertegas area hitam seperti rambut, dasi, jas, topi tanpa menggelapkan kulit terang)
    """
    if (
        abs(brightness) < 1e-3
        and abs(contrast) < 1e-3
        and abs(selective_black) < 1e-3
    ):
        return rgba_image

    out = rgba_image.copy()
    rgb = out[:, :, :3].astype(np.float32)

    # 1. Brightness (-50..+50 -> geser sekitar -65..+65 level)
    if abs(brightness) >= 1e-3:
        rgb = rgb + (brightness * 1.3)

    # 2. Contrast (-50..+50 -> faktor kontras di sekitar titik tengah 128)
    if abs(contrast) >= 1e-3:
        factor = (100.0 + contrast) / 100.0
        rgb = (rgb - 128.0) * factor + 128.0

    rgb = np.clip(rgb, 0.0, 255.0)

    # 3. Selective Color -> Blacks (menargetkan piksel gelap berdasarkan nilai max(R,G,B))
    if abs(selective_black) >= 1e-3:
        max_channel = np.max(rgb, axis=2) / 255.0
        # Bobot area gelap: kuat pada piksel gelap (< 0.45), halus mendekati 0 pada kulit/baju terang
        dark_weight = np.clip((0.55 - max_channel) / 0.55, 0.0, 1.0) ** 1.5
        strength = selective_black / 100.0
        if strength > 0:
            # Perdalam warna hitam secara proporsional
            rgb = rgb * (1.0 - strength * 0.85 * dark_weight[:, :, None])
        else:
            # Angkat sedikit shadow jika nilai negatif
            rgb = rgb + (-strength * 45.0 * dark_weight[:, :, None])

    out[:, :, :3] = np.clip(rgb, 0.0, 255.0).astype(np.uint8)
    return out


def crop_and_composite_pasfoto(
    rgba_image: np.ndarray,
    key_points: np.ndarray,
    target_width_px: int,
    target_height_px: int,
    bg_rgb: tuple[int, int, int],
    zoom: float = 1.0,
    offset_x: float = 0.0,
    offset_y: float = 0.0,
    brightness: float = 0.0,
    contrast: float = 0.0,
    selective_black: float = 0.0,
) -> Image.Image:
    """Crop otomatis mengikuti rasio target dengan wajah di tengah dan tinggi kepala ~70-80%.

    Urutan `key_points` (6x2):
    0: left_eye, 1: right_eye, 2: forehead_top, 3: chin_bottom, 4: face_left, 5: face_right
    """
    img_h, img_w = rgba_image.shape[:2]
    alpha = rgba_image[:, :, 3]

    left_eye, right_eye, forehead, chin, face_left, face_right = key_points[:6]

    eye_center_x = 0.5 * (left_eye[0] + right_eye[0])
    face_center_x = 0.5 * (face_left[0] + face_right[0])
    # Gabungkan pusat mata dan pusat pipi agar sangat stabil di tengah
    center_x = 0.6 * eye_center_x + 0.4 * face_center_x

    face_width = max(abs(face_right[0] - face_left[0]), abs(right_eye[0] - left_eye[0]) * 2.0, 20.0)
    face_height = max(chin[1] - forehead[1], face_width * 0.9, 20.0)

    head_top_y = _estimate_hair_top_y(alpha, center_x, face_width, forehead[1], face_height)
    head_bottom_y = float(chin[1])
    head_height = max(head_bottom_y - head_top_y, face_height * 1.25)

    # Target proporsi pas foto standar studio:
    # Tinggi kepala ~58% tinggi frame (wajah tetap fokus di tengah, margin atas ~11%,
    # dan bahu/kerah baju terlihat rapi di bagian bawah).
    target_head_ratio = 0.58
    base_crop_h = head_height / target_head_ratio
    aspect_ratio = target_width_px / float(target_height_px)
    base_crop_w = base_crop_h * aspect_ratio

    # Terapkan zoom manual dari pengguna (zoom > 1 = memperbesar wajah / crop lebih rapat)
    crop_h = base_crop_h / max(zoom, 0.4)
    crop_w = base_crop_w / max(zoom, 0.4)

    # Posisi awal crop: wajah di tengah horizontal, margin atas wajar (~11% dari base_crop_h)
    top_margin = 0.11 * base_crop_h
    default_center_y = (head_top_y - top_margin) + 0.5 * base_crop_h

    # Pergeseran manual: offset_x positif menggeser wajah ke kanan (jendela crop ke kiri)
    crop_center_x = center_x - (offset_x * crop_w)
    crop_center_y = default_center_y - (offset_y * crop_h)

    x1 = int(round(crop_center_x - crop_w / 2.0))
    y1 = int(round(crop_center_y - crop_h / 2.0))
    x2 = int(round(x1 + crop_w))
    y2 = int(round(y1 + crop_h))

    crop_w_int = max(1, x2 - x1)
    crop_h_int = max(1, y2 - y1)

    # Siapkan kanvas RGBA transparan seukuran jendela crop (menangani kasus crop keluar batas foto)
    canvas = np.zeros((crop_h_int, crop_w_int, 4), dtype=np.uint8)

    src_x1 = max(0, x1)
    src_y1 = max(0, y1)
    src_x2 = min(img_w, x2)
    src_y2 = min(img_h, y2)

    if src_x2 > src_x1 and src_y2 > src_y1:
        dst_x1 = src_x1 - x1
        dst_y1 = src_y1 - y1
        dst_x2 = dst_x1 + (src_x2 - src_x1)
        dst_y2 = dst_y1 + (src_y2 - src_y1)
        canvas[dst_y1:dst_y2, dst_x1:dst_x2] = rgba_image[src_y1:src_y2, src_x1:src_x2]

    # Terapkan penyesuaian Kecerahan, Kontras, dan Selective Color (Blacks) khusus pada subjek
    canvas = adjust_foreground_tones(
        canvas,
        brightness=brightness,
        contrast=contrast,
        selective_black=selective_black,
    )

    # Komposit foreground RGBA di atas background solid warna pilihan
    fg_pil = Image.fromarray(canvas, mode="RGBA")
    bg_pil = Image.new("RGBA", fg_pil.size, (bg_rgb[0], bg_rgb[1], bg_rgb[2], 255))
    composited = Image.alpha_composite(bg_pil, fg_pil).convert("RGB")

    # Resize akhir tepat ke piksel target menggunakan LANCZOS berkualitas tinggi
    final_image = composited.resize((target_width_px, target_height_px), Image.Resampling.LANCZOS)
    return final_image
