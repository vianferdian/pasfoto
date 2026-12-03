"use client";

import {
  AlertCircle,
  ArrowLeft,
  CheckCircle2,
  Download,
  FileArchive,
  RotateCcw,
} from "lucide-react";
import { ProgressBar } from "@/components/ProgressBar";
import {
  formatCmLabel,
  mmToPx,
  outputFilenameFromOriginal,
} from "@/lib/dimensions";
import type {
  BatchDownloadResult,
  OutputFormat,
  PasFotoSettings,
  ProcessedPreviewResult,
  UploadedPhoto,
} from "@/types/pasfoto";

interface DownloadStepProps {
  photos: UploadedPhoto[];
  settings: PasFotoSettings;
  onChangeFormat: (format: OutputFormat) => void;
  preview: ProcessedPreviewResult | null;
  batchResult: BatchDownloadResult | null;
  isProcessing: boolean;
  progress: number;
  progressStage: string;
  error: string | null;
  onDownloadSingle: () => void;
  onDownloadBatchZip: () => void;
  onBackToEdit: () => void;
  onStartOver: () => void;
}

export function DownloadStep({
  photos,
  settings,
  onChangeFormat,
  preview,
  batchResult,
  isProcessing,
  progress,
  progressStage,
  error,
  onDownloadSingle,
  onDownloadBatchZip,
  onBackToEdit,
  onStartOver,
}: DownloadStepProps) {
  const isBatch = photos.length > 1;
  const widthPx = mmToPx(settings.widthMm, settings.dpi);
  const heightPx = mmToPx(settings.heightMm, settings.dpi);
  const targetName = outputFilenameFromOriginal(
    photos[0]?.file.name,
    settings.format
  );

  return (
    <section className="mx-auto max-w-3xl space-y-6">
      <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900">
        <div className="grid grid-cols-1 gap-6 sm:grid-cols-12">
          {/* Thumbnail Hasil */}
          <div className="flex flex-col items-center justify-center sm:col-span-5">
            {preview ? (
              <img
                src={preview.url}
                alt="Hasil akhir pas foto"
                className="max-h-72 rounded-xl border border-slate-200 shadow-md dark:border-slate-700"
              />
            ) : (
              <div className="flex aspect-[3/4] w-44 items-center justify-center rounded-xl border border-dashed border-slate-300 text-center text-xs text-slate-400 dark:border-slate-700">
                Siap diekspor
              </div>
            )}
          </div>

          {/* Detail & Opsi Ekspor */}
          <div className="space-y-4 sm:col-span-7">
            <div>
              <h2 className="text-lg font-bold text-slate-900 dark:text-white">
                {isBatch ? `Ekspor Batch (${photos.length} Foto)` : "Pas Foto Siap Diunduh"}
              </h2>
              <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                Hasil akhir berupa pas foto tunggal tanpa margin kertas atau garis potong, dengan metadata DPI tertanam.
              </p>
            </div>

            <div className="space-y-2">
              <span className="text-xs font-semibold text-slate-700 dark:text-slate-300">
                Format File Ekspor
              </span>
              <div className="grid grid-cols-2 gap-2">
                {(
                  [
                    { id: "jpg", label: "JPG (Kualitas 100%)" },
                    { id: "png", label: "PNG (Lossless)" },
                  ] as const
                ).map((fmt) => (
                  <button
                    key={fmt.id}
                    type="button"
                    onClick={() => onChangeFormat(fmt.id)}
                    className={`rounded-xl border px-3 py-2 text-xs font-semibold transition ${
                      settings.format === fmt.id
                        ? "border-rose-600 bg-rose-50 text-rose-700 dark:bg-rose-950/50 dark:text-rose-300"
                        : "border-slate-200 text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:text-slate-300"
                    }`}
                  >
                    {fmt.label}
                  </button>
                ))}
              </div>
            </div>

            <dl className="grid grid-cols-2 gap-2 rounded-xl bg-slate-50 p-3 text-xs dark:bg-slate-800/60">
              <div>
                <dt className="text-slate-500 dark:text-slate-400">Ukuran Fisik</dt>
                <dd className="font-semibold text-slate-900 dark:text-white">
                  {formatCmLabel(settings.widthMm)} × {formatCmLabel(settings.heightMm)} cm
                </dd>
              </div>
              <div>
                <dt className="text-slate-500 dark:text-slate-400">Dimensi Piksel</dt>
                <dd className="font-mono font-semibold text-slate-900 dark:text-white">
                  {widthPx} × {heightPx} px
                </dd>
              </div>
              <div>
                <dt className="text-slate-500 dark:text-slate-400">Metadata DPI</dt>
                <dd className="font-mono font-semibold text-slate-900 dark:text-white">
                  {settings.dpi} DPI
                </dd>
              </div>
              <div>
                <dt className="text-slate-500 dark:text-slate-400">Nama File</dt>
                <dd className="truncate font-mono font-semibold text-slate-900 dark:text-white">
                  {isBatch ? "pasfoto_batch_*.zip" : targetName}
                </dd>
              </div>
            </dl>

            {isProcessing && <ProgressBar percent={progress} label={progressStage} />}

            {error && (
              <div className="flex items-start gap-2 rounded-xl border border-rose-200 bg-rose-50 p-3 text-xs text-rose-800 dark:border-rose-900/60 dark:bg-rose-950/40 dark:text-rose-200">
                <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
                <span>{error}</span>
              </div>
            )}

            {batchResult && !isProcessing && (
              <div className="flex items-start gap-2 rounded-xl border border-emerald-200 bg-emerald-50 p-3 text-xs text-emerald-800 dark:border-emerald-900/60 dark:bg-emerald-950/40 dark:text-emerald-200">
                <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" />
                <span>
                  ZIP berhasil dibuat: <strong>{batchResult.successCount}</strong> foto berhasil
                  {batchResult.failedCount > 0
                    ? `, ${batchResult.failedCount} foto gagal (lihat laporan_gagal.txt di dalam ZIP).`
                    : "."}
                </span>
              </div>
            )}

            <div className="pt-1">
              {isBatch ? (
                <button
                  type="button"
                  disabled={isProcessing}
                  onClick={onDownloadBatchZip}
                  className="flex w-full items-center justify-center gap-2 rounded-xl bg-rose-600 px-5 py-3 text-sm font-semibold text-white shadow-sm transition hover:bg-rose-700 disabled:opacity-50"
                >
                  <FileArchive className="h-4 w-4" />
                  <span>Proses & Unduh Semua ({photos.length} Foto .ZIP)</span>
                </button>
              ) : (
                <button
                  type="button"
                  disabled={isProcessing}
                  onClick={onDownloadSingle}
                  className="flex w-full items-center justify-center gap-2 rounded-xl bg-rose-600 px-5 py-3 text-sm font-semibold text-white shadow-sm transition hover:bg-rose-700 disabled:opacity-50"
                >
                  <Download className="h-4 w-4" />
                  <span>Unduh Pas Foto ({settings.format.toUpperCase()})</span>
                </button>
              )}
            </div>
          </div>
        </div>
      </div>

      <div className="flex flex-wrap items-center justify-between gap-3">
        <button
          type="button"
          onClick={onBackToEdit}
          className="inline-flex items-center gap-2 rounded-xl border border-slate-300 bg-white px-4 py-2.5 text-sm font-semibold text-slate-700 transition hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
        >
          <ArrowLeft className="h-4 w-4" />
          <span>Kembali Atur</span>
        </button>

        <button
          type="button"
          onClick={onStartOver}
          className="inline-flex items-center gap-2 rounded-xl border border-slate-300 bg-white px-4 py-2.5 text-sm font-semibold text-slate-700 transition hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
        >
          <RotateCcw className="h-4 w-4" />
          <span>Buat Pas Foto Baru</span>
        </button>
      </div>
    </section>
  );
}
