"use client";

import { useState } from "react";
import { RotateCcw } from "lucide-react";
import {
  COLOR_PRESETS,
  SIZE_PRESETS,
  isValidHexColor,
  mmToPx,
} from "@/lib/dimensions";
import type { PasFotoSettings, RembgModel, SizeUnit } from "@/types/pasfoto";

interface ControlPanelProps {
  settings: PasFotoSettings;
  onChange: (next: Partial<PasFotoSettings>) => void;
}

export function ControlPanel({ settings, onChange }: ControlPanelProps) {
  const [hexInput, setHexInput] = useState(settings.bgColor);

  const widthPx = mmToPx(settings.widthMm, settings.dpi);
  const heightPx = mmToPx(settings.heightMm, settings.dpi);

  const displayWidth =
    settings.unit === "cm" ? Number((settings.widthMm / 10).toFixed(2)) : settings.widthMm;
  const displayHeight =
    settings.unit === "cm" ? Number((settings.heightMm / 10).toFixed(2)) : settings.heightMm;

  const handleDimensionChange = (field: "widthMm" | "heightMm", rawVal: string) => {
    const num = parseFloat(rawVal);
    if (Number.isNaN(num) || num <= 0) return;
    const mmValue = settings.unit === "cm" ? num * 10 : num;
    onChange({ [field]: Math.min(300, Math.max(5, Number(mmValue.toFixed(2)))) });
  };

  const handleHexChange = (val: string) => {
    const formatted = val.startsWith("#") ? val.toUpperCase() : `#${val.toUpperCase()}`;
    setHexInput(formatted);
    if (isValidHexColor(formatted)) {
      onChange({ bgColor: formatted });
    }
  };

  return (
    <div className="space-y-6 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
      {/* 1. Warna Background */}
      <div className="space-y-3">
        <h3 className="text-sm font-bold text-slate-900 dark:text-white">
          1. Warna Background
        </h3>
        <div className="flex flex-wrap gap-2">
          {COLOR_PRESETS.map((preset) => {
            const active = settings.bgColor.toUpperCase() === preset.hex.toUpperCase();
            return (
              <button
                key={preset.hex}
                type="button"
                onClick={() => {
                  onChange({ bgColor: preset.hex });
                  setHexInput(preset.hex);
                }}
                className={`flex items-center gap-2 rounded-lg border px-2.5 py-1.5 text-xs font-medium transition ${
                  active
                    ? "border-rose-600 ring-2 ring-rose-500/30 dark:border-rose-400"
                    : "border-slate-200 hover:border-slate-300 dark:border-slate-700"
                }`}
              >
                <span
                  className="h-4 w-4 rounded-full border border-slate-300 shadow-inner"
                  style={{ backgroundColor: preset.hex }}
                />
                <span>{preset.label}</span>
              </button>
            );
          })}
        </div>

        <div className="flex items-center gap-3 pt-1">
          <label className="flex items-center gap-2 text-xs text-slate-600 dark:text-slate-300">
            <span>Pilih Bebas:</span>
            <input
              type="color"
              value={isValidHexColor(settings.bgColor) ? settings.bgColor : "#DC143C"}
              onChange={(e) => {
                const upper = e.target.value.toUpperCase();
                onChange({ bgColor: upper });
                setHexInput(upper);
              }}
              className="h-8 w-10 cursor-pointer rounded border border-slate-300 bg-transparent p-0.5 dark:border-slate-700"
            />
          </label>

          <label className="flex items-center gap-2 text-xs text-slate-600 dark:text-slate-300">
            <span>HEX:</span>
            <input
              type="text"
              value={hexInput}
              maxLength={7}
              onChange={(e) => handleHexChange(e.target.value)}
              placeholder="#DC143C"
              className="w-24 rounded-lg border border-slate-300 bg-slate-50 px-2.5 py-1.5 font-mono text-xs uppercase text-slate-900 focus:border-rose-500 focus:outline-none dark:border-slate-700 dark:bg-slate-800 dark:text-white"
            />
          </label>
        </div>
      </div>

      <hr className="border-slate-200 dark:border-slate-800" />

      {/* 2. Ukuran & DPI */}
      <div className="space-y-3">
        <div className="flex items-center justify-between">
          <h3 className="text-sm font-bold text-slate-900 dark:text-white">
            2. Ukuran Pas Foto & DPI
          </h3>
          <div className="inline-flex rounded-lg border border-slate-200 p-0.5 text-xs dark:border-slate-700">
            {(["cm", "mm"] as SizeUnit[]).map((u) => (
              <button
                key={u}
                type="button"
                onClick={() => onChange({ unit: u })}
                className={`rounded-md px-2 py-0.5 font-semibold uppercase ${
                  settings.unit === u
                    ? "bg-rose-600 text-white"
                    : "text-slate-600 dark:text-slate-300"
                }`}
              >
                {u}
              </button>
            ))}
          </div>
        </div>

        <div className="grid grid-cols-3 gap-2">
          {SIZE_PRESETS.map((preset) => {
            const active =
              Math.abs(settings.widthMm - preset.widthMm) < 0.1 &&
              Math.abs(settings.heightMm - preset.heightMm) < 0.1;
            return (
              <button
                key={preset.id}
                type="button"
                onClick={() =>
                  onChange({ widthMm: preset.widthMm, heightMm: preset.heightMm })
                }
                className={`rounded-lg border px-3 py-2 text-xs font-semibold transition ${
                  active
                    ? "border-rose-600 bg-rose-50 text-rose-700 dark:bg-rose-950/50 dark:text-rose-300"
                    : "border-slate-200 text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800"
                }`}
              >
                {preset.label}
              </button>
            );
          })}
        </div>

        <div className="grid grid-cols-3 gap-3">
          <label className="space-y-1 text-xs">
            <span className="text-slate-600 dark:text-slate-400">
              Lebar ({settings.unit})
            </span>
            <input
              type="number"
              step={settings.unit === "cm" ? "0.1" : "1"}
              min={settings.unit === "cm" ? 1 : 10}
              max={settings.unit === "cm" ? 30 : 300}
              value={displayWidth}
              onChange={(e) => handleDimensionChange("widthMm", e.target.value)}
              className="w-full rounded-lg border border-slate-300 bg-slate-50 px-2.5 py-1.5 text-sm text-slate-900 focus:border-rose-500 focus:outline-none dark:border-slate-700 dark:bg-slate-800 dark:text-white"
            />
          </label>

          <label className="space-y-1 text-xs">
            <span className="text-slate-600 dark:text-slate-400">
              Tinggi ({settings.unit})
            </span>
            <input
              type="number"
              step={settings.unit === "cm" ? "0.1" : "1"}
              min={settings.unit === "cm" ? 1 : 10}
              max={settings.unit === "cm" ? 30 : 300}
              value={displayHeight}
              onChange={(e) => handleDimensionChange("heightMm", e.target.value)}
              className="w-full rounded-lg border border-slate-300 bg-slate-50 px-2.5 py-1.5 text-sm text-slate-900 focus:border-rose-500 focus:outline-none dark:border-slate-700 dark:bg-slate-800 dark:text-white"
            />
          </label>

          <label className="space-y-1 text-xs">
            <span className="text-slate-600 dark:text-slate-400">DPI</span>
            <input
              type="number"
              min={72}
              max={1200}
              step={50}
              value={settings.dpi}
              onChange={(e) => {
                const v = parseInt(e.target.value, 10);
                if (!Number.isNaN(v)) {
                  onChange({ dpi: Math.max(72, Math.min(1200, v)) });
                }
              }}
              className="w-full rounded-lg border border-slate-300 bg-slate-50 px-2.5 py-1.5 text-sm text-slate-900 focus:border-rose-500 focus:outline-none dark:border-slate-700 dark:bg-slate-800 dark:text-white"
            />
          </label>
        </div>

        <div className="rounded-lg bg-slate-100 px-3 py-2 text-xs text-slate-700 dark:bg-slate-800/80 dark:text-slate-300">
          Resolusi hasil otomatis:{" "}
          <strong className="font-mono text-slate-900 dark:text-white">
            {widthPx} × {heightPx} px
          </strong>{" "}
          pada {settings.dpi} DPI
        </div>
      </div>

      <hr className="border-slate-200 dark:border-slate-800" />

      {/* 3. Pelurusan Wajah & Posisi Manual */}
      <div className="space-y-3">
        <div className="flex items-center justify-between">
          <h3 className="text-sm font-bold text-slate-900 dark:text-white">
            3. Pelurusan & Posisi Wajah
          </h3>
          <button
            type="button"
            onClick={() =>
              onChange({ manualAngle: 0, zoom: 1.0, offsetX: 0, offsetY: 0 })
            }
            className="inline-flex items-center gap-1 text-xs font-medium text-slate-500 hover:text-rose-600 dark:text-slate-400"
          >
            <RotateCcw className="h-3 w-3" />
            <span>Reset</span>
          </button>
        </div>

        <label className="flex cursor-pointer items-center justify-between rounded-xl border border-slate-200 px-3 py-2.5 dark:border-slate-700">
          <div>
            <span className="block text-xs font-semibold text-slate-900 dark:text-white">
              Auto-lurus Wajah
            </span>
            <span className="text-[11px] text-slate-500 dark:text-slate-400">
              Luruskan kemiringan mata otomatis (tanpa mengubah wajah)
            </span>
          </div>
          <input
            type="checkbox"
            checked={settings.autoStraighten}
            onChange={(e) => onChange({ autoStraighten: e.target.checked })}
            className="h-4 w-4 accent-rose-600"
          />
        </label>

        <div className="space-y-2">
          <div className="flex justify-between text-xs text-slate-600 dark:text-slate-300">
            <span>Putar / Rotate Manual (Live)</span>
            <span className="font-mono font-semibold">
              {settings.manualAngle > 0 ? `+${settings.manualAngle}` : settings.manualAngle}°
            </span>
          </div>
          <input
            type="range"
            min={-15}
            max={15}
            step={0.5}
            value={settings.manualAngle}
            onChange={(e) => onChange({ manualAngle: parseFloat(e.target.value) })}
            className="w-full"
          />
          <div className="flex items-center justify-between gap-1.5">
            {[-2, -0.5, 0, 0.5, 2].map((delta) => (
              <button
                key={delta}
                type="button"
                onClick={() => {
                  const next =
                    delta === 0
                      ? 0
                      : Math.max(
                          -15,
                          Math.min(15, Number((settings.manualAngle + delta).toFixed(1)))
                        );
                  onChange({ manualAngle: next });
                }}
                className="flex-1 rounded-lg border border-slate-200 bg-slate-50 py-1 text-[11px] font-semibold text-slate-700 transition hover:border-rose-400 hover:text-rose-600 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200"
              >
                {delta === 0 ? "0°" : delta > 0 ? `+${delta}°` : `${delta}°`}
              </button>
            ))}
          </div>
        </div>

        <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
          <div className="space-y-1">
            <div className="flex justify-between text-[11px] text-slate-600 dark:text-slate-300">
              <span>Zoom</span>
              <span className="font-mono">{Math.round(settings.zoom * 100)}%</span>
            </div>
            <input
              type="range"
              min={0.5}
              max={1.8}
              step={0.05}
              value={settings.zoom}
              onChange={(e) => onChange({ zoom: parseFloat(e.target.value) })}
              className="w-full"
            />
          </div>

          <div className="space-y-1">
            <div className="flex justify-between text-[11px] text-slate-600 dark:text-slate-300">
              <span>Geser Kiri/Kanan</span>
              <span className="font-mono">{Math.round(settings.offsetX * 100)}%</span>
            </div>
            <input
              type="range"
              min={-0.4}
              max={0.4}
              step={0.02}
              value={settings.offsetX}
              onChange={(e) => onChange({ offsetX: parseFloat(e.target.value) })}
              className="w-full"
            />
          </div>

          <div className="space-y-1">
            <div className="flex justify-between text-[11px] text-slate-600 dark:text-slate-300">
              <span>Geser Atas/Bawah</span>
              <span className="font-mono">{Math.round(settings.offsetY * 100)}%</span>
            </div>
            <input
              type="range"
              min={-0.4}
              max={0.4}
              step={0.02}
              value={settings.offsetY}
              onChange={(e) => onChange({ offsetY: parseFloat(e.target.value) })}
              className="w-full"
            />
          </div>
        </div>
      </div>

      <hr className="border-slate-200 dark:border-slate-800" />

      {/* 4. Penyesuaian Warna (Kecerahan, Kontras, Selective Color Blacks) */}
      <div className="space-y-3">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="text-sm font-bold text-slate-900 dark:text-white">
              4. Kecerahan, Kontras & Selective Color
            </h3>
            <p className="text-[11px] text-slate-500 dark:text-slate-400">
              Hanya memengaruhi subjek foto (warna background tetap akurat)
            </p>
          </div>
          <button
            type="button"
            onClick={() =>
              onChange({ brightness: 0, contrast: 0, selectiveBlack: 0 })
            }
            className="inline-flex items-center gap-1 text-xs font-medium text-slate-500 hover:text-rose-600 dark:text-slate-400"
          >
            <RotateCcw className="h-3 w-3" />
            <span>Reset</span>
          </button>
        </div>

        <div className="space-y-2.5">
          <div className="space-y-1">
            <div className="flex justify-between text-xs text-slate-600 dark:text-slate-300">
              <span>Kecerahan (Brightness)</span>
              <span className="font-mono font-semibold">
                {settings.brightness > 0 ? `+${settings.brightness}` : settings.brightness}
              </span>
            </div>
            <input
              type="range"
              min={-50}
              max={50}
              step={1}
              value={settings.brightness}
              onChange={(e) => onChange({ brightness: parseInt(e.target.value, 10) })}
              className="w-full"
            />
          </div>

          <div className="space-y-1">
            <div className="flex justify-between text-xs text-slate-600 dark:text-slate-300">
              <span>Kontras (Contrast)</span>
              <span className="font-mono font-semibold">
                {settings.contrast > 0 ? `+${settings.contrast}` : settings.contrast}
              </span>
            </div>
            <input
              type="range"
              min={-50}
              max={50}
              step={1}
              value={settings.contrast}
              onChange={(e) => onChange({ contrast: parseInt(e.target.value, 10) })}
              className="w-full"
            />
          </div>

          <div className="space-y-1">
            <div className="flex justify-between text-xs text-slate-600 dark:text-slate-300">
              <span>Selective Color — Hitam (Blacks)</span>
              <span className="font-mono font-semibold">
                {settings.selectiveBlack > 0
                  ? `+${settings.selectiveBlack}%`
                  : `${settings.selectiveBlack}%`}
              </span>
            </div>
            <input
              type="range"
              min={-50}
              max={100}
              step={2}
              value={settings.selectiveBlack}
              onChange={(e) =>
                onChange({ selectiveBlack: parseInt(e.target.value, 10) })
              }
              className="w-full"
            />
            <p className="text-[11px] text-slate-400 dark:text-slate-500">
              Mempertegas warna hitam pada rambut, dasi, jas, atau topi tanpa menggelapkan kulit.
            </p>
          </div>
        </div>
      </div>

      <hr className="border-slate-200 dark:border-slate-800" />

      {/* 5. Model Hapus Background & Alpha Matting */}
      <div className="space-y-3">
        <h3 className="text-sm font-bold text-slate-900 dark:text-white">
          5. Model Hapus Background
        </h3>
        <select
          value={settings.model}
          onChange={(e) => onChange({ model: e.target.value as RembgModel })}
          className="w-full rounded-lg border border-slate-300 bg-slate-50 px-3 py-2 text-xs font-medium text-slate-900 focus:border-rose-500 focus:outline-none dark:border-slate-700 dark:bg-slate-800 dark:text-white"
        >
          <option value="birefnet-portrait">
            BiRefNet Portrait (Default — Terbaik untuk Rambut & Potret)
          </option>
          <option value="isnet-general-use">
            ISNet General Use (Lebih Ringan / Alternatif)
          </option>
        </select>

        <label className="flex cursor-pointer items-center justify-between rounded-xl border border-slate-200 px-3 py-2.5 dark:border-slate-700">
          <div>
            <span className="block text-xs font-semibold text-slate-900 dark:text-white">
              Alpha Matting
            </span>
            <span className="text-[11px] text-slate-500 dark:text-slate-400">
              Haluskan tepi rambut & kurangi halo background asli
            </span>
          </div>
          <input
            type="checkbox"
            checked={settings.alphaMatting}
            onChange={(e) => onChange({ alphaMatting: e.target.checked })}
            className="h-4 w-4 accent-rose-600"
          />
        </label>
      </div>
    </div>
  );
}
