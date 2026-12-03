export type RembgModel = "birefnet-portrait" | "isnet-general-use";
export type OutputFormat = "jpg" | "png";
export type SizeUnit = "cm" | "mm";
export type StepKey = 1 | 2 | 3;

export interface UploadedPhoto {
  id: string;
  file: File;
  previewUrl: string;
}

export interface PasFotoSettings {
  bgColor: string;
  widthMm: number;
  heightMm: number;
  dpi: number;
  unit: SizeUnit;
  autoStraighten: boolean;
  manualAngle: number;
  model: RembgModel;
  alphaMatting: boolean;
  format: OutputFormat;
  zoom: number;
  offsetX: number;
  offsetY: number;
  brightness: number;
  contrast: number;
  selectiveBlack: number;
}

export interface ProcessedPreviewResult {
  blob: Blob;
  url: string;
  filename: string;
  widthPx: number;
  heightPx: number;
  dpi: number;
  detectedAngle: number;
  appliedAngle: number;
}

export type PhotoQueueStatus = "queued" | "processing" | "done" | "error";

export interface PhotoProcessState {
  status: PhotoQueueStatus;
  result?: ProcessedPreviewResult;
  error?: string;
}

export interface BatchDownloadResult {
  blob: Blob;
  filename: string;
  successCount: number;
  failedCount: number;
}

export interface HealthStatus {
  status: string;
  version: string;
  execution_providers: string[];
  gpu_available: boolean;
  cached_models: Record<string, boolean>;
}
