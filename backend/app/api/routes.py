"""Definisi endpoint REST API: /api/health, /api/process, dan /api/process-batch."""

from __future__ import annotations

import asyncio
import uuid
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, File, Form, UploadFile
from fastapi.responses import FileResponse, Response

from app.config import get_settings
from app.core.bg_remover import get_onnx_providers
from app.core.pipeline import process_single_photo
from app.schemas import HealthResponse, OutputFormat, ProcessOptions, RembgModel
from app.utils.errors import InvalidFileError, PasFotoError
from app.utils.files import (
    format_cm_label,
    normalize_hex_for_filename,
    safe_remove_file,
    validate_upload_metadata,
)

router = APIRouter(prefix="/api", tags=["PasFoto"])

_settings = get_settings()
_executor = ThreadPoolExecutor(max_workers=_settings.max_workers)


def _check_cached_models() -> dict[str, bool]:
    settings = get_settings()
    rembg_dir = settings.rembg_cache_path
    return {
        "birefnet-portrait": any(rembg_dir.glob("*birefnet*portrait*.onnx")) if rembg_dir.exists() else False,
        "isnet-general-use": any(rembg_dir.glob("*isnet-general-use*.onnx")) if rembg_dir.exists() else False,
        "mediapipe-face-landmarker": settings.face_landmarker_model_path.exists(),
    }


@router.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    """Cek kesehatan server, ketersediaan GPU, dan status cache model."""
    settings = get_settings()
    providers = get_onnx_providers()
    return HealthResponse(
        status="ok",
        version=settings.app_version,
        execution_providers=providers,
        gpu_available="CUDAExecutionProvider" in providers,
        cached_models=_check_cached_models(),
    )


@router.post("/process")
async def process_photo(
    file: Annotated[UploadFile, File(description="File foto (JPG/PNG/WEBP, maks 15 MB)")],
    bg_color: Annotated[str, Form()] = "#AE0101",
    width_mm: Annotated[float, Form()] = 30.0,
    height_mm: Annotated[float, Form()] = 40.0,
    dpi: Annotated[int, Form()] = 300,
    auto_straighten: Annotated[bool, Form()] = True,
    manual_angle: Annotated[float, Form()] = 0.0,
    model: Annotated[RembgModel, Form()] = RembgModel.BIREFNET_PORTRAIT,
    alpha_matting: Annotated[bool, Form()] = True,
    format: Annotated[OutputFormat, Form()] = OutputFormat.JPG,
    zoom: Annotated[float, Form()] = 1.0,
    offset_x: Annotated[float, Form()] = 0.0,
    offset_y: Annotated[float, Form()] = 0.0,
    brightness: Annotated[float, Form()] = 0.0,
    contrast: Annotated[float, Form()] = 0.0,
    selective_black: Annotated[float, Form()] = 0.0,
) -> Response:
    """Proses satu foto menjadi pas foto sesuai pengaturan dan kembalikan file gambar."""
    settings = get_settings()
    raw_bytes = await file.read()
    await file.close()

    validate_upload_metadata(
        filename=file.filename,
        content_type=file.content_type,
        file_size_bytes=len(raw_bytes),
        max_file_size_bytes=settings.max_file_size_bytes,
    )

    try:
        options = ProcessOptions(
            bg_color=bg_color,
            width_mm=width_mm,
            height_mm=height_mm,
            dpi=dpi,
            auto_straighten=auto_straighten,
            manual_angle=manual_angle,
            model=model,
            alpha_matting=alpha_matting,
            format=format,
            zoom=zoom,
            offset_x=offset_x,
            offset_y=offset_y,
            brightness=brightness,
            contrast=contrast,
            selective_black=selective_black,
        )
    except ValueError as exc:
        raise InvalidFileError(f"Parameter pengaturan tidak valid: {exc}") from exc

    loop = asyncio.get_running_loop()
    result = await loop.run_in_executor(
        _executor,
        process_single_photo,
        raw_bytes,
        options,
        None,
        file.filename,
    )

    headers = {
        "Content-Disposition": f'attachment; filename="{result.filename}"',
        "X-Output-Filename": result.filename,
        "X-Output-Width-Px": str(result.width_px),
        "X-Output-Height-Px": str(result.height_px),
        "X-Output-Dpi": str(result.dpi),
        "X-Detected-Angle": str(result.detected_angle_deg),
        "X-Applied-Angle": str(result.applied_angle_deg),
    }
    return Response(content=result.image_bytes, media_type=result.content_type, headers=headers)


@router.post("/process-batch")
async def process_batch_photos(
    background_tasks: BackgroundTasks,
    files: Annotated[list[UploadFile], File(description="Daftar file foto untuk diproses batch")],
    bg_color: Annotated[str, Form()] = "#AE0101",
    width_mm: Annotated[float, Form()] = 30.0,
    height_mm: Annotated[float, Form()] = 40.0,
    dpi: Annotated[int, Form()] = 300,
    auto_straighten: Annotated[bool, Form()] = True,
    manual_angle: Annotated[float, Form()] = 0.0,
    model: Annotated[RembgModel, Form()] = RembgModel.BIREFNET_PORTRAIT,
    alpha_matting: Annotated[bool, Form()] = True,
    format: Annotated[OutputFormat, Form()] = OutputFormat.JPG,
    zoom: Annotated[float, Form()] = 1.0,
    offset_x: Annotated[float, Form()] = 0.0,
    offset_y: Annotated[float, Form()] = 0.0,
    brightness: Annotated[float, Form()] = 0.0,
    contrast: Annotated[float, Form()] = 0.0,
    selective_black: Annotated[float, Form()] = 0.0,
) -> FileResponse:
    """Proses banyak foto sekaligus dan kembalikan satu file ZIP berisi seluruh hasil."""
    settings = get_settings()
    if not files:
        raise InvalidFileError("Silakan unggah minimal satu foto untuk diproses.")
    if len(files) > settings.max_batch_files:
        raise InvalidFileError(
            f"Maksimal {settings.max_batch_files} foto dalam satu kali proses batch."
        )

    try:
        options = ProcessOptions(
            bg_color=bg_color,
            width_mm=width_mm,
            height_mm=height_mm,
            dpi=dpi,
            auto_straighten=auto_straighten,
            manual_angle=manual_angle,
            model=model,
            alpha_matting=alpha_matting,
            format=format,
            zoom=zoom,
            offset_x=offset_x,
            offset_y=offset_y,
            brightness=brightness,
            contrast=contrast,
            selective_black=selective_black,
        )
    except ValueError as exc:
        raise InvalidFileError(f"Parameter pengaturan tidak valid: {exc}") from exc

    settings.temp_path.mkdir(parents=True, exist_ok=True)
    zip_path: Path = settings.temp_path / f"batch_{uuid.uuid4().hex}.zip"
    loop = asyncio.get_running_loop()

    success_count = 0
    errors_log: list[str] = []
    used_names: dict[str, int] = {}

    try:
        with zipfile.ZipFile(zip_path, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
            for idx, upload in enumerate(files, start=1):
                original_name = upload.filename or f"foto_{idx}"
                try:
                    raw_bytes = await upload.read()
                    await upload.close()
                    validate_upload_metadata(
                        filename=upload.filename,
                        content_type=upload.content_type,
                        file_size_bytes=len(raw_bytes),
                        max_file_size_bytes=settings.max_file_size_bytes,
                    )
                    result = await loop.run_in_executor(
                        _executor,
                        process_single_photo,
                        raw_bytes,
                        options,
                        idx,
                        upload.filename,
                    )
                    out_name = result.filename
                    key_lower = out_name.lower()
                    if key_lower in used_names:
                        used_names[key_lower] += 1
                        p = Path(out_name)
                        out_name = f"{p.stem}_{used_names[key_lower]:02d}{p.suffix}"
                    else:
                        used_names[key_lower] = 1

                    zf.writestr(out_name, result.image_bytes)
                    success_count += 1
                except PasFotoError as exc:
                    errors_log.append(f"- {original_name}: {exc.message}")
                except Exception as exc:
                    errors_log.append(f"- {original_name}: Terjadi kesalahan saat memproses ({exc})")

            if errors_log:
                report_text = (
                    "Laporan Pemrosesan Batch Pas Foto\n"
                    f"Berhasil: {success_count} foto\n"
                    f"Gagal   : {len(errors_log)} foto\n\n"
                    "Detail foto yang gagal diproses:\n"
                    + "\n".join(errors_log)
                    + "\n"
                )
                zf.writestr("laporan_gagal.txt", report_text.encode("utf-8"))

        if success_count == 0:
            safe_remove_file(zip_path)
            detail = "; ".join(errors_log[:3])
            raise InvalidFileError(f"Semua foto gagal diproses. Detail: {detail}")
    except Exception:
        safe_remove_file(zip_path)
        raise

    # Hapus file ZIP sementara segera setelah selesai dikirim ke pengguna (privasi)
    background_tasks.add_task(safe_remove_file, zip_path)

    w_label = format_cm_label(options.width_mm)
    h_label = format_cm_label(options.height_mm)
    color_label = normalize_hex_for_filename(options.bg_color)
    zip_download_name = f"pasfoto_batch_{w_label}x{h_label}cm_{color_label}.zip"

    return FileResponse(
        path=zip_path,
        media_type="application/zip",
        filename=zip_download_name,
        headers={
            "X-Batch-Success": str(success_count),
            "X-Batch-Failed": str(len(errors_log)),
            "X-Output-Filename": zip_download_name,
        },
    )
