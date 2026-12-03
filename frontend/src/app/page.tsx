"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { DownloadStep } from "@/components/DownloadStep";
import { EditorStep } from "@/components/EditorStep";
import { Header } from "@/components/Header";
import { StepIndicator } from "@/components/StepIndicator";
import { UploadStep } from "@/components/UploadStep";
import { processBatchPhotosApi, processSinglePhotoApi } from "@/lib/api";
import type {
  BatchDownloadResult,
  OutputFormat,
  PasFotoSettings,
  PhotoProcessState,
  ProcessedPreviewResult,
  StepKey,
  UploadedPhoto,
} from "@/types/pasfoto";

const MAX_FILE_BYTES = 15 * 1024 * 1024; // 15 MB
const ALLOWED_TYPES = new Set(["image/jpeg", "image/png", "image/webp"]);
const ALLOWED_EXT = /\.(jpe?g|png|webp)$/i;

const DEFAULT_SETTINGS: PasFotoSettings = {
  bgColor: "#AE0101",
  widthMm: 30,
  heightMm: 40,
  dpi: 300,
  unit: "cm",
  autoStraighten: true,
  manualAngle: 0,
  model: "birefnet-portrait",
  alphaMatting: true,
  format: "jpg",
  zoom: 1.0,
  offsetX: 0,
  offsetY: 0,
  brightness: 0,
  contrast: 0,
  selectiveBlack: 0,
};

function triggerBlobDownload(blob: Blob, filename: string): void {
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1500);
}

export default function HomePage() {
  const [step, setStep] = useState<StepKey>(1);
  const [photos, setPhotos] = useState<UploadedPhoto[]>([]);
  const [photoStates, setPhotoStates] = useState<Record<string, PhotoProcessState>>({});
  const [activePhotoIndex, setActivePhotoIndex] = useState(0);
  const [settings, setSettings] = useState<PasFotoSettings>(DEFAULT_SETTINGS);

  const [batchResult, setBatchResult] = useState<BatchDownloadResult | null>(null);
  const [isProcessing, setIsProcessing] = useState(false);
  const [progress, setProgress] = useState(0);
  const [progressStage, setProgressStage] = useState("");
  const [error, setError] = useState<string | null>(null);

  const photosRef = useRef<UploadedPhoto[]>([]);
  const photoStatesRef = useRef<Record<string, PhotoProcessState>>({});
  const settingsRef = useRef<PasFotoSettings>(DEFAULT_SETTINGS);
  const queueRunningRef = useRef(false);

  photosRef.current = photos;
  photoStatesRef.current = photoStates;
  settingsRef.current = settings;

  const activePhoto = photos[activePhotoIndex] || photos[0] || null;
  const activeState = activePhoto ? photoStates[activePhoto.id] : undefined;
  const activePreview: ProcessedPreviewResult | null = activeState?.result || null;
  const activeError: string | null = error || activeState?.error || null;

  const processOnePhoto = useCallback(
    async (
      photo: UploadedPhoto,
      customSettings?: PasFotoSettings,
      queueLabel?: string
    ): Promise<ProcessedPreviewResult | null> => {
      const usedSettings = customSettings || settingsRef.current;

      setPhotoStates((prev) => ({
        ...prev,
        [photo.id]: { ...prev[photo.id], status: "processing", error: undefined },
      }));
      setIsProcessing(true);
      setError(null);
      setProgress(5);
      setProgressStage(queueLabel ? `${queueLabel} — Menyiapkan foto...` : "Menyiapkan foto...");

      try {
        const result = await processSinglePhotoApi(
          photo.file,
          usedSettings,
          (pct, stage) => {
            setProgress(pct);
            setProgressStage(queueLabel ? `${queueLabel} — ${stage}` : stage);
          }
        );

        setPhotoStates((prev) => {
          const oldUrl = prev[photo.id]?.result?.url;
          if (oldUrl && oldUrl !== result.url) {
            URL.revokeObjectURL(oldUrl);
          }
          return {
            ...prev,
            [photo.id]: { status: "done", result, error: undefined },
          };
        });
        return result;
      } catch (err) {
        const msg =
          err instanceof Error ? err.message : "Terjadi kesalahan saat memproses foto.";
        setPhotoStates((prev) => ({
          ...prev,
          [photo.id]: { ...prev[photo.id], status: "error", error: msg },
        }));
        return null;
      } finally {
        setIsProcessing(false);
      }
    },
    []
  );

  // Worker antrean otomatis: memproses semua foto berstatus "queued" secara berurutan 1 -> 2 -> 3 ...
  const drainSequentialQueue = useCallback(async () => {
    if (queueRunningRef.current) return;
    queueRunningRef.current = true;

    try {
      while (true) {
        const currentPhotos = photosRef.current;
        const currentStates = photoStatesRef.current;
        const nextIdx = currentPhotos.findIndex(
          (p) => (currentStates[p.id]?.status || "queued") === "queued"
        );
        if (nextIdx === -1) break;

        const targetPhoto = currentPhotos[nextIdx];
        const label =
          currentPhotos.length > 1
            ? `Foto ${nextIdx + 1}/${currentPhotos.length}`
            : undefined;
        await processOnePhoto(targetPhoto, settingsRef.current, label);
      }
    } finally {
      queueRunningRef.current = false;
    }
  }, [processOnePhoto]);

  // Trigger antrean otomatis setiap kali ada foto baru masuk dengan status "queued"
  useEffect(() => {
    const hasQueued = photos.some(
      (p) => (photoStates[p.id]?.status || "queued") === "queued"
    );
    if (hasQueued && !queueRunningRef.current) {
      void drainSequentialQueue();
    }
  }, [photos, photoStates, drainSequentialQueue]);

  const handleAddFiles = (incoming: File[]): string[] => {
    const errors: string[] = [];
    const valid: UploadedPhoto[] = [];

    for (const file of incoming) {
      if (file.size > MAX_FILE_BYTES) {
        errors.push(`${file.name}: ukuran melebihi batas maksimal 15 MB.`);
        continue;
      }
      if (!ALLOWED_TYPES.has(file.type) && !ALLOWED_EXT.test(file.name)) {
        errors.push(`${file.name}: format tidak didukung (gunakan JPG, PNG, atau WEBP).`);
        continue;
      }
      valid.push({
        id: `${file.name}-${file.size}-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`,
        file,
        previewUrl: URL.createObjectURL(file),
      });
    }

    if (valid.length > 0) {
      setPhotos((prev) => [...prev, ...valid]);
      setPhotoStates((prev) => {
        const next = { ...prev };
        for (const item of valid) {
          next[item.id] = { status: "queued" };
        }
        return next;
      });
      setBatchResult(null);
      setError(null);
      // Langsung masuk ke Step 2 dan memproses semua foto secara berurutan otomatis
      setStep(2);
    }
    return errors;
  };

  const handleRemovePhoto = (id: string) => {
    setPhotos((prev) => {
      const target = prev.find((p) => p.id === id);
      if (target) URL.revokeObjectURL(target.previewUrl);
      const next = prev.filter((p) => p.id !== id);
      if (activePhotoIndex >= next.length) {
        setActivePhotoIndex(Math.max(0, next.length - 1));
      }
      return next;
    });
    setPhotoStates((prev) => {
      const copy = { ...prev };
      const oldUrl = copy[id]?.result?.url;
      if (oldUrl) URL.revokeObjectURL(oldUrl);
      delete copy[id];
      return copy;
    });
    setBatchResult(null);
  };

  const handleClearAll = () => {
    photos.forEach((p) => URL.revokeObjectURL(p.previewUrl));
    Object.values(photoStates).forEach((st) => {
      if (st.result?.url) URL.revokeObjectURL(st.result.url);
    });
    setPhotos([]);
    setPhotoStates({});
    setActivePhotoIndex(0);
    setBatchResult(null);
    setError(null);
  };

  const handleSelectPhotoIndex = (idx: number) => {
    setActivePhotoIndex(idx);
    setError(null);
  };

  const handleChangeSettings = (patch: Partial<PasFotoSettings>) => {
    setSettings((prev) => ({ ...prev, ...patch }));
    setBatchResult(null);
  };

  const handleChangeFormat = (format: OutputFormat) => {
    setSettings((prev) => ({ ...prev, format }));
    setBatchResult(null);
  };

  // Live auto-update foto aktif saat warna, ukuran, DPI, zoom, geser, kecerahan, kontras, selective black diubah
  useEffect(() => {
    if (
      step !== 2 ||
      !activePhoto ||
      activeState?.status !== "done" ||
      queueRunningRef.current
    ) {
      return;
    }

    const timer = setTimeout(() => {
      void processOnePhoto(activePhoto, settings);
    }, 250);

    return () => clearTimeout(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [
    settings.bgColor,
    settings.widthMm,
    settings.heightMm,
    settings.dpi,
    settings.autoStraighten,
    settings.manualAngle,
    settings.zoom,
    settings.offsetX,
    settings.offsetY,
    settings.brightness,
    settings.contrast,
    settings.selectiveBlack,
  ]);

  const handleRunActivePreview = () => {
    if (!activePhoto) return;
    void processOnePhoto(activePhoto, settings);
  };

  const handleDownloadSingle = async () => {
    if (!activePhoto) return;
    const fresh = await processOnePhoto(activePhoto, settings);
    if (fresh) {
      triggerBlobDownload(fresh.blob, fresh.filename);
    }
  };

  const handleDownloadBatchZip = async () => {
    if (photos.length === 0) return;
    setIsProcessing(true);
    setError(null);
    setProgress(5);
    setProgressStage("Menyiapkan arsip ZIP batch...");

    try {
      const result = await processBatchPhotosApi(
        photos.map((p) => p.file),
        settings,
        (pct, stage) => {
          setProgress(pct);
          setProgressStage(stage);
        }
      );
      setBatchResult(result);
      triggerBlobDownload(result.blob, result.filename);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Gagal memproses batch foto."
      );
    } finally {
      setIsProcessing(false);
    }
  };

  const handleStartOver = () => {
    handleClearAll();
    setSettings(DEFAULT_SETTINGS);
    setStep(1);
  };

  return (
    <div className="flex min-h-screen flex-col">
      <Header />

      <main className="mx-auto w-full max-w-6xl flex-1 space-y-6 px-4 py-6 sm:px-6 sm:py-8">
        <StepIndicator
          currentStep={step}
          canNavigateToStep={(target) => {
            if (target === 1) return true;
            return photos.length > 0;
          }}
          onSelectStep={(target) => setStep(target)}
        />

        {step === 1 && (
          <UploadStep
            photos={photos}
            onAddFiles={handleAddFiles}
            onRemovePhoto={handleRemovePhoto}
            onClearAll={handleClearAll}
            onNext={() => setStep(2)}
          />
        )}

        {step === 2 && (
          <EditorStep
            photos={photos}
            photoStates={photoStates}
            activePhotoIndex={activePhotoIndex}
            onSelectPhotoIndex={handleSelectPhotoIndex}
            settings={settings}
            onChangeSettings={handleChangeSettings}
            preview={activePreview}
            isProcessing={isProcessing}
            progress={progress}
            progressStage={progressStage}
            error={activeError}
            onRunPreview={handleRunActivePreview}
            onBack={() => setStep(1)}
            onNext={() => setStep(3)}
          />
        )}

        {step === 3 && (
          <DownloadStep
            photos={photos}
            settings={settings}
            onChangeFormat={handleChangeFormat}
            preview={activePreview}
            batchResult={batchResult}
            isProcessing={isProcessing}
            progress={progress}
            progressStage={progressStage}
            error={activeError}
            onDownloadSingle={handleDownloadSingle}
            onDownloadBatchZip={handleDownloadBatchZip}
            onBackToEdit={() => setStep(2)}
            onStartOver={handleStartOver}
          />
        )}
      </main>

      <footer className="border-t border-slate-200 py-4 text-center text-xs text-slate-500 dark:border-slate-800 dark:text-slate-400">
        PasFoto Studio — Semua pemrosesan berjalan di server Anda sendiri. File sementara dihapus otomatis maks. 1 jam.
      </footer>
    </div>
  );
}
