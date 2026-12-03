import type {
  BatchDownloadResult,
  HealthStatus,
  PasFotoSettings,
  ProcessedPreviewResult,
} from "@/types/pasfoto";

const API_BASE =
  process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") || "http://localhost:8000";

function appendSettingsToForm(formData: FormData, settings: PasFotoSettings): void {
  formData.append("bg_color", settings.bgColor);
  formData.append("width_mm", String(settings.widthMm));
  formData.append("height_mm", String(settings.heightMm));
  formData.append("dpi", String(settings.dpi));
  formData.append("auto_straighten", String(settings.autoStraighten));
  formData.append("manual_angle", String(settings.manualAngle));
  formData.append("model", settings.model);
  formData.append("alpha_matting", String(settings.alphaMatting));
  formData.append("format", settings.format);
  formData.append("zoom", String(settings.zoom));
  formData.append("offset_x", String(settings.offsetX));
  formData.append("offset_y", String(settings.offsetY));
  formData.append("brightness", String(settings.brightness));
  formData.append("contrast", String(settings.contrast));
  formData.append("selective_black", String(settings.selectiveBlack));
}

async function parseErrorBlob(blob: Blob, fallback: string): Promise<string> {
  try {
    const text = await blob.text();
    const parsed = JSON.parse(text);
    if (typeof parsed?.detail === "string") {
      return parsed.detail;
    }
  } catch {
    // Abaikan jika bukan JSON
  }
  return fallback;
}

export async function fetchHealth(): Promise<HealthStatus> {
  const res = await fetch(`${API_BASE}/api/health`, { cache: "no-store" });
  if (!res.ok) {
    throw new Error("Server backend tidak merespons.");
  }
  return res.json();
}

export function processSinglePhotoApi(
  file: File,
  settings: PasFotoSettings,
  onProgress?: (percent: number, stage: string) => void
): Promise<ProcessedPreviewResult> {
  return new Promise((resolve, reject) => {
    const formData = new FormData();
    formData.append("file", file);
    appendSettingsToForm(formData, settings);

    const xhr = new XMLHttpRequest();
    xhr.open("POST", `${API_BASE}/api/process`);
    xhr.responseType = "blob";

    let processingTimer: ReturnType<typeof setInterval> | null = null;
    let simulatedProgress = 35;

    xhr.upload.onprogress = (event) => {
      if (event.lengthComputable && onProgress) {
        const uploadPct = Math.round((event.loaded / event.total) * 35);
        onProgress(uploadPct, "Mengunggah foto ke server...");
      }
    };

    xhr.upload.onload = () => {
      onProgress?.(40, "Mendeteksi wajah & menghapus background...");
      processingTimer = setInterval(() => {
        simulatedProgress = Math.min(92, simulatedProgress + 6);
        const stage =
          simulatedProgress < 65
            ? "Mendeteksi wajah & meluruskan kemiringan..."
            : simulatedProgress < 82
            ? "Menghapus background & merapikan tepi rambut..."
            : "Memotong & menanamkan metadata DPI...";
        onProgress?.(simulatedProgress, stage);
      }, 450);
    };

    xhr.onload = async () => {
      if (processingTimer) clearInterval(processingTimer);
      if (xhr.status >= 200 && xhr.status < 300) {
        onProgress?.(100, "Selesai!");
        const blob: Blob = xhr.response;
        const filename =
          xhr.getResponseHeader("X-Output-Filename") || "pasfoto.jpg";
        const widthPx = Number(xhr.getResponseHeader("X-Output-Width-Px") || 0);
        const heightPx = Number(xhr.getResponseHeader("X-Output-Height-Px") || 0);
        const dpi = Number(xhr.getResponseHeader("X-Output-Dpi") || settings.dpi);
        const detectedAngle = Number(
          xhr.getResponseHeader("X-Detected-Angle") || 0
        );
        const appliedAngle = Number(
          xhr.getResponseHeader("X-Applied-Angle") || 0
        );

        resolve({
          blob,
          url: URL.createObjectURL(blob),
          filename,
          widthPx,
          heightPx,
          dpi,
          detectedAngle,
          appliedAngle,
        });
      } else {
        const msg = await parseErrorBlob(
          xhr.response,
          `Gagal memproses foto (HTTP ${xhr.status}).`
        );
        reject(new Error(msg));
      }
    };

    xhr.onerror = () => {
      if (processingTimer) clearInterval(processingTimer);
      reject(
        new Error(
          "Tidak dapat terhubung ke server pemrosesan. Pastikan backend berjalan."
        )
      );
    };

    xhr.send(formData);
  });
}

export function processBatchPhotosApi(
  files: File[],
  settings: PasFotoSettings,
  onProgress?: (percent: number, stage: string) => void
): Promise<BatchDownloadResult> {
  return new Promise((resolve, reject) => {
    const formData = new FormData();
    files.forEach((f) => formData.append("files", f));
    appendSettingsToForm(formData, settings);

    const xhr = new XMLHttpRequest();
    xhr.open("POST", `${API_BASE}/api/process-batch`);
    xhr.responseType = "blob";

    let processingTimer: ReturnType<typeof setInterval> | null = null;
    let simulatedProgress = 30;

    xhr.upload.onprogress = (event) => {
      if (event.lengthComputable && onProgress) {
        const uploadPct = Math.round((event.loaded / event.total) * 30);
        onProgress(uploadPct, `Mengunggah ${files.length} foto...`);
      }
    };

    xhr.upload.onload = () => {
      onProgress?.(35, `Memproses ${files.length} foto secara otomatis...`);
      processingTimer = setInterval(() => {
        simulatedProgress = Math.min(94, simulatedProgress + 4);
        onProgress?.(
          simulatedProgress,
          `Memproses batch (${files.length} foto) & membuat arsip ZIP...`
        );
      }, 700);
    };

    xhr.onload = async () => {
      if (processingTimer) clearInterval(processingTimer);
      if (xhr.status >= 200 && xhr.status < 300) {
        onProgress?.(100, "Arsip ZIP siap diunduh!");
        const blob: Blob = xhr.response;
        const filename =
          xhr.getResponseHeader("X-Output-Filename") || "pasfoto_batch.zip";
        const successCount = Number(
          xhr.getResponseHeader("X-Batch-Success") || files.length
        );
        const failedCount = Number(
          xhr.getResponseHeader("X-Batch-Failed") || 0
        );
        resolve({ blob, filename, successCount, failedCount });
      } else {
        const msg = await parseErrorBlob(
          xhr.response,
          `Gagal memproses batch foto (HTTP ${xhr.status}).`
        );
        reject(new Error(msg));
      }
    };

    xhr.onerror = () => {
      if (processingTimer) clearInterval(processingTimer);
      reject(
        new Error(
          "Tidak dapat terhubung ke server pemrosesan. Pastikan backend berjalan."
        )
      );
    };

    xhr.send(formData);
  });
}
