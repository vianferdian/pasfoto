"use client";

import {
  AlertCircle,
  ArrowLeft,
  ArrowRight,
  CheckCircle2,
  Clock,
  Loader2,
  RefreshCw,
} from "lucide-react";
import { BeforeAfterSlider } from "@/components/BeforeAfterSlider";
import { ControlPanel } from "@/components/ControlPanel";
import { ProgressBar } from "@/components/ProgressBar";
import type {
  PasFotoSettings,
  PhotoProcessState,
  ProcessedPreviewResult,
  UploadedPhoto,
} from "@/types/pasfoto";

interface EditorStepProps {
  photos: UploadedPhoto[];
  photoStates: Record<string, PhotoProcessState>;
  activePhotoIndex: number;
  onSelectPhotoIndex: (idx: number) => void;
  settings: PasFotoSettings;
  onChangeSettings: (next: Partial<PasFotoSettings>) => void;
  preview: ProcessedPreviewResult | null;
  isProcessing: boolean;
  progress: number;
  progressStage: string;
  error: string | null;
  onRunPreview: () => void;
  onBack: () => void;
  onNext: () => void;
}

export function EditorStep({
  photos,
  photoStates,
  activePhotoIndex,
  onSelectPhotoIndex,
  settings,
  onChangeSettings,
  preview,
  isProcessing,
  progress,
  progressStage,
  error,
  onRunPreview,
  onBack,
  onNext,
}: EditorStepProps) {
  const activePhoto = photos[activePhotoIndex] || photos[0];
  const aspectRatio = settings.widthMm / Math.max(settings.heightMm, 1);

  const doneCount = photos.filter((p) => photoStates[p.id]?.status === "done").length;
  const errorCount = photos.filter((p) => photoStates[p.id]?.status === "error").length;
  const completedCount = doneCount + errorCount;
  const queueActive = photos.some(
    (p) =>
      photoStates[p.id]?.status === "queued" ||
      photoStates[p.id]?.status === "processing"
  );

  return (
    <section className="grid grid-cols-1 gap-6 lg:grid-cols-12">
      {/* Kolom Kiri: Preview & Info */}
      <div className="space-y-4 lg:col-span-5">
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-sm font-bold text-slate-900 dark:text-white">
              Preview Sebelum & Sesudah
            </h2>
            {preview && (
              <span className="rounded-md bg-emerald-50 px-2 py-0.5 font-mono text-[11px] font-semibold text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-300">
                {preview.widthPx}×{preview.heightPx} px
              </span>
            )}
          </div>

          {activePhoto && (
            <BeforeAfterSlider
              beforeUrl={activePhoto.previewUrl}
              afterUrl={preview?.url || null}
              aspectRatio={aspectRatio}
              isProcessing={isProcessing}
            />
          )}

          {isProcessing && (
            <div className="mt-4">
              <ProgressBar percent={progress} label={progressStage} />
            </div>
          )}

          {error && (
            <div className="mt-4 flex items-start gap-2 rounded-xl border border-rose-200 bg-rose-50 p-3 text-xs text-rose-800 dark:border-rose-900/60 dark:bg-rose-950/40 dark:text-rose-200">
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          {preview && !isProcessing && (
            <div className="mt-4 grid grid-cols-2 gap-2 rounded-xl bg-slate-50 p-3 text-xs dark:bg-slate-800/60">
              <div>
                <span className="text-slate-500 dark:text-slate-400">Kemiringan Terdeteksi</span>
                <p className="font-mono font-semibold text-slate-900 dark:text-white">
                  {preview.detectedAngle.toFixed(1)}°
                </p>
              </div>
              <div>
                <span className="text-slate-500 dark:text-slate-400">Koreksi Diterapkan</span>
                <p className="font-mono font-semibold text-slate-900 dark:text-white">
                  {preview.appliedAngle.toFixed(1)}°
                </p>
              </div>
            </div>
          )}

          {/* Pilihan foto & status antrean otomatis jika mode batch */}
          {photos.length > 1 && (
            <div className="mt-4 space-y-2.5 border-t border-slate-200 pt-4 dark:border-slate-800">
              <div className="flex items-center justify-between text-xs">
                <p className="font-semibold text-slate-700 dark:text-slate-200">
                  Antrean Otomatis ({completedCount}/{photos.length} foto)
                </p>
                <span className="text-[11px] text-slate-500 dark:text-slate-400">
                  {queueActive
                    ? "Memproses berurutan..."
                    : `${doneCount} berhasil${errorCount > 0 ? `, ${errorCount} gagal` : ""}`}
                </span>
              </div>

              <div className="flex gap-2 overflow-x-auto pb-1">
                {photos.map((p, idx) => {
                  const st = photoStates[p.id];
                  const status = st?.status || "queued";
                  const thumbSrc = st?.result?.url || p.previewUrl;

                  return (
                    <button
                      key={p.id}
                      type="button"
                      onClick={() => onSelectPhotoIndex(idx)}
                      title={`${p.file.name} (${status})`}
                      className={`relative h-16 w-12 shrink-0 overflow-hidden rounded-lg border-2 transition ${
                        idx === activePhotoIndex
                          ? "border-rose-600 ring-2 ring-rose-500/30"
                          : "border-slate-200 opacity-80 hover:opacity-100 dark:border-slate-700"
                      }`}
                    >
                      <img
                        src={thumbSrc}
                        alt={p.file.name}
                        className="h-full w-full object-cover"
                      />
                      <span className="absolute bottom-0.5 right-0.5 flex h-4 w-4 items-center justify-center rounded-full bg-slate-900/80 text-white shadow">
                        {status === "done" && (
                          <CheckCircle2 className="h-3 w-3 text-emerald-400" />
                        )}
                        {status === "processing" && (
                          <Loader2 className="h-3 w-3 animate-spin text-rose-400" />
                        )}
                        {status === "queued" && (
                          <Clock className="h-3 w-3 text-slate-300" />
                        )}
                        {status === "error" && (
                          <AlertCircle className="h-3 w-3 text-rose-500" />
                        )}
                      </span>
                    </button>
                  );
                })}
              </div>
            </div>
          )}

          <div className="mt-4">
            <button
              type="button"
              disabled={isProcessing}
              onClick={onRunPreview}
              className="flex w-full items-center justify-center gap-2 rounded-xl bg-slate-900 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-slate-800 disabled:opacity-50 dark:bg-rose-600 dark:hover:bg-rose-700"
            >
              <RefreshCw className={`h-4 w-4 ${isProcessing ? "animate-spin" : ""}`} />
              <span>{preview ? "Perbarui Preview" : "Proses Preview"}</span>
            </button>
          </div>
        </div>
      </div>

      {/* Kolom Kanan: Panel Pengaturan */}
      <div className="space-y-4 lg:col-span-7">
        <ControlPanel settings={settings} onChange={onChangeSettings} />

        <div className="flex flex-wrap items-center justify-between gap-3">
          <button
            type="button"
            onClick={onBack}
            className="inline-flex items-center gap-2 rounded-xl border border-slate-300 bg-white px-4 py-2.5 text-sm font-semibold text-slate-700 transition hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200 dark:hover:bg-slate-800"
          >
            <ArrowLeft className="h-4 w-4" />
            <span>Kembali ke Upload</span>
          </button>

          <button
            type="button"
            disabled={isProcessing}
            onClick={onNext}
            className="inline-flex items-center gap-2 rounded-xl bg-rose-600 px-6 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-rose-700 disabled:opacity-50"
          >
            <span>Lanjut ke Download</span>
            <ArrowRight className="h-4 w-4" />
          </button>
        </div>
      </div>
    </section>
  );
}
