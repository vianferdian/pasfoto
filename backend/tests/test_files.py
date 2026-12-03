"""Unit test untuk utilitas warna HEX, penamaan file output, dan validasi upload."""

import pytest

from app.utils.errors import InvalidFileError
from app.utils.files import (
    build_filename_from_original,
    build_output_filename,
    parse_hex_color,
    validate_upload_metadata,
)


def test_parse_hex_color_valid() -> None:
    assert parse_hex_color("#DC143C") == (220, 20, 60)
    assert parse_hex_color("0000ff") == (0, 0, 255)
    assert parse_hex_color(" #FFFFFF ") == (255, 255, 255)


def test_parse_hex_color_invalid() -> None:
    with pytest.raises(InvalidFileError):
        parse_hex_color("#FFF")
    with pytest.raises(InvalidFileError):
        parse_hex_color("merah")


def test_build_output_filename() -> None:
    assert build_output_filename(30, 40, "#DC143C", "jpg") == "pasfoto_3x4cm_DC143C.jpg"
    assert build_output_filename(40, 60, "#0000ff", "png") == "pasfoto_4x6cm_0000FF.png"
    assert build_output_filename(35, 45, "#FFFFFF", "jpeg") == "pasfoto_3.5x4.5cm_FFFFFF.jpg"
    assert build_output_filename(30, 40, "#FF0000", "jpg", prefix_index=2) == "pasfoto_3x4cm_FF0000_02.jpg"


def test_build_filename_from_original() -> None:
    assert build_filename_from_original("Budi_Santoso.png", "jpg", "fallback.jpg") == "Budi_Santoso.jpg"
    assert build_filename_from_original("IMG_20260101.jpeg", "png", "fallback.png") == "IMG_20260101.png"
    assert build_filename_from_original(None, "jpg", "fallback.jpg") == "fallback.jpg"


def test_validate_upload_metadata() -> None:
    max_bytes = 15 * 1024 * 1024
    # Valid
    validate_upload_metadata("foto.jpg", "image/jpeg", 1024, max_bytes)
    validate_upload_metadata("foto.webp", "image/webp", max_bytes, max_bytes)

    # Terlalu besar
    with pytest.raises(InvalidFileError):
        validate_upload_metadata("besar.jpg", "image/jpeg", max_bytes + 1, max_bytes)

    # Format salah
    with pytest.raises(InvalidFileError):
        validate_upload_metadata("dokumen.pdf", "application/pdf", 1024, max_bytes)
