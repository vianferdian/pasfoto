"""Definisi exception kustom dengan pesan error Bahasa Indonesia yang jelas."""


class PasFotoError(Exception):
    """Base exception untuk seluruh error domain aplikasi Pas Foto."""

    def __init__(self, message: str, status_code: int = 400, code: str = "PASFOTO_ERROR") -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code


class InvalidFileError(PasFotoError):
    """Error saat file tidak valid, terlalu besar, atau format tidak didukung."""

    def __init__(self, message: str) -> None:
        super().__init__(message=message, status_code=400, code="INVALID_FILE")


class FaceDetectionError(PasFotoError):
    """Error saat wajah tidak terdeteksi atau terdeteksi lebih dari satu wajah."""

    def __init__(self, message: str, code: str = "FACE_DETECTION_ERROR") -> None:
        super().__init__(message=message, status_code=422, code=code)


class ProcessingError(PasFotoError):
    """Error internal saat pemrosesan gambar berlangsung."""

    def __init__(self, message: str) -> None:
        super().__init__(message=message, status_code=500, code="PROCESSING_ERROR")
