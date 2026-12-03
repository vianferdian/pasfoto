"""Entrypoint aplikasi FastAPI dengan CORS, exception handler, dan pembersihan temp otomatis."""

from __future__ import annotations

import asyncio
import contextlib
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import router as api_router
from app.config import get_settings
from app.utils.errors import PasFotoError
from app.utils.files import cleanup_expired_temp_files

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


async def _temp_cleanup_loop() -> None:
    """Tugas latar belakang periodik untuk menghapus file sementara berusia > 1 jam."""
    settings = get_settings()
    while True:
        try:
            deleted = cleanup_expired_temp_files(settings.temp_path, settings.temp_file_ttl_seconds)
            if deleted > 0:
                logger.info("Pembersihan otomatis menghapus %d file sementara kadaluarsa.", deleted)
        except Exception as exc:
            logger.warning("Kesalahan saat pembersihan file sementara: %s", exc)
        await asyncio.sleep(settings.cleanup_interval_seconds)


@asynccontextmanager
async def lifespan(_: FastAPI):
    settings = get_settings()
    settings.temp_path.mkdir(parents=True, exist_ok=True)
    settings.rembg_cache_path.mkdir(parents=True, exist_ok=True)
    cleanup_expired_temp_files(settings.temp_path, settings.temp_file_ttl_seconds)

    cleanup_task = asyncio.create_task(_temp_cleanup_loop())
    logger.info("%s v%s siap melayani permintaan.", settings.app_name, settings.app_version)
    try:
        yield
    finally:
        cleanup_task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await cleanup_task


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=[
            "Content-Disposition",
            "X-Output-Filename",
            "X-Output-Width-Px",
            "X-Output-Height-Px",
            "X-Output-Dpi",
            "X-Detected-Angle",
            "X-Applied-Angle",
            "X-Batch-Success",
            "X-Batch-Failed",
        ],
    )

    @app.exception_handler(PasFotoError)
    async def pasfoto_error_handler(_: Request, exc: PasFotoError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.message, "code": exc.code},
        )

    @app.exception_handler(Exception)
    async def generic_error_handler(_: Request, exc: Exception) -> JSONResponse:
        logger.exception("Kesalahan tidak terduga pada server: %s", exc)
        return JSONResponse(
            status_code=500,
            content={
                "detail": "Terjadi kesalahan internal pada server saat memproses foto. Silakan coba lagi.",
                "code": "INTERNAL_SERVER_ERROR",
            },
        )

    app.include_router(api_router)
    return app


app = create_app()
