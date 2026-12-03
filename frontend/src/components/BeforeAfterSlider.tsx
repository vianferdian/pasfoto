"use client";

import { useRef, useState } from "react";
import { MoveHorizontal } from "lucide-react";

interface BeforeAfterSliderProps {
  beforeUrl: string;
  afterUrl: string | null;
  aspectRatio: number; // width / height
  isProcessing: boolean;
}

export function BeforeAfterSlider({
  beforeUrl,
  afterUrl,
  aspectRatio,
  isProcessing,
}: BeforeAfterSliderProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const [sliderPos, setSliderPos] = useState(50);
  const [dragging, setDragging] = useState(false);

  const updateFromClientX = (clientX: number) => {
    const rect = containerRef.current?.getBoundingClientRect();
    if (!rect || rect.width <= 0) return;
    const pct = ((clientX - rect.left) / rect.width) * 100;
    setSliderPos(Math.max(2, Math.min(98, pct)));
  };

  return (
    <div className="flex flex-col items-center">
      <div
        ref={containerRef}
        style={{ aspectRatio: `${aspectRatio}` }}
        onPointerDown={(e) => {
          if (!afterUrl) return;
          setDragging(true);
          (e.currentTarget as HTMLElement).setPointerCapture(e.pointerId);
          updateFromClientX(e.clientX);
        }}
        onPointerMove={(e) => {
          if (dragging && afterUrl) {
            updateFromClientX(e.clientX);
          }
        }}
        onPointerUp={() => setDragging(false)}
        onPointerCancel={() => setDragging(false)}
        className="relative w-full max-w-[360px] select-none overflow-hidden rounded-2xl border border-slate-200 bg-slate-100 shadow-md touch-none dark:border-slate-700 dark:bg-slate-800"
      >
        {/* Layer Bawah: Hasil Sesudah (atau foto asli jika belum diproses) */}
        <img
          src={afterUrl || beforeUrl}
          alt={afterUrl ? "Hasil pas foto" : "Foto asli"}
          draggable={false}
          className="h-full w-full object-cover"
        />

        {/* Layer Atas: Foto Sebelum (dipotong dengan clipPath sesuai slider) */}
        {afterUrl && (
          <>
            <div
              className="pointer-events-none absolute inset-0 overflow-hidden"
              style={{ clipPath: `inset(0 ${100 - sliderPos}% 0 0)` }}
            >
              <img
                src={beforeUrl}
                alt="Foto sebelum diproses"
                draggable={false}
                className="h-full w-full object-cover"
              />
            </div>

            {/* Label Sebelum & Sesudah */}
            <span className="pointer-events-none absolute left-2.5 top-2.5 rounded-md bg-slate-900/70 px-2 py-0.5 text-[11px] font-semibold text-white">
              Sebelum
            </span>
            <span className="pointer-events-none absolute right-2.5 top-2.5 rounded-md bg-rose-600/85 px-2 py-0.5 text-[11px] font-semibold text-white">
              Sesudah
            </span>

            {/* Garis & Handle Slider */}
            <div
              className="pointer-events-none absolute bottom-0 top-0 w-0.5 bg-white shadow-[0_0_8px_rgba(0,0,0,0.45)]"
              style={{ left: `${sliderPos}%` }}
            >
              <div className="absolute left-1/2 top-1/2 flex h-9 w-9 -translate-x-1/2 -translate-y-1/2 items-center justify-center rounded-full border-2 border-white bg-rose-600 text-white shadow-lg">
                <MoveHorizontal className="h-4 w-4" />
              </div>
            </div>
          </>
        )}

        {isProcessing && (
          <div className="absolute inset-0 flex items-center justify-center bg-slate-950/45 backdrop-blur-[2px]">
            <div className="rounded-xl bg-white/95 px-4 py-2.5 text-xs font-semibold text-slate-900 shadow-lg dark:bg-slate-900/95 dark:text-white">
              Sedang memproses pas foto...
            </div>
          </div>
        )}
      </div>

      {afterUrl && (
        <p className="mt-2 text-xs text-slate-500 dark:text-slate-400">
          Geser garis di tengah untuk membandingkan foto asli dan hasil pas foto.
        </p>
      )}
    </div>
  );
}
