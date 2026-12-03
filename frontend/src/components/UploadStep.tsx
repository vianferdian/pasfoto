"use client";

import { useRef, useState } from "react";
import { AlertCircle, ArrowRight, ImagePlus, Trash2, UploadCloud } from "lucide-react";
import type { UploadedPhoto } from "@/types/pasfoto";

interface UploadStepProps {
  photos: UploadedPhoto[];
  onAddFiles: (files: File[]) => string[];
  onRemovePhoto: (id: string) => void;
  onClearAll: () => void;
  onNext: () => void;
}

export function UploadStep({
  photos,
  onAddFiles,
  onRemovePhoto,
  onClearAll,
  onNext,
}: UploadStepProps) {
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [isDragging, setIsDragging] = useState(false);
  const [errors, setErrors] = useState<string[]>([]);

  const handleFiles = (fileList: FileList | null) => {
    if (!fileList || fileList.length === 0) return;
    const validationErrors = onAddFiles(Array.from(fileList));
    setErrors(validationErrors);
  };

  return (
    <section className="mx-auto max-w-4xl space-y-6">
      <div
        onDragOver={(e) => {
          e.preventDefault();
          setIsDragging(true);
        }}
        onDragLeave={() => setIsDragging(false)}
        onDrop={(e) => {
          e.preventDefault();
          setIsDragging(false);
          handleFiles(e.dataTransfer.files);
        }}
        onClick={() => inputRef.current?.click()}
        role="button"
        tabIndex={0}
        onKeyDown={(e) => {
          if (e.key === "Enter" || e.key === " ") inputRef.current?.click();
        }}
        className={`flex cursor-pointer flex-col items-center justify-center rounded-2xl border-2 border-dashed p-8 text-center transition sm:p-12 ${
          isDragging
            ? "border-rose-500 bg-rose-50/70 dark:bg-rose-950/30"
            : "border-slate-300 bg-white hover:border-rose-400 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900 dark:hover:border-rose-500 dark:hover:bg-slate-800/60"
        }`}
      >
        <input
          ref={inputRef}
          type="file"
          multiple
          accept="image/jpeg,image/png,image/webp,.jpg,.jpeg,.png,.webp"
          className="hidden"
          onChange={(e) => {
            handleFiles(e.target.files);
            e.target.value = "";
          }}
        />
        <div className="mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-rose-100 text-rose-600 dark:bg-rose-950/60 dark:text-rose-400">
          <UploadCloud className="h-7 w-7" />
        </div>
        <h2 className="text-lg font-bold text-slate-900 dark:text-white">
          Seret & letakkan foto di sini, atau klik untuk memilih
        </h2>
        <p className="mt-1.5 text-sm text-slate-500 dark:text-slate-400">
          Mendukung JPG, PNG, WEBP (maks. 15 MB per foto). Bisa pilih banyak foto sekaligus (mode batch).
        </p>
        <div className="mt-4 inline-flex items-center gap-2 rounded-lg bg-rose-600 px-4 py-2 text-sm font-semibold text-white shadow-sm hover:bg-rose-700">
          <ImagePlus className="h-4 w-4" />
          <span>Pilih Foto</span>
        </div>
      </div>

      {errors.length > 0 && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800 dark:border-rose-900/60 dark:bg-rose-950/40 dark:text-rose-200">
          <div className="flex items-center gap-2 font-semibold">
            <AlertCircle className="h-4 w-4 shrink-0" />
            <span>Beberapa file tidak dapat ditambahkan:</span>
          </div>
          <ul className="mt-1.5 list-disc space-y-1 pl-5 text-xs">
            {errors.map((err, idx) => (
              <li key={idx}>{err}</li>
            ))}
          </ul>
        </div>
      )}

      {photos.length > 0 && (
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
            <div>
              <h3 className="font-semibold text-slate-900 dark:text-white">
                Foto Terpilih ({photos.length})
              </h3>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                {photos.length > 1
                  ? "Mode Batch aktif: semua foto akan diproses dengan pengaturan yang sama ke dalam 1 file ZIP."
                  : "Mode Tunggal: hasil akhir 1 pas foto siap cetak."}
              </p>
            </div>
            <button
              type="button"
              onClick={onClearAll}
              className="text-xs font-medium text-rose-600 hover:underline dark:text-rose-400"
            >
              Hapus Semua
            </button>
          </div>

          <div className="grid grid-cols-2 gap-3 sm:grid-cols-4 md:grid-cols-5">
            {photos.map((item) => (
              <div
                key={item.id}
                className="group relative overflow-hidden rounded-xl border border-slate-200 bg-slate-100 dark:border-slate-700 dark:bg-slate-800"
              >
                <img
                  src={item.previewUrl}
                  alt={item.file.name}
                  className="aspect-[3/4] w-full object-cover"
                />
                <button
                  type="button"
                  onClick={() => onRemovePhoto(item.id)}
                  aria-label={`Hapus ${item.file.name}`}
                  className="absolute right-1.5 top-1.5 rounded-lg bg-slate-900/75 p-1.5 text-white opacity-90 transition hover:bg-rose-600"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </button>
                <div className="truncate bg-white/90 px-2 py-1 text-[11px] text-slate-700 dark:bg-slate-900/90 dark:text-slate-300">
                  {item.file.name}
                </div>
              </div>
            ))}
          </div>

          <div className="mt-6 flex justify-end">
            <button
              type="button"
              onClick={onNext}
              className="inline-flex items-center gap-2 rounded-xl bg-rose-600 px-6 py-3 text-sm font-semibold text-white shadow-sm transition hover:bg-rose-700"
            >
              <span>Lanjut ke Pengaturan</span>
              <ArrowRight className="h-4 w-4" />
            </button>
          </div>
        </div>
      )}
    </section>
  );
}
